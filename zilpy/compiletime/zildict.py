"""ZilPy トランスコンパイラが出力する共通辞書ファイル (zildict.json)。

ZilRuntime・dfrotz (Z-code)・Glulx・外部パーサー / glossary で共通利用する語彙辞書。
コンパイル時に全モジュールから収集した語を小文字・フル綴りで保持し、出自タグ付きで
出力先ディレクトリへ zildict.json として書き出す。
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from zilpy.constants import ESCAPE_RE

SCHEMA_VERSION = 1
_PROPAGATED_TAGS = frozenset({"verb", "preposition", "direction", "adjective", "noun", "buzz"})
_WORD_ESCAPE_RE = re.compile(ESCAPE_RE.pattern)


def normalize_word(text: str) -> str:
    """ZIL の単語リテラル・宣言語を辞書の正規キー (小文字・アンエスケープ) に変換する。"""
    cleaned = _WORD_ESCAPE_RE.sub(r"\1", text).strip().lower()
    return cleaned


@dataclass
class ZilDict:
    """コンパイル時に収集した語彙辞書 (zildict.json)。"""

    game: str = ""
    source_backend: str = "zilpy"
    significant_chars: int | None = None
    words: dict[str, set[str]] = field(default_factory=dict)
    _synonym_groups: list[tuple[str, ...]] = field(default_factory=list)

    def add(self, text: str, *tags: str) -> None:
        """単語を出自タグ付きで登録する (既存語にはタグをマージする)。"""
        word = normalize_word(text)
        if not word:
            return
        entry = self.words.setdefault(word, set())
        entry.update(tag for tag in tags if tag)

    def add_synonym_group(self, words: Sequence[str]) -> None:
        """品詞指定なしの <SYNONYM W1 W2 ...> を記録する (出力時に先頭語の品詞を伝播する)。"""
        normalized = tuple(w for raw in words if (w := normalize_word(raw)))
        if not normalized:
            return
        self._synonym_groups.append(normalized)

    def _resolved_words(self) -> dict[str, list[str]]:
        """無印 SYNONYM の品詞伝播を反映した、ソート済みの words 辞書を返す。"""
        merged: dict[str, set[str]] = {w: set(tags) for w, tags in self.words.items()}
        sig = self.significant_chars
        # 先頭語と前方一致 (V3/V4 切り詰め含む) で品詞タグを探す
        for group in self._synonym_groups:
            first = group[0]
            first_tags = set(merged.get(first, ()))
            if not first_tags and sig is not None:
                prefix = first[:sig]
                for existing, existing_tags in merged.items():
                    if existing[:sig] == prefix:
                        first_tags |= existing_tags
            inherited = first_tags & _PROPAGATED_TAGS
            if not inherited:
                inherited = {"vocab"}
            for word in group:
                merged.setdefault(word, set()).update(inherited)
        return {word: sorted(tags) for word, tags in sorted(merged.items())}

    def to_dict(self) -> dict[str, object]:
        """zildict.json (schema_version 1) 形式の辞書を組み立てる。"""
        words = self._resolved_words()
        verbs: list[str] = []
        nouns: list[str] = []
        adjectives: list[str] = []
        directions: list[str] = []
        prepositions: list[str] = []
        buzz_words: list[str] = []
        pseudo_nouns: list[str] = []
        code_literals: list[str] = []

        for word, tags in words.items():
            tag_set = set(tags)
            if "verb" in tag_set:
                verbs.append(word)
            if "noun" in tag_set:
                nouns.append(word)
            if "adjective" in tag_set:
                adjectives.append(word)
            if "direction" in tag_set:
                directions.append(word)
            if "preposition" in tag_set:
                prepositions.append(word)
            if "buzz" in tag_set:
                buzz_words.append(word)
            if "pseudo" in tag_set and ("noun" in tag_set or "adjective" not in tag_set):
                pseudo_nouns.append(word)
            if "code_literal" in tag_set:
                code_literals.append(word)

        return {
            "schema_version": SCHEMA_VERSION,
            "game": self.game,
            "source_backend": self.source_backend,
            "significant_chars": self.significant_chars,
            "words": words,
            "categories": {
                "verbs": verbs,
                "nouns": nouns,
                "adjectives": adjectives,
                "directions": directions,
                "prepositions": prepositions,
                "buzz_words": buzz_words,
                "pseudo_nouns": pseudo_nouns,
                "code_literals": code_literals,
            },
        }

    def render(self) -> str:
        """zildict.json の文字列を返す。"""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n"


def load(text: str) -> dict[str, object]:
    """zildict.json の文字列をパースして辞書として返す。"""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("zildict.json root must be a JSON object")
    return data
