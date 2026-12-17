"""QUIT・RESTART・SAVE・RESTORE と、状態のスナップショット (MCP の save_state・undo)。

refactor-plan.md Phase 5 で ZilRuntime.py から分けた。
"""


from __future__ import annotations


# ruff: noqa: F401


import contextlib as _contextlib
import contextvars as _contextvars
import dataclasses as _dataclasses
import io as _io
import json as _json
import keyword as _keyword
import os as _os
import pickle as _pickle
import re as _re
import tempfile as _tempfile
import types as _types
from pathlib import Path as _Path
import random as _random
import sys as _sys
from collections.abc import Callable, Iterator, Sequence
from typing import Any


def QUIT() -> None:
    """ゲームを終了する。

    Raises:
        ZilQuit: 常に発生する (SystemExit の派生クラス)。
    """
    _sys.stdout.flush()
    raise ZilQuit(0)


def RESTART() -> None:
    """ゲームを最初からやり直す。

    通常の起動では、_link が保存した開始時の状態に戻し、乱数を新しいプロセスと同じに
    作り直して、GO をやり直す。同じ標準入力から読み続けるので、パイプやリダイレクトで
    渡した残りのコマンドも読まれる (以前の os.execv での再起動では、読み込み済みの
    入力が失われていた)。ZilRuntime.lua も同じ方法でやり直す。
    組み込みモードでは ZilRestart を投げ、組み込んだ側に開始時の状態への巻き戻しを任せる。

    Raises:
        ZilRestart: 組み込みモードの場合。
        ZilQuit: やり直したゲームが終わった場合。
    """
    _sys.stdout.flush()
    ctx = get_context()
    if ctx.io.embedded:
        raise ZilRestart()
    if ctx.io.initial_snapshot is None:
        # _link を通らずに起動された場合は、プロセスを再起動する
        _os.execv(_sys.executable, [_sys.executable, *_sys.argv])
    restore_snapshot(ctx.io.initial_snapshot)
    ctx.random = _new_random()
    ctx.io.upper_window = False
    reset_upper_screen(ctx.io)
    ZG.GO()
    QUIT()


class _SavePickler(_pickle.Pickler):
    """ゲームの状態を保存する Pickler。

    オブジェクトとルーチンは、コピーせず番号や名前で参照する。復元後も
    既存のオブジェクトを使い続けるためで、実行中のルーチンが持っている
    参照を古いままにしないためでもある。
    """

    def __init__(self, file: Any, index: dict[int, int], ctx: GameContext) -> None:
        """Pickler を初期化する。

        Args:
            file: 書き込み先のバイナリファイル。
            index: オブジェクトの id -> world.objects 内の番号。
            ctx: 対象の GameContext。
        """
        super().__init__(file)
        self._index = index
        self._ctx = ctx

    def persistent_id(self, obj: Any) -> Any:
        """オブジェクトとルーチンを、保存せず参照に置き換える。

        Args:
            obj: 保存しようとしている値。

        Returns:
            参照を表すタプル。置き換えない値は None。
        """
        if isinstance(obj, ZObject):
            return ("O", self._index[id(obj)])
        name = getattr(obj, "__name__", None)
        if (
            isinstance(obj, _types.FunctionType)
            and name in self._ctx.actions.routine_names
            and self._ctx.__dict__.get(name) is obj
        ):
            return ("F", name)
        return None


class _SaveUnpickler(_pickle.Unpickler):
    """`_SavePickler` で保存した状態を読み込む Unpickler。"""

    def __init__(self, file: Any, ctx: GameContext) -> None:
        super().__init__(file)
        self._ctx = ctx

    def persistent_load(self, pid: Any) -> Any:
        """参照を、実行中のオブジェクトやルーチンに戻す。

        Args:
            pid: `persistent_id` が返したタプル。

        Returns:
            対応するオブジェクトまたはルーチン。

        Raises:
            _pickle.UnpicklingError: 不明な参照の場合。
        """
        kind, key = pid
        if kind == "O":
            return self._ctx.world.objects[key]
        if kind == "F":
            return self._ctx.__dict__[key]
        raise _pickle.UnpicklingError(f"unknown reference {pid!r}")

    def find_class(self, module: str, name: str) -> Any:
        """クラスを探す。ランタイムを zilrt/ に分ける前の保存ファイルも読めるようにする。

        分ける前は、クラス (Table・Word・Direction など) は ZilRuntime モジュールにあり、
        保存ファイルには `ZilRuntime.Table` のように記録されている (refactor-plan.md Phase 5)。
        その名前を、今のクラスのあるモジュール (zilrt.tables など) から探す。

        Args:
            module: 保存ファイルに記録されたモジュールの名前。
            name: クラスの名前。

        Returns:
            クラス (または関数などの値)。
        """
        if module == "ZilRuntime":
            package = _sys.modules[__package__]
            for value in vars(package).values():
                if isinstance(value, _types.ModuleType) and value.__name__.startswith(__package__ + "."):
                    if name in vars(value):
                        return vars(value)[name]
        return super().find_class(module, name)


def _normalize_slot(slot: str | None) -> str | None:
    """スロット名をファイル名に安全な形式へ正規化する。"""
    if slot is None:
        return None
    cleaned = _re.sub(r"[^A-Za-z0-9_-]+", "_", slot.strip()).strip("_")
    return cleaned or None


def _base_save_path() -> _Path:
    """保存ファイルのベースパスを返す。"""
    save_file = get_context().io.save_file
    if save_file is not None:
        return save_file
    return _Path(_Path(_sys.argv[0]).stem + SAVE_SUFFIX)


def _save_path(slot: str | None = None) -> _Path:
    """保存ファイルのパスを返す (起動したゲームの名前に .sav を付けたもの)。

    Args:
        slot: スロット名 (省略時はデフォルトの単一ファイル)。

    Returns:
        set_io で指定したパス (またはカレントディレクトリの `<ゲーム名>.sav`)。
    """
    base = _base_save_path()
    clean = _normalize_slot(slot)
    if clean is None:
        return base
    suffix = base.suffix or SAVE_SUFFIX
    return base.with_name(f"{base.stem}.{clean}{suffix}")


def _fallback_save_path(primary: _Path) -> _Path:
    """通常の保存先へ書き込めない場合に使う一時ディレクトリのパスを返す。"""
    try:
        parent_tag = _re.sub(r"[^A-Za-z0-9_-]+", "_", primary.resolve().parent.name) or "game"
    except OSError:
        parent_tag = "game"
    return _Path(_tempfile.gettempdir()) / "zilpy_saves" / f"{parent_tag}_{primary.name}"


def _provided_names() -> set[str]:
    """ZG のうち、保存しない名前 (ルーチン・定数・実行時に作る表) を返す。

    Returns:
        名前の集合。
    """
    ctx = get_context()
    consts = {name for name, cat in ctx._categories.items() if cat == "const"}
    return set(ctx.actions.routine_names) | set(_PROVIDERS) | consts


def _is_internal_name(name: str) -> bool:
    """ZG の属性名が、ゲームの変数ではなく GameContext 自身の内部データかを判定する。

    ZIL の名前が数字で始まると、Python では先頭に `_` を付ける
    (例: AMFV の 2051-SCORE は `_2051_SCORE`)。これはゲームの変数なので保存する。

    Args:
        name: GameContext の属性名。

    Returns:
        内部データ (`_pending` や `const`/`state`/`world` 等) なら True。
    """
    if name in (
        "io",
        "random",
        "const",
        "state",
        "scratch",
        "world",
        "dictionary",
        "actions",
    ):
        return True
    return name.startswith("_") and not name[1:2].isdigit()


def _collect_state() -> dict[str, Any]:
    """保存するゲームの状態をまとめる。

    Returns:
        グローバル変数、全オブジェクト (プロパティ・フラグ・親子関係)、乱数の状態。
    """
    ctx = get_context()
    objects = ctx.world.objects
    skip = _provided_names()
    return {
        "count": len(objects),
        "globals": {
            name: value
            for name, value in ctx.__dict__.items()
            if not _is_internal_name(name) and name not in skip
        },
        "objects": [
            (dict(obj), obj.parent, list(obj.children)) for obj in objects
        ],
        "random": ctx.random.getstate(),
    }


def _dump_state(file: Any) -> None:
    """ゲームの状態を pickle で書き出す。

    Args:
        file: 書き込み先のバイナリファイル。
    """
    ctx = get_context()
    objects = ctx.world.objects
    index = {id(obj): number for number, obj in enumerate(objects)}
    _SavePickler(file, index, ctx).dump(_collect_state())


def _load_state(file: Any) -> bool:
    """pickle で書き出したゲームの状態を読み込んで反映する。

    オブジェクトは既存のものの内容を書き換える (参照を保つため)。

    Args:
        file: 読み込み元のバイナリファイル。

    Returns:
        反映できれば True。壊れている、またはゲームが違う場合は False。
    """
    ctx = get_context()
    try:
        state = _SaveUnpickler(file, ctx).load()
    except (_pickle.UnpicklingError, EOFError, KeyError, IndexError):
        return False
    if not isinstance(state, dict) or state.get("count") != len(ctx.world.objects):
        return False
    _apply_state(state)
    return True


def snapshot_state() -> bytes:
    """ゲームの状態をメモリ上に保存する (組み込む側が RESTART に使う)。

    Returns:
        状態を pickle したバイト列。
    """
    buffer = _io.BytesIO()
    _dump_state(buffer)
    return buffer.getvalue()


def restore_snapshot(data: bytes) -> bool:
    """snapshot_state で保存した状態に戻す。

    Args:
        data: snapshot_state が返したバイト列。

    Returns:
        戻せれば True。
    """
    return _load_state(_io.BytesIO(data))


def SAVE(slot: str | None = None) -> bool:
    """ゲームの状態を `<ゲーム名>.sav` (またはスロット付きファイル) に保存する。

    グローバル変数、全オブジェクト (プロパティ・フラグ・親子関係)、乱数の
    状態を pickle で書き出す。通常の保存先へ書き込めない場合は一時ディレクトリへ
    フォールバックする。

    Args:
        slot: 任意のスロット名。省略時はデフォルトの保存先を使う。

    Returns:
        成功すれば True、書き込みに失敗すれば False。
    """
    clean = _normalize_slot(slot)
    slot_key = clean or ""
    primary = _save_path(clean)
    fallback = _fallback_save_path(primary)
    candidates = [primary] if fallback == primary else [primary, fallback]

    for idx, path in enumerate(candidates):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("wb") as file:
                _dump_state(file)
        except OSError as exc:
            print(f"[ZilRuntime] SAVE write failed ({path}): {exc}", file=_sys.stderr)
            if idx + 1 < len(candidates):
                continue
            return False
        except (_pickle.PicklingError, TypeError, AttributeError) as exc:
            print(f"[ZilRuntime] SAVE serialization failed ({path}): {exc}", file=_sys.stderr)
            return False
        get_context().io.last_save_paths[slot_key] = path
        return True
    return False


def RESTORE(slot: str | None = None) -> bool:
    """`<ゲーム名>.sav` (またはスロット付きファイル) からゲームの状態を復元する。

    Args:
        slot: 任意のスロット名。省略時はデフォルトの保存先を使う。

    Returns:
        成功すれば True。ファイルがない、または壊れている場合は False。
    """
    clean = _normalize_slot(slot)
    slot_key = clean or ""
    primary = _save_path(clean)
    fallback = _fallback_save_path(primary)
    last_path = get_context().io.last_save_paths.get(slot_key)

    candidates: list[_Path] = []
    for cand in (last_path, primary, fallback):
        if cand is not None and cand not in candidates:
            candidates.append(cand)

    for path in candidates:
        if not path.exists():
            continue
        try:
            with path.open("rb") as file:
                if _load_state(file):
                    get_context().io.last_save_paths[slot_key] = path
                    return True
                print(f"[ZilRuntime] RESTORE invalid save data ({path})", file=_sys.stderr)
        except OSError as exc:
            print(f"[ZilRuntime] RESTORE read failed ({path}): {exc}", file=_sys.stderr)
    return False


def LIST_SAVES() -> list[str]:
    """現在利用可能なセーブスロット名の一覧を返す。

    Returns:
        スロット名のリスト (デフォルトスロットが存在する場合は `"default"` を含む)。
    """
    base = _base_save_path()
    suffix = base.suffix or SAVE_SUFFIX
    stem = base.stem
    slots: set[str] = set()

    dirs_and_prefixes: list[tuple[_Path, str]] = [(base.parent, stem)]
    fb_base = _fallback_save_path(base)
    if fb_base.parent != base.parent or fb_base.stem != stem:
        dirs_and_prefixes.append((fb_base.parent, fb_base.stem))

    for directory, prefix in dirs_and_prefixes:
        if not directory.exists():
            continue
        default_file = directory / f"{prefix}{suffix}"
        if default_file.is_file():
            slots.add("default")
        for entry in directory.glob(f"{prefix}.*{suffix}"):
            if not entry.is_file():
                continue
            slot_part = entry.name[len(prefix) + 1 : -len(suffix)]
            if slot_part:
                slots.add(slot_part)
    return sorted(slots)


def _apply_state(state: dict[str, Any]) -> None:
    """_collect_state でまとめた状態を、実行中のゲームに反映する。

    Args:
        state: 読み込んだ状態。
    """
    ctx = get_context()
    for obj, (props, parent, children) in zip(ctx.world.objects, state["objects"]):
        obj.clear()
        obj.update(props)
        obj.parent = parent
        obj.children = children
    ctx.__dict__.update(state["globals"])
    ctx.random.setstate(state["random"])


def VERIFY() -> bool:
    """ゲームファイルを検証する (Python では常に成功)。

    Returns:
        常に True。
    """
    return True


# ----------------------------------------------------------------------
# JSON セーブ・ロード / ホットリスタート (ゲーム書き換え後の再プレイ対応)
# ----------------------------------------------------------------------

JSON_SAVE_FORMAT = "zilpy-json-v1"


def _is_explicit_json_path(slot: str | None) -> bool:
    """slot がスロット名ではなくファイルパス指定かを判定する。"""
    if not slot:
        return False
    return "/" in slot or "\\" in slot or slot.lower().endswith(".json")


def _base_json_save_path() -> _Path:
    """JSON 保存ファイルのベースパスを返す。"""
    base = _base_save_path()
    if base.name.lower().endswith(JSON_SAVE_SUFFIX):
        return base
    return base.with_name(base.stem + JSON_SAVE_SUFFIX)


def _json_save_path(slot: str | None = None) -> _Path:
    """JSON 保存ファイルのパスを返す。"""
    if _is_explicit_json_path(slot):
        return _Path(slot)  # type: ignore[arg-type]
    base = _base_json_save_path()
    clean = _normalize_slot(slot)
    if clean is None:
        return base
    stem = base.name[: -len(JSON_SAVE_SUFFIX)] if base.name.lower().endswith(JSON_SAVE_SUFFIX) else base.stem
    return base.with_name(f"{stem}.{clean}{JSON_SAVE_SUFFIX}")


def _canonical_value(value: Any, ctx: GameContext, seen: frozenset[int] = frozenset()) -> Any:
    """差分判定用の不変な正規化表現を返す。"""
    if value is None:
        return ("N",)
    if isinstance(value, bool):
        return ("B", value)
    if isinstance(value, int):
        return ("I", value)
    if isinstance(value, float):
        return ("R", value)
    if isinstance(value, Word):
        return ("W", str(value))
    if isinstance(value, Direction):
        return ("D", str(value))
    if isinstance(value, Flag):
        return ("FL", str(value))
    if isinstance(value, GlobalRef):
        return ("G", str(value))
    if isinstance(value, str):
        return ("S", value)
    if isinstance(value, ZObject):
        return ("O", value.name)
    name = getattr(value, "__name__", None)
    if (
        isinstance(value, _types.FunctionType)
        and name in ctx.actions.routine_names
        and ctx.__dict__.get(name) is value
    ):
        return ("F", name)
    if isinstance(value, Table):
        cid = id(value.cells)
        owner_name = value.owner.name if value.owner is not None else None
        if cid in seen:
            return ("TC", value.offset, owner_name)
        next_seen = seen | {cid}
        return (
            "T",
            tuple(_canonical_value(c, ctx, next_seen) for c in value.cells),
            value.offset,
            owner_name,
        )
    if isinstance(value, tuple):
        return ("TUP", tuple(_canonical_value(x, ctx, seen) for x in value))
    if isinstance(value, list):
        lid = id(value)
        if lid in seen:
            return ("LC",)
        next_seen = seen | {lid}
        return ("LST", tuple(_canonical_value(x, ctx, next_seen) for x in value))
    if isinstance(value, set):
        return ("SET", frozenset(_canonical_value(x, ctx, seen) for x in value))
    if isinstance(value, dict):
        did = id(value)
        if did in seen:
            return ("DC",)
        next_seen = seen | {did}
        return (
            "DCT",
            frozenset(
                (_canonical_value(k, ctx, next_seen), _canonical_value(v, ctx, next_seen))
                for k, v in value.items()
            ),
        )
    return ("U", type(value).__name__, repr(value))


def capture_json_baseline() -> dict[str, Any]:
    """現在のゲーム状態を JSON 差分セーブ用の基準スナップショットとして記録する。"""
    ctx = get_context()
    skip = _provided_names()
    objects_base: dict[str, dict[str, Any]] = {}
    for obj in ctx.world.objects:
        flags = frozenset(str(f) for f in obj.get("FLAGS", ()))
        props = {
            k: _canonical_value(v, ctx)
            for k, v in obj.items()
            if k != "FLAGS"
        }
        objects_base[obj.name] = {
            "parent": obj.parent.name if obj.parent is not None else None,
            "children": tuple(c.name for c in obj.children),
            "flags": flags,
            "props": props,
        }
    globals_base = {
        name: _canonical_value(value, ctx)
        for name, value in ctx.__dict__.items()
        if not _is_internal_name(name) and name not in skip
    }
    return {"objects": objects_base, "globals": globals_base}


class _JsonEncoderState:
    """ZIL の実行時値をタグ付き JSON + 共有セルプールへ変換する。"""

    def __init__(self, ctx: GameContext) -> None:
        self._ctx = ctx
        self._cells_id: dict[int, int] = {}
        self._cells_list: list[list[Any]] = []

    def _register_cells(self, cells: list[Any]) -> int:
        key = id(cells)
        cid = self._cells_id.get(key)
        if cid is None:
            cid = len(self._cells_list) + 1
            self._cells_id[key] = cid
            self._cells_list.append(cells)
        return cid

    def encode(self, value: Any) -> Any:
        if value is None or isinstance(value, (bool, int, float)):
            return value
        if isinstance(value, Word):
            return {"$t": "word", "text": str(value)}
        if isinstance(value, Direction):
            return {"$t": "dir", "name": str(value)}
        if isinstance(value, Flag):
            return {"$t": "flag", "name": str(value)}
        if isinstance(value, GlobalRef):
            return {"$t": "gref", "name": str(value)}
        if isinstance(value, str):
            return value
        if isinstance(value, ZObject):
            return {"$t": "obj", "name": value.name}
        name = getattr(value, "__name__", None)
        if (
            isinstance(value, _types.FunctionType)
            and name in self._ctx.actions.routine_names
            and self._ctx.__dict__.get(name) is value
        ):
            return {"$t": "fn", "name": name}
        if isinstance(value, Table):
            cid = self._register_cells(value.cells)
            return {
                "$t": "table",
                "cid": cid,
                "offset": value.offset,
                "owner": value.owner.name if value.owner is not None else None,
            }
        if isinstance(value, tuple):
            return {"$t": "tuple", "items": [self.encode(x) for x in value]}
        if isinstance(value, set):
            ordered = sorted(value, key=lambda x: (type(x).__name__, str(x)))
            return {"$t": "set", "items": [self.encode(x) for x in ordered]}
        if isinstance(value, list):
            return [self.encode(x) for x in value]
        if isinstance(value, dict):
            if all(type(k) is str for k in value):
                encoded_map = {k: self.encode(v) for k, v in value.items()}
                if "$t" in encoded_map:
                    return {"$t": "raw_dict", "data": encoded_map}
                return encoded_map
            return {
                "$t": "dict",
                "items": [[self.encode(k), self.encode(v)] for k, v in value.items()],
            }
        raise TypeError(f"unsupported value for JSON save: {type(value).__name__}")

    def encode_cells_pool(self) -> dict[str, list[Any]]:
        encoded: dict[str, list[Any]] = {}
        idx = 0
        while idx < len(self._cells_list):
            cells = self._cells_list[idx]
            encoded[str(idx + 1)] = [self.encode(item) for item in cells]
            idx += 1
        return encoded


class _JsonDecoderState:
    """タグ付き JSON + 共有セルプールを ZIL の実行時値へ復元する。"""

    def __init__(self, ctx: GameContext) -> None:
        self._ctx = ctx
        self.obj_by_name: dict[str, ZObject] = {obj.name: obj for obj in ctx.world.objects}
        self.cells_pool: dict[int, list[Any]] = {}
        self.warnings: list[str] = []

    def decode(self, value: Any) -> Any:
        if isinstance(value, list):
            return [self.decode(x) for x in value]
        if isinstance(value, dict):
            tag = value.get("$t")
            if tag is not None:
                if tag == "obj":
                    name = value.get("name")
                    obj = self.obj_by_name.get(name)
                    if obj is None:
                        self.warnings.append(f"missing object {name!r}")
                        return False
                    return obj
                if tag == "fn":
                    name = value.get("name")
                    fn = self._ctx.__dict__.get(name)
                    if fn is None or name not in self._ctx.actions.routine_names:
                        self.warnings.append(f"missing routine {name!r}")
                        return False
                    return fn
                if tag == "word":
                    return _word(str(value.get("text", "")))
                if tag == "dir":
                    return Direction(str(value.get("name", "")))
                if tag == "flag":
                    return Flag(str(value.get("name", "")))
                if tag == "gref":
                    return GlobalRef(str(value.get("name", "")))
                if tag == "table":
                    cid = int(value["cid"])
                    cells = self.cells_pool.setdefault(cid, [])
                    offset = int(value.get("offset", 0))
                    owner_name = value.get("owner")
                    owner = self.obj_by_name.get(owner_name) if owner_name is not None else None
                    return Table(cells, offset, owner)
                if tag == "tuple":
                    return tuple(self.decode(x) for x in value.get("items", ()))
                if tag == "set":
                    return {self.decode(x) for x in value.get("items", ())}
                if tag == "dict":
                    return {self.decode(k): self.decode(v) for k, v in value.get("items", ())}
                if tag == "raw_dict":
                    return {k: self.decode(v) for k, v in value.get("data", {}).items()}
            return {k: self.decode(v) for k, v in value.items()}
        return value


def _encode_random_state(rng: Any) -> dict[str, Any]:
    state = rng.getstate()
    if isinstance(state, int):
        return {"kind": "test_rng", "state": state}
    if isinstance(state, tuple) and len(state) == 3:
        version, internal, gauss_next = state
        return {
            "kind": "py_rng",
            "version": version,
            "state": list(internal),
            "gauss_next": gauss_next,
        }
    return {"kind": "unknown"}


def _restore_random_state(rng: Any, data: Any) -> None:
    if not isinstance(data, dict):
        return
    kind = data.get("kind")
    if kind == "test_rng" and isinstance(rng, _TestRandom):
        state = data.get("state")
        if isinstance(state, int):
            rng.setstate(state)
    elif kind == "py_rng" and isinstance(rng, _random.Random):
        internal = data.get("state")
        if isinstance(internal, list):
            rng.setstate((int(data.get("version", 3)), tuple(internal), data.get("gauss_next")))


def collect_json_state() -> dict[str, Any]:
    """ゲームの状態をホットリスタート対応の JSON 辞書として収集する。

    `_link()` で記録された初期状態 (`initial_json_baseline`) がある場合は、
    初期状態から変化したグローバル変数・オブジェクト差分だけを出力する。
    これにより、ゲームのテキスト・ルーチン・新規オブジェクトを書き換えて再起動した際も
    書き換え後の定義を潰さずにプレイ状態だけを引き継げる。
    """
    ctx = get_context()
    skip = _provided_names()
    baseline = ctx.io.initial_json_baseline
    enc = _JsonEncoderState(ctx)

    globals_out: dict[str, Any] = {}
    base_globals = baseline["globals"] if baseline is not None else None
    for name, value in ctx.__dict__.items():
        if _is_internal_name(name) or name in skip:
            continue
        if base_globals is not None and name in base_globals:
            if _canonical_value(value, ctx) == base_globals[name]:
                continue
        globals_out[name] = enc.encode(value)

    objects_out: dict[str, dict[str, Any]] = {}
    base_objects = baseline["objects"] if baseline is not None else None
    for obj in ctx.world.objects:
        cur_parent = obj.parent.name if obj.parent is not None else None
        cur_children = [c.name for c in obj.children]
        cur_flags = {str(f) for f in obj.get("FLAGS", ())}
        base_obj = base_objects.get(obj.name) if base_objects is not None else None

        entry: dict[str, Any] = {}
        if base_obj is None:
            entry["parent"] = cur_parent
            entry["children"] = cur_children
            if cur_flags:
                entry["flags_add"] = sorted(cur_flags)
            props_encoded = {k: enc.encode(v) for k, v in obj.items() if k != "FLAGS"}
            if props_encoded:
                entry["props"] = props_encoded
        else:
            if cur_parent != base_obj["parent"]:
                entry["parent"] = cur_parent
            if tuple(cur_children) != base_obj["children"]:
                entry["children"] = cur_children
            added_flags = sorted(cur_flags - base_obj["flags"])
            removed_flags = sorted(base_obj["flags"] - cur_flags)
            if added_flags:
                entry["flags_add"] = added_flags
            if removed_flags:
                entry["flags_del"] = removed_flags
            base_props = base_obj["props"]
            changed_props: dict[str, Any] = {}
            for k, v in obj.items():
                if k == "FLAGS":
                    continue
                if k not in base_props or _canonical_value(v, ctx) != base_props[k]:
                    changed_props[k] = enc.encode(v)
            if changed_props:
                entry["props"] = changed_props
            deleted_props = sorted(k for k in base_props if k not in obj)
            if deleted_props:
                entry["props_del"] = deleted_props
        if entry:
            objects_out[obj.name] = entry

    cells_pool = enc.encode_cells_pool()
    return {
        "format": JSON_SAVE_FORMAT,
        "mode": "diff" if baseline is not None else "full",
        "runtime": "python",
        "object_count": len(ctx.world.objects),
        "globals": globals_out,
        "objects": objects_out,
        "cells": cells_pool,
        "random": _encode_random_state(ctx.random),
    }


def apply_json_state(data: dict[str, Any]) -> bool:
    """`collect_json_state` の JSON 辞書を実行中のゲームに反映する。

    オブジェクトは名前で照合し、ゲーム書き換えで追加・削除・順序変更があっても
    可能な限り安全に復元する (ホットリスタート対応)。
    """
    if not isinstance(data, dict) or data.get("format") != JSON_SAVE_FORMAT:
        return False
    ctx = get_context()
    dec = _JsonDecoderState(ctx)

    # 共有テーブルのセルプールを先に復元する
    raw_cells = data.get("cells")
    if isinstance(raw_cells, dict):
        for cid_str, items in raw_cells.items():
            cid = int(cid_str)
            target = dec.cells_pool.setdefault(cid, [])
            target.clear()
            if isinstance(items, list):
                target.extend(dec.decode(item) for item in items)

    # オブジェクトのフラグ・プロパティ・親子関係を復元する
    raw_objects = data.get("objects")
    desired_children: dict[ZObject, list[str]] = {}
    if isinstance(raw_objects, dict):
        for obj_name, entry in raw_objects.items():
            if not isinstance(entry, dict):
                continue
            obj = dec.obj_by_name.get(obj_name)
            if obj is None:
                dec.warnings.append(f"skip removed object {obj_name!r}")
                continue
            flags = obj.get("FLAGS")
            if not isinstance(flags, set):
                flags = set(flags) if flags else set()
                obj["FLAGS"] = flags
            for fl in entry.get("flags_add", ()):
                flags.add(Flag(str(fl)))
            for fl in entry.get("flags_del", ()):
                flags.discard(fl)
                flags.discard(Flag(str(fl)))
            props = entry.get("props")
            if isinstance(props, dict):
                for k, v in props.items():
                    obj[k] = dec.decode(v)
            for k in entry.get("props_del", ()):
                obj.pop(k, None)
            if "parent" in entry:
                parent_name = entry["parent"]
                if parent_name is None:
                    obj.parent = None
                else:
                    parent_obj = dec.obj_by_name.get(parent_name)
                    if parent_obj is None:
                        dec.warnings.append(
                            f"parent {parent_name!r} of {obj_name!r} no longer exists"
                        )
                        obj.parent = None
                    else:
                        obj.parent = parent_obj
            if "children" in entry and isinstance(entry["children"], list):
                desired_children[obj] = [str(c) for c in entry["children"]]

    # 全オブジェクト間で parent <-> children の双方向整合性を修復する
    # (書き換えで新規追加されたオブジェクトの初期配置も保持する)
    actual_children: dict[ZObject, list[ZObject]] = {obj: [] for obj in ctx.world.objects}
    for obj in ctx.world.objects:
        if obj.parent is not None and obj.parent in actual_children:
            actual_children[obj.parent].append(obj)
        elif obj.parent is not None:
            obj.parent = None

    for obj in ctx.world.objects:
        members = actual_children[obj]
        member_set = set(members)
        if obj in desired_children:
            ordered: list[ZObject] = []
            seen_children: set[ZObject] = set()
            for child_name in desired_children[obj]:
                child = dec.obj_by_name.get(child_name)
                if child is not None and child in member_set and child not in seen_children:
                    ordered.append(child)
                    seen_children.add(child)
            for child in members:
                if child not in seen_children:
                    ordered.append(child)
            obj.children = ordered
        else:
            ordered = [c for c in obj.children if c in member_set]
            seen_children = set(ordered)
            for child in members:
                if child not in seen_children:
                    ordered.append(child)
            obj.children = ordered

    # グローバル変数を復元する (新ゲームで消えた変数や定数・ルーチンはスキップ)
    skip = _provided_names()
    raw_globals = data.get("globals")
    if isinstance(raw_globals, dict):
        for name, encoded_val in raw_globals.items():
            if _is_internal_name(name) or name in skip:
                continue
            if name not in ctx.__dict__:
                dec.warnings.append(f"skip unknown global {name!r}")
                continue
            ctx.__dict__[name] = dec.decode(encoded_val)

    _restore_random_state(ctx.random, data.get("random"))

    if dec.warnings:
        summary = ", ".join(dec.warnings[:5])
        extra = f" (+{len(dec.warnings) - 5} more)" if len(dec.warnings) > 5 else ""
        print(f"[ZilRuntime] JSON restore warnings: {summary}{extra}", file=_sys.stderr)
    return True


def SAVE_JSON(slot: str | None = None) -> bool:
    """ゲームの状態を JSON ファイル (`<ゲーム名>.sav.json`) に保存する。

    従来の `SAVE` (pickle) とは別に、人間が読める JSON 形式で初期状態との差分を
    オブジェクト名ベースで保存する。ゲーム書き換え後のホットリスタートに使える。

    Args:
        slot: 任意のスロット名、または `.json` ファイルパス。

    Returns:
        成功すれば True、失敗すれば False。
    """
    explicit = _is_explicit_json_path(slot)
    slot_key = str(slot) if explicit else (_normalize_slot(slot) or "")
    primary = _json_save_path(slot)
    fallback = _fallback_save_path(primary)
    candidates = [primary] if (explicit or fallback == primary) else [primary, fallback]

    try:
        payload = _json.dumps(collect_json_state(), ensure_ascii=False, indent=2)
    except (TypeError, ValueError) as exc:
        print(f"[ZilRuntime] SAVE_JSON serialization failed: {exc}", file=_sys.stderr)
        return False

    for idx, path in enumerate(candidates):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(payload, encoding="utf-8")
        except OSError as exc:
            print(f"[ZilRuntime] SAVE_JSON write failed ({path}): {exc}", file=_sys.stderr)
            if idx + 1 < len(candidates):
                continue
            return False
        get_context().io.last_json_save_paths[slot_key] = path
        return True
    return False


def RESTORE_JSON(slot: str | None = None) -> bool:
    """JSON セーブファイル (`<ゲーム名>.sav.json`) からゲームの状態を復元する。

    Args:
        slot: 任意のスロット名、または `.json` ファイルパス。

    Returns:
        成功すれば True、ファイルがないか壊れている場合は False。
    """
    explicit = _is_explicit_json_path(slot)
    slot_key = str(slot) if explicit else (_normalize_slot(slot) or "")
    primary = _json_save_path(slot)
    fallback = _fallback_save_path(primary)
    last_path = get_context().io.last_json_save_paths.get(slot_key)

    candidates: list[_Path] = []
    for cand in (last_path, primary, fallback):
        if cand is not None and cand not in candidates:
            candidates.append(cand)

    for path in candidates:
        if not path.exists():
            continue
        try:
            data = _json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            print(f"[ZilRuntime] RESTORE_JSON read failed ({path}): {exc}", file=_sys.stderr)
            continue
        if apply_json_state(data):
            get_context().io.last_json_save_paths[slot_key] = path
            return True
        print(f"[ZilRuntime] RESTORE_JSON invalid save data ({path})", file=_sys.stderr)
    return False


def LIST_JSON_SAVES() -> list[str]:
    """現在利用可能な JSON セーブスロット名の一覧を返す。"""
    base = _base_json_save_path()
    suffix = JSON_SAVE_SUFFIX
    stem = base.name[: -len(suffix)] if base.name.lower().endswith(suffix) else base.stem
    slots: set[str] = set()

    dirs_and_prefixes: list[tuple[_Path, str]] = [(base.parent, stem)]
    fb_base = _fallback_save_path(base)
    fb_stem = fb_base.name[: -len(suffix)] if fb_base.name.lower().endswith(suffix) else fb_base.stem
    if fb_base.parent != base.parent or fb_stem != stem:
        dirs_and_prefixes.append((fb_base.parent, fb_stem))

    for directory, prefix in dirs_and_prefixes:
        if not directory.exists():
            continue
        if (directory / f"{prefix}{suffix}").is_file():
            slots.add("default")
        for entry in directory.glob(f"{prefix}.*{suffix}"):
            if not entry.is_file():
                continue
            slot_part = entry.name[len(prefix) + 1 : -len(suffix)]
            if slot_part:
                slots.add(slot_part)
    return sorted(slots)


def HOT_RESTART(slot: str | None = None) -> bool:
    """現在の状態を JSON に保存し、プロセスを再起動して最新コードで即座に再開する。

    ゲーム (ZIL / 生成済み Python コード) を書き換えたあとに呼ぶと、
    書き換え後のコードを読み直したうえで、直前の場所・持ち物・状態から続行できる。

    Args:
        slot: 保存先のスロット名または `.json` パス (省略時は `"hotrestart"`)。

    Returns:
        組み込みモードや保存失敗で再起動しなかった場合は False。
        通常は `os.execv` でプロセスを置き換えるため戻らない。
    """
    ctx = get_context()
    target_slot = slot if slot is not None else "hotrestart"
    if not SAVE_JSON(target_slot):
        return False
    slot_key = str(target_slot) if _is_explicit_json_path(target_slot) else (_normalize_slot(target_slot) or "")
    saved_path = ctx.io.last_json_save_paths.get(slot_key) or _json_save_path(target_slot)
    if ctx.io.embedded:
        return False
    _sys.stdout.flush()
    _os.environ["ZILPY_HOT_LOAD"] = str(saved_path)
    _os.execv(_sys.executable, [_sys.executable, *_sys.argv])
    return True


def _extract_cli_hot_load() -> str | None:
    """コマンドライン引数 `--load-json [slot_or_path]` から読み込み先を取り出す。"""
    argv = _sys.argv[1:]
    for i, arg in enumerate(argv):
        if arg == "--load-json":
            if i + 1 < len(argv) and not argv[i + 1].startswith("-"):
                return argv[i + 1]
            return ""
        if arg.startswith("--load-json="):
            return arg.split("=", 1)[1]
    return None


def _consume_hot_load() -> bool:
    """起動直後の最初の READ で指定された JSON セーブを自動ロードする。"""
    ctx = get_context()
    if not ctx.io.hot_load_pending:
        return False
    ctx.io.hot_load_pending = False
    target = _os.environ.pop("ZILPY_HOT_LOAD", None)
    if target is None:
        target = _extract_cli_hot_load()
    if target is None:
        return False
    slot = target.strip() or None
    if RESTORE_JSON(slot):
        _write(f"[ZilRuntime] Hot-restarted from JSON save ({slot or 'default'}).\n")
        return True
    _write(f"[ZilRuntime] Failed to hot-load JSON save ({slot or 'default'}).\n")
    return False


# ほかのモジュールの名前 (関数の中からだけ使う)。循環 import を避けるため末尾で読む
from .context import (  # noqa: E402  (呼ぶときにだけ要る名前。循環 import を避けるため末尾で読む)
    JSON_SAVE_SUFFIX,
    SAVE_SUFFIX,
    ZG,
    ZilQuit,
    ZilRestart,
    _TestRandom,
    _new_random,
    get_context,
)
from .exits import (  # noqa: E402
    GlobalRef,
)
from .io import (  # noqa: E402
    _write,
)
from .objects import (  # noqa: E402  (呼ぶときにだけ要る名前。循環 import を避けるため末尾で読む)
    Direction,
    Flag,
    ZObject,
)
from .screen import (  # noqa: E402  (呼ぶときにだけ要る名前。循環 import を避けるため末尾で読む)
    reset_upper_screen,
)
from .tables import (  # noqa: E402
    Table,
)
from .vocab import (  # noqa: E402  (呼ぶときにだけ要る名前。循環 import を避けるため末尾で読む)
    _PROVIDERS,
    Word,
    _word,
)
