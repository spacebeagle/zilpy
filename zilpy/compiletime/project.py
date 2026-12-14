"""変換の前に全ファイルを走査して集める情報 (共有名・オブジェクト名・フラグ名・
コンパイル時の値・TELL の書式指定子)。

refactor-plan.md Phase 1-4 で ZilNodes.py から分けた。
"""

import re
import sys
from collections.abc import Callable, Iterable

from zilpy.constants import (
    GLOBAL_DEFINING_FORMS,
    INTEGER_RE,
)
from zilpy.compiletime.mdl import FALSE, Atom, MdlError, MdlEvaluator, MString, to_ast
from zilpy.compiletime.static_eval import zilch_branch
from zilpy.front.nodes import (
    ZExp,
    ZList,
    ZNode,
    ZString,
    ZSymbol,
    form_name,
    is_false_constant,
    is_ignorable,
    to_identifier,
    zil_text,
)


def collect_global_names(nodes: Iterable[ZNode]) -> set[str]:
    """AST から、全モジュールで共有される名前 (グローバル) を集める。
    ROUTINE・GLOBAL・CONSTANT・OBJECT などの定義名と、SETG の代入先が対象。

    Args:
        nodes: 走査するノードの並び。

    Returns:
        Python の識別子に変換した名前の集合。
    """
    names: set[str] = set()

    def walk(node: ZNode) -> None:
        if isinstance(node, ZExp):
            if node.item is not None:
                walk(node.item)
            return
        if not isinstance(node, ZList):
            return
        branch = zilch_branch(node)
        if branch is not None:
            for item in branch:  # コンパイラ (ZILCH) が選ぶ節だけを読む
                walk(item)
            return
        if form_name(node) in GLOBAL_DEFINING_FORMS | {"SETG"}:
            args = [item for item in node.items[1:] if not is_ignorable(item)]
            while args and isinstance(args[0], ZExp) and args[0].item is not None:
                args[0] = args[0].item
            if args and isinstance(args[0], ZSymbol):
                names.add(to_identifier(args[0].text))
        for item in node.items:
            walk(item)

    for node in nodes:
        walk(node)
    return names


def collect_object_names(nodes: Iterable[ZNode]) -> set[str]:
    """AST から、OBJECT・ROOM の定義名を集める。

    物体は呼び出せないので、物体と同じ名前のフォームは組み込み命令の呼び出しになる
    (例: Trinity の UPDATE-SCORE の <SOUND 1> は効果音命令で、物体 SOUND ではない)。

    Args:
        nodes: 走査するノードの並び。

    Returns:
        Python の識別子に変換した名前の集合。
    """
    names: set[str] = set()

    def walk(node: ZNode) -> None:
        if isinstance(node, ZExp):
            if node.item is not None:
                walk(node.item)
            return
        if not isinstance(node, ZList):
            return
        branch = zilch_branch(node)
        if branch is not None:
            for item in branch:
                walk(item)
            return
        if form_name(node) in ("OBJECT", "ROOM"):
            args = [item for item in node.items[1:] if not is_ignorable(item)]
            if args and isinstance(args[0], ZSymbol):
                names.add(to_identifier(args[0].text))
            return
        for item in node.items:
            walk(item)

    for node in nodes:
        walk(node)
    return names


def _walk_object_forms(nodes: Iterable[ZNode], visit: "Callable[[ZList], None]") -> None:
    """OBJECT・ROOM の定義を、%<COND> の ZILCH の枝の中も含めて順に visit に渡す (コメントは除く)。"""

    def walk(node: ZNode) -> None:
        if is_ignorable(node):
            return
        if isinstance(node, ZExp):
            if node.item is not None:
                walk(node.item)
            return
        if not isinstance(node, ZList):
            return
        branch = zilch_branch(node)
        if branch is not None:
            for item in branch:
                walk(item)
            return
        if form_name(node) in ("OBJECT", "ROOM"):
            visit(node)
            return
        for item in node.items:
            walk(item)

    for node in nodes:
        walk(node)


OBJECT_TABLE_NAME = "ZILPY-OBJECTS"


def collect_object_order(nodes: Iterable[ZNode]) -> list[str]:
    """OBJECT・ROOM の名前 (ZIL の名前) を、定義の順に集める。"""
    names: list[str] = []

    def visit(obj: ZList) -> None:
        args = [item for item in obj.items[1:] if not is_ignorable(item)]
        if args and isinstance(args[0], ZSymbol):
            names.append(args[0].text)

    _walk_object_forms(nodes, visit)
    return names


def _is_last_object_step(node: ZNode) -> str | None:
    """番号のループの終わりの判定なら、ループの変数の名前を返す。

    `<IGRTR? OBJ ,LAST-OBJECT>` か `<G? <SET OBJ <+ .OBJ 1>> ,LAST-OBJECT>` (Bureaucracy)。
    """
    if not isinstance(node, ZList) or node.kind != "angle":
        return None
    parts = [item for item in node.items if not is_ignorable(item)]
    if len(parts) != 3 or not isinstance(parts[2], ZSymbol) or parts[2].text.upper() != ",LAST-OBJECT":
        return None
    head = form_name(node)
    if head == "IGRTR?" and isinstance(parts[1], ZSymbol):
        return parts[1].text
    if head == "G?" and isinstance(parts[1], ZList) and form_name(parts[1]) == "SET":
        inner = [item for item in parts[1].items if not is_ignorable(item)]
        if len(inner) == 3 and isinstance(inner[1], ZSymbol):
            return inner[1].text
    return None


def uses_object_numbers(nodes: Iterable[ZNode]) -> bool:
    """番号で物体を数えるループ (MOBY-FIND の `<IGRTR? OBJ ,LAST-OBJECT>`) があるか。"""

    def walk(node: ZNode) -> bool:
        if isinstance(node, ZExp):
            return node.item is not None and walk(node.item)
        if not isinstance(node, ZList):
            return False
        if _is_last_object_step(node) is not None:
            return True
        return any(walk(item) for item in node.items)

    return any(walk(node) for node in nodes)


def rewrite_object_number_loops(nodes: list[ZNode], object_order: list[str]) -> int:
    """物体を 1 から LAST-OBJECT まで番号で数えるループを、物体の表で動くようにする。

    ZILCH は LAST-OBJECT に最後の物体の番号を入れるが、ソースでは 0 のまま。ZilPy の物体は
    番号を持たないので、定義の順の物体の表 ZILPY-OBJECTS (LTABLE) を作り、LAST-OBJECT を
    物体の数にして、ループの中の .OBJ を <GET ,ZILPY-OBJECTS .OBJ> にする
    (例: MOBY-FIND。どこにも置かれていない物も名前で探せる)。

    Returns:
        書き換えたループの数。
    """
    count = 0

    def rewrite_uses(node: ZNode, var: str) -> ZNode:
        if isinstance(node, ZSymbol) and node.text == "." + var:
            return ZList(
                "angle",
                [ZSymbol("GET", node.span), ZSymbol("," + OBJECT_TABLE_NAME, node.span), node],
                node.span,
            )
        if isinstance(node, ZList) and _is_last_object_step(node) is None:
            node.items = [rewrite_uses(item, var) for item in node.items]
        elif isinstance(node, ZExp) and node.kind in ("EVAL", "QUOTE") and node.item is not None:
            node.item = rewrite_uses(node.item, var)
        return node

    def find_step(node: ZNode) -> str | None:
        """ループの中 (入れ子の COND など) にある、番号のループの終わりの判定の変数。"""
        if not isinstance(node, ZList):
            return None
        var = _is_last_object_step(node)
        if var is not None:
            return var
        return next((v for v in map(find_step, node.items) if v is not None), None)

    def walk(node: ZNode) -> None:
        nonlocal count
        if isinstance(node, ZExp):
            if node.item is not None:
                walk(node.item)
            return
        if not isinstance(node, ZList):
            return
        if form_name(node) == "REPEAT":
            var = find_step(node)
            if var is not None:
                node.items = [rewrite_uses(item, var) for item in node.items]
                count += 1
                return
        for item in node.items:
            walk(item)

    for index, node in enumerate(list(nodes)):
        if form_name(node) in ("CONSTANT", "MSETG") and isinstance(node, ZList):
            parts = [item for item in node.items if not is_ignorable(item)]
            if len(parts) == 3 and isinstance(parts[1], ZSymbol) and parts[1].text.upper() == "LAST-OBJECT":
                parts[2] = ZSymbol(str(len(object_order)), node.span)
                node.items = parts
                table = ZList(
                    "angle",
                    [ZSymbol("LTABLE", node.span), *(ZSymbol(name, node.span) for name in object_order)],
                    node.span,
                )
                decl = ZList("angle", [ZSymbol("GLOBAL", node.span), ZSymbol(OBJECT_TABLE_NAME, node.span), table], node.span)
                nodes.insert(nodes.index(node) + 1, decl)
        walk(node)
    return count


def collect_global_variables(nodes: Iterable[ZNode]) -> set[str]:
    """<GLOBAL NAME ...> で宣言されたグローバル変数の名前 (大文字) を集める。"""
    names: set[str] = set()

    def walk(node: ZNode) -> None:
        if isinstance(node, ZExp):
            if node.item is not None:
                walk(node.item)
            return
        if not isinstance(node, ZList):
            return
        branch = zilch_branch(node)
        if branch is not None:
            for item in branch:
                walk(item)
            return
        if form_name(node) == "GLOBAL":
            args = [item for item in node.items[1:] if not is_ignorable(item)]
            if args and isinstance(args[0], ZSymbol):
                names.add(args[0].text.upper())
            return
        for item in node.items:
            walk(item)

    for node in nodes:
        walk(node)
    return names


# 本体の先頭の引数リストで、ローカル変数を作るフォーム
_BINDING_FORMS = frozenset({"PROG", "REPEAT", "BIND", "DO", "MAP-CONTENTS", "MAP-DIRECTIONS"})


def _bound_names(arg_list: ZNode) -> set[str]:
    """引数リスト `(A "OPT" (B 1) "AUX" C)` で作られるローカル変数の名前 (大文字)。"""
    names: set[str] = set()
    if not isinstance(arg_list, ZList) or arg_list.kind != "paren":
        return names
    for item in arg_list.items:
        if isinstance(item, ZSymbol):
            names.add(item.text.lstrip("'").upper())
        elif isinstance(item, ZList) and item.kind == "paren":
            first = next((p for p in item.items if not is_ignorable(p)), None)
            if isinstance(first, ZSymbol):
                names.add(first.text.lstrip("'").upper())
    return names


def rewrite_global_sets(nodes: Iterable[ZNode], global_variables: set[str]) -> int:
    """ルーチンの中の、ローカル変数でない名前への <SET NAME ...> を <SETG NAME ...> にする。

    ZILCH は、SET の代入先がそのルーチンのローカル変数でなければ、同じ名前のグローバル変数に
    代入する。作品には SETG のつもりで SET と書いた所がある (例: Plundered Hearts の SPICES-F の
    `<SET LAFOND-LOOKING <>>`。これがローカルの代入になると Lafond の部屋から出られない)。
    書き換えるのは、名前が GLOBAL で宣言されていて、ルーチンの引数・PROG などの束縛になく、
    本体で `.NAME` として読まれてもいないときだけ。

    Returns:
        書き換えた SET の数。
    """
    count = 0

    def binding_names(node: ZNode) -> set[str]:
        names: set[str] = set()
        if isinstance(node, ZExp):
            return binding_names(node.item) if node.item is not None else names
        if not isinstance(node, ZList):
            return names
        if form_name(node) in _BINDING_FORMS:
            args = [item for item in node.items[1:] if not is_ignorable(item)]
            if args and isinstance(args[0], ZSymbol) and len(args) > 1:
                args = args[1:]  # 活性化の名前 (<PROG NAME (...) ...>)
            if args:
                names |= _bound_names(args[0])
        for item in node.items:
            names |= binding_names(item)
        return names

    def local_reads(node: ZNode) -> set[str]:
        if isinstance(node, ZSymbol):
            return {node.text[1:].upper()} if node.text.startswith(".") else set()
        if isinstance(node, ZExp):
            return local_reads(node.item) if node.item is not None else set()
        if isinstance(node, ZList):
            return set().union(*(local_reads(item) for item in node.items)) if node.items else set()
        return set()

    def rewrite(node: ZNode, locals_: set[str]) -> None:
        nonlocal count
        if isinstance(node, ZExp):
            if node.item is not None:
                rewrite(node.item, locals_)
            return
        if not isinstance(node, ZList):
            return
        if form_name(node) == "SET" and node.kind == "angle":
            parts = [item for item in node.items if not is_ignorable(item)]
            if len(parts) >= 2 and isinstance(parts[1], ZSymbol):
                name = parts[1].text.upper()
                if name in global_variables and name not in locals_:
                    head = parts[0]
                    node.items[node.items.index(head)] = ZSymbol("SETG", head.span)
                    count += 1
        for item in node.items:
            rewrite(item, locals_)

    def walk(node: ZNode) -> None:
        if isinstance(node, ZExp):
            if node.item is not None:
                walk(node.item)
            return
        if not isinstance(node, ZList):
            return
        if form_name(node) == "ROUTINE" and node.kind == "angle":
            parts = [item for item in node.items[1:] if not is_ignorable(item)]
            arg_list = next((p for p in parts[1:] if isinstance(p, ZList) and p.kind == "paren"), None)
            body = parts[parts.index(arg_list) + 1:] if arg_list is not None else parts[1:]
            locals_ = _bound_names(arg_list) if arg_list is not None else set()
            for item in body:
                locals_ |= binding_names(item) | local_reads(item)
            for item in body:
                rewrite(item, locals_)
            return
        for item in node.items:
            walk(item)

    for node in nodes:
        walk(node)
    return count


def collect_direction_names(nodes: Iterable[ZNode]) -> set[str]:
    """AST から、<DIRECTIONS NORTH SOUTH ...> で宣言された方向の名前 (大文字) を集める。"""
    names: set[str] = set()
    for node in nodes:
        if form_name(node) == "DIRECTIONS" and isinstance(node, ZList):
            names |= {item.text.upper() for item in node.items[1:] if isinstance(item, ZSymbol)}
    return names


def rewrite_non_exit_to(nodes: list[ZNode], direction_names: set[str]) -> int:
    """方向でないプロパティの (NAME TO VALUE) を (NAME VALUE) に書き換える。

    出口の構文 (DIR TO ROOM) は、プロパティ名が方向のときだけ。Starcross は鍵の穴に合う
    鍵を (KEY TO CLEAR-KEY) と書き、<GETP .SLOT ,P?KEY> を物体と比べる (ZILCH では
    TO は値にならない)。方向が 1 つも宣言されていない作品では何もしない。

    Returns:
        書き換えたプロパティの数。
    """
    if not direction_names:
        return 0
    count = 0

    def visit(obj: ZList) -> None:
        nonlocal count
        for item in obj.items[2:]:
            if not isinstance(item, ZList):
                continue
            parts = [part for part in item.items if not is_ignorable(part)]
            if (
                len(parts) == 3
                and isinstance(parts[0], ZSymbol)
                and isinstance(parts[1], ZSymbol)
                and parts[1].text.upper() == "TO"
                and parts[0].text.upper() not in direction_names
                and parts[0].text.upper() not in ("IN", "LOC")
            ):
                item.items = [part for part in item.items if part is not parts[1]]
                count += 1

    _walk_object_forms(nodes, visit)
    return count


def collect_flag_names(nodes: Iterable[ZNode]) -> set[str]:
    """AST から、オブジェクトの FLAGS と SYNTAX の (FIND ...) に書かれたフラグ名を集める。
    フラグ (例: OPENBIT) はコンパイラが定義する定数で、変数ではない。
    生成コードでは名前そのものを文字列として扱うため、事前に集めておく。
    どのオブジェクトにも付かず、SYNTAX の FIND にだけ現れるフラグもある
    (例: Deadline の RMUNGBIT)。

    Args:
        nodes: 走査するノードの並び。

    Returns:
        フラグ名 (大文字) の集合。
    """
    names: set[str] = set()

    def walk(node: ZNode) -> None:
        if isinstance(node, ZExp):
            if node.item is not None:
                walk(node.item)
            return
        if not isinstance(node, ZList):
            return
        if node.kind == "paren" and node.items:
            head = node.items[0]
            if isinstance(head, ZSymbol) and head.text.upper() == "FLAGS":
                names.update(
                    item.text for item in node.items[1:] if isinstance(item, ZSymbol)
                )
            elif (
                isinstance(head, ZSymbol)
                and head.text.upper() == "FIND"
                and len(node.items) == 2
                and isinstance(node.items[1], ZSymbol)
            ):
                names.add(node.items[1].text)
        for item in node.items:
            walk(item)

    for node in nodes:
        walk(node)
    return names


def collect_bit_synonyms(nodes: Iterable[ZNode]) -> dict[str, str]:
    """AST のトップレベルの `<BIT-SYNONYM FIRST ALIAS ...>` から、フラグの別名を集める。

    BIT-SYNONYM は、ALIAS を FIRST と同じビットにする (同じフラグとして扱う) 宣言
    (例: Bureaucracy の <BIT-SYNONYM TOUCHED CONNECTED>)。

    Args:
        nodes: 走査するノードの並び。

    Returns:
        別名 -> 元のフラグ名 の辞書。
    """
    synonyms: dict[str, str] = {}
    for node in nodes:
        if form_name(node) != "BIT-SYNONYM" or not isinstance(node, ZList):
            continue
        names = [item.text for item in node.items[1:] if isinstance(item, ZSymbol) and not is_ignorable(item)]
        if len(names) < 2:
            continue
        first = names[0]
        for alias in names[1:]:
            if alias != first:
                synonyms[alias] = first
    return synonyms


def resolve_bit_synonyms(synonyms: dict[str, str]) -> dict[str, str]:
    """別名の別名をたどり、どの別名も最終的な元のフラグ名を指すようにする。

    Args:
        synonyms: 別名 -> 元のフラグ名 の辞書。

    Returns:
        別名 -> 最終的な元のフラグ名 の辞書。
    """
    resolved: dict[str, str] = {}
    for alias in synonyms:
        target, seen = synonyms[alias], {alias}
        while target in synonyms and target not in seen:
            seen.add(target)
            target = synonyms[target]
        resolved[alias] = target
    return resolved


def rename_bit_synonyms(nodes: Iterable[ZNode], synonyms: dict[str, str]) -> None:
    """AST の中のフラグの別名を、元のフラグ名に置き換える (その場で書き換える)。

    `,ALIAS` のような接頭辞付きのシンボルも置き換える。

    Args:
        nodes: 書き換えるノードの並び。
        synonyms: 別名 -> 元のフラグ名 の辞書 (resolve_bit_synonyms の結果)。
    """
    if not synonyms:
        return

    def walk(node: ZNode | None) -> None:
        if isinstance(node, ZSymbol):
            body = node.text.lstrip(",.")
            target = synonyms.get(body)
            if target is not None:
                node.text = node.text[: len(node.text) - len(body)] + target
        elif isinstance(node, ZExp):
            walk(node.item)
        elif isinstance(node, ZList):
            for item in node.items:
                walk(item)

    for node in nodes:
        walk(node)


def _define_globals_field(spec: ZNode) -> tuple[ZSymbol, ZNode | None] | None:
    """DEFINE-GLOBALS のフィールドの指定 `(NAME[:DECL] [BYTE|WORD] [初期値])` を読む。

    Returns:
        (名前のシンボル, 初期値)。初期値がなければ None。読めなければ None。
    """
    if not (isinstance(spec, ZList) and spec.kind == "paren"):
        return None
    parts = [item for item in spec.items if not is_ignorable(item)]
    if not parts:
        return None
    head = parts[0]
    while isinstance(head, ZExp) and head.item is not None:
        head = head.item
    if not isinstance(head, ZSymbol):
        return None
    name = ZSymbol(head.text.split(":", 1)[0], head.span)
    rest = parts[1:]
    if rest and isinstance(rest[0], ZSymbol) and rest[0].text.upper() in ("BYTE", "WORD"):
        rest = rest[1:]
    return name, (rest[0] if rest else None)


def expand_define_globals(nodes: list[ZNode]) -> tuple[list[ZNode], set[str]]:
    """トップレベルの `<DEFINE-GLOBALS TABLE (NAME ...) ...>` を、フィールドごとの GLOBAL 宣言にする。

    DEFINE-GLOBALS (Infocom のライブラリ。Bureaucracy) は、フィールドを 1 つの表にまとめ、
    `<NAME>` で読み `<NAME 値>` で書くアクセサを作る。ZilPy では、フィールドを同じ名前の
    GLOBAL にし、アクセサの呼び出しを rewrite_define_globals_access で `,NAME` と
    `<SETG NAME 値>` に置き換える (表そのものの名前は使われないので宣言しない)。
    BYTE の指定 (表の中でバイトにするか) は値の範囲だけの違いなので無視する。

    Args:
        nodes: トップレベルのノードの並び。

    Returns:
        (置き換えたノードの並び, フィールドの名前 (大文字) の集合)。DEFINE-GLOBALS がなければ
        (nodes そのもの, 空の集合)。
    """
    fields: set[str] = set()
    rebuilt: list[ZNode] = []
    for node in nodes:
        if form_name(node) != "DEFINE-GLOBALS" or not isinstance(node, ZList):
            rebuilt.append(node)
            continue
        for spec in node.items[2:]:
            field = None if is_ignorable(spec) else _define_globals_field(spec)
            if field is None:
                continue
            name, value = field
            fields.add(name.text.upper())
            init = value if value is not None else ZSymbol("0", spec.span)
            rebuilt.append(ZList("angle", [ZSymbol("GLOBAL", spec.span), name, init], spec.span))
    return (rebuilt, fields) if fields else (nodes, fields)


def rewrite_define_globals_access(nodes: Iterable[ZNode], fields: set[str]) -> None:
    """DEFINE-GLOBALS のアクセサの呼び出しを、グローバルの読み書きに置き換える (その場で書き換える)。

    `<NAME>` は `,NAME`、`<NAME 値>` は `<SETG NAME 値>` になる。

    Args:
        nodes: 書き換えるノードの並び。
        fields: フィールドの名前 (大文字)。expand_define_globals の結果を全ファイル分集めたもの。
    """
    if not fields:
        return

    def replacement(node: ZNode) -> ZNode | None:
        if not (isinstance(node, ZList) and node.kind == "angle" and node.items):
            return None
        head = node.items[0]
        if not (isinstance(head, ZSymbol) and head.text.upper() in fields):
            return None
        args = [item for item in node.items[1:] if not is_ignorable(item)]
        if not args:
            return ZSymbol("," + head.text, head.span)
        if len(args) == 1:
            return ZList("angle", [ZSymbol("SETG", head.span), ZSymbol(head.text, head.span), args[0]], node.span)
        return None

    def walk(node: ZNode | None) -> None:
        if isinstance(node, ZExp):
            if node.item is not None:
                new = replacement(node.item)
                if new is not None:
                    node.item = new
                walk(node.item)
        elif isinstance(node, ZList):
            for index, item in enumerate(node.items):
                new = replacement(item)
                if new is not None:
                    node.items[index] = new
                walk(node.items[index])

    for node in nodes:
        walk(node)


def _quoted_options(items: list[ZNode]) -> dict[str, ZNode]:
    """`'NTH GETB 'PUT PUTB` や `('NTH GETB) ('PUT PUTB)` の形の指定を読む (キーは大文字)。"""
    options: dict[str, ZNode] = {}
    index = 0
    while index < len(items):
        item = items[index]
        if isinstance(item, ZList) and item.kind == "paren":
            inner = [part for part in item.items if not is_ignorable(part)]
            if len(inner) == 2 and isinstance(inner[0], ZExp) and isinstance(inner[0].item, ZSymbol):
                options[inner[0].item.text.upper()] = inner[1]
        elif isinstance(item, ZExp) and item.kind == "QUOTE" and isinstance(item.item, ZSymbol):
            key = item.item.text.upper()
            if key in ("NTH", "PUT") and index + 1 < len(items):
                options[key] = items[index + 1]
                index += 1
            else:
                options[key] = item.item
        index += 1
    return options


StructLayout = list[tuple[str, str, int, "ZNode | None"]]


def expand_defstructs(
    nodes: list[ZNode],
) -> tuple[list[ZNode], dict[str, tuple[str, str, int]], dict[str, StructLayout]]:
    """NEWSTRUC の `<DEFSTRUCT NAME (TABLE オプション...) (FIELD 型 オプション... [初期値]) ...>` から、
    フィールドのアクセサを作る。

    DEFSTRUCT (MDL のライブラリ NEWSTRUC。Bureaucracy の FIELD・DIR-ENTRY) は、表の決まった位置を
    読み書きするアクセサを定める。`<FIELD-X .F>` は `<GETB .F 7>`、`<FIELD-X .F 3>` は
    `<PUTB .F 7 3>` になる (rewrite_defstruct_access)。

    - フィールドの位置は、宣言の順に START-OFFSET から 1 ずつ増える
    - 読み書きの命令は、フィールドの `'NTH 命令 'PUT 命令`、なければ構造体の `('NTH 命令) ('PUT 命令)`、
      なければファイルの `<SET-DEFSTRUCT-FILE-DEFAULTS ...>` の指定
    - DEFSTRUCT と SET-DEFSTRUCT-FILE-DEFAULTS のフォームは取り除く (コンストラクタ MAKE-NAME は
      作らない。使うのはコンパイル時の関数だけ)

    Args:
        nodes: 1 ファイルのトップレベルのノードの並び。

    Returns:
        (取り除いたノードの並び, アクセサの名前 (大文字) -> (読む命令, 書く命令, 位置),
        構造体の名前 (大文字) -> [(フィールド (大文字), 書く命令, 位置, 既定値の式)])。
        構造体の並びは、コンパイル時のコンストラクタ `<MAKE-名前 ...>` に使う (mdl.py)。
        既定値は、`'NONE` やないフィールドでは None。DEFSTRUCT がなければ (nodes そのもの, 空, 空)。
    """
    accessors: dict[str, tuple[str, str, int]] = {}
    structs: dict[str, StructLayout] = {}
    defaults: dict[str, ZNode] = {}
    kept: list[ZNode] = []
    changed = False
    for node in nodes:
        name = form_name(node)
        if name == "SET-DEFSTRUCT-FILE-DEFAULTS" and isinstance(node, ZList):
            defaults = _quoted_options([item for item in node.items[1:] if not is_ignorable(item)])
            changed = True
            continue
        if name != "DEFSTRUCT" or not isinstance(node, ZList):
            kept.append(node)
            continue
        changed = True
        parts = [item for item in node.items[2:] if not is_ignorable(item)]
        if not parts or not isinstance(parts[0], ZList):
            continue
        header = [item for item in parts[0].items if not is_ignorable(item)]
        struct_options = {**defaults, **_quoted_options(header[1:])}
        start = struct_options.get("START-OFFSET")
        offset = int(start.text) if isinstance(start, ZSymbol) and INTEGER_RE.fullmatch(start.text) else 0
        layout: StructLayout = []
        for spec in parts[1:]:
            if not (isinstance(spec, ZList) and spec.kind == "paren"):
                continue
            items = [item for item in spec.items if not is_ignorable(item)]
            if not items or not isinstance(items[0], ZSymbol):
                continue
            options = {**struct_options, **_quoted_options(items[2:])}
            getter, putter = options.get("NTH"), options.get("PUT")
            field_name = items[0].text.split(":", 1)[0].upper()
            if isinstance(getter, ZSymbol) and isinstance(putter, ZSymbol):
                accessors[field_name] = (getter.text, putter.text, offset)
                layout.append((field_name, putter.text, offset, _defstruct_default(items[2:])))
            offset += 1
        struct_name = next((item for item in node.items[1:] if not is_ignorable(item)), None)
        if isinstance(struct_name, ZSymbol):
            structs[struct_name.text.upper()] = layout
    return (kept if changed else nodes), accessors, structs


def _defstruct_default(items: list[ZNode]) -> ZNode | None:
    """DEFSTRUCT のフィールドの指定 (型より後) から既定値の式を取り出す。'NONE やなければ None。"""
    index = 0
    default: ZNode | None = None
    while index < len(items):
        item = items[index]
        if isinstance(item, ZExp) and item.kind == "QUOTE" and isinstance(item.item, ZSymbol):
            if item.item.text.upper() in ("NTH", "PUT"):
                index += 2
                continue
            if item.item.text.upper() == "NONE":
                return None
        default = item
        index += 1
    return default


def rewrite_defstruct_access(nodes: Iterable[ZNode], accessors: dict[str, tuple[str, str, int]]) -> None:
    """DEFSTRUCT のアクセサの呼び出しを、表の読み書きの命令に置き換える (その場で書き換える)。

    `<NAME 表>` は `<読む命令 表 位置>`、`<NAME 表 値>` は `<書く命令 表 位置 値>` になる。

    Args:
        nodes: 書き換えるノードの並び。
        accessors: expand_defstructs の結果を全ファイル分集めたもの。
    """
    if not accessors:
        return

    def replacement(node: ZNode) -> ZNode | None:
        if not (isinstance(node, ZList) and node.kind == "angle" and node.items):
            return None
        head = node.items[0]
        if not isinstance(head, ZSymbol):
            return None
        accessor = accessors.get(head.text.upper())
        if accessor is None:
            return None
        getter, putter, offset = accessor
        args = [item for item in node.items[1:] if not is_ignorable(item)]
        position = ZSymbol(str(offset), head.span)
        if len(args) == 1:
            return ZList("angle", [ZSymbol(getter, head.span), args[0], position], node.span)
        if len(args) == 2:
            return ZList("angle", [ZSymbol(putter, head.span), args[0], position, args[1]], node.span)
        return None

    def walk(node: ZNode | None) -> None:
        if isinstance(node, ZExp):
            if node.item is not None:
                new = replacement(node.item)
                if new is not None:
                    node.item = new
                walk(node.item)
        elif isinstance(node, ZList):
            for index, item in enumerate(node.items):
                new = replacement(item)
                if new is not None:
                    node.items[index] = new
                walk(node.items[index])

    for node in nodes:
        walk(node)


def strip_adecls(nodes: list[ZNode]) -> None:
    """MDL の型の宣言 (ADECL) を取り除く (その場で書き換える)。

    MDL では、値や変数の名前の後ろに `:型` を付けて型を宣言できる。ZilPy の変換には意味がない。

    - `<ZRANDOM 3>:FIX` (式の後ろの `:FIX`): `:FIX` のシンボルを取り除く
    - `.N:FIX`・`,X:FIX`・`"AUX" N:FIX`・`*:STRING`: `:` より後ろを取り除く
    - `PTR:<OR FIX FALSE>`・`.INT:<PRIMTYPE VECTOR>` (`名前:` の後ろに型のフォーム): `:` と
      型のフォームを取り除く

    例: Bureaucracy の `<+ <ZRANDOM 3>:FIX 5>`、`(PTR:<OR FIX FALSE> ,P-LEXSTART)`。
    """

    def strip(items: list[ZNode]) -> None:
        index = 0
        while index < len(items):
            item = items[index]
            if isinstance(item, ZSymbol) and ":" in item.text and not item.text.startswith("\\"):
                text = item.text
                colon = text.index(":")
                drop_next = text.endswith(":")
                if colon == 0:
                    del items[index]  # 式の後ろの `:FIX`。`:` だけなら次の型のフォームも取り除く
                    if text == ":":
                        _drop_next_value(items, index)
                    continue
                items[index] = ZSymbol(text[:colon], item.span)
                if drop_next:
                    _drop_next_value(items, index + 1)
            elif isinstance(item, ZList):
                strip(item.items)
            elif isinstance(item, ZExp) and item.item is not None and not is_ignorable(item):
                if isinstance(item.item, ZList):
                    strip(item.item.items)
                elif (
                    isinstance(item.item, ZSymbol)
                    and ":" in item.item.text[1:]
                    and not item.item.text.startswith("\\")  # 文字 !\: はそのまま
                ):
                    item.item = ZSymbol(item.item.text.split(":", 1)[0], item.item.span)
            index += 1

    strip(nodes)


def _drop_next_value(items: list[ZNode], index: int) -> None:
    """items の index 以降で、最初のコメントでない要素 (型のフォーム) を取り除く。"""
    while index < len(items) and is_ignorable(items[index]):
        index += 1
    if index < len(items):
        del items[index]


def referenced_globals(nodes: Iterable[ZNode], names: Iterable[str]) -> set[str]:
    """names (大文字) のうち、nodes の中で `,NAME` として参照されているもの (コメントの中は除く)。"""
    wanted = {name.upper() for name in names}
    found: set[str] = set()

    def walk(node: ZNode) -> None:
        if isinstance(node, ZSymbol):
            if node.text.startswith(",") and node.text[1:].upper() in wanted:
                found.add(node.text[1:].upper())
        elif isinstance(node, ZList):
            for item in node.items:
                walk(item)
        elif isinstance(node, ZExp) and node.item is not None and not is_ignorable(node):
            walk(node.item)

    for node in nodes:
        walk(node)
    return found


DEFINE20_RE = re.compile(r"<\s*DEFINE20\s+([^\s()<>\"]+)", re.IGNORECASE)
SETG20_RE = re.compile(r"<\s*SETG20\s+([^\s()<>\"]+)", re.IGNORECASE)


def _calls_any(node: ZNode, names: set[str]) -> bool:
    """node の中に、names (大文字) のどれかを先頭に持つフォームがあるか。"""
    if isinstance(node, ZList):
        if node.kind == "angle" and node.items and isinstance(node.items[0], ZSymbol):
            if node.items[0].text.upper() in names:
                return True
        return any(_calls_any(item, names) for item in node.items)
    if isinstance(node, ZExp) and node.item is not None and not is_ignorable(node):
        return _calls_any(node.item, names)
    return False


def evaluate_compile_time_forms(
    nodes: list[ZNode],
    evaluator: MdlEvaluator,
    compile_time_defines: set[str],
    compile_time_setgs: set[str],
    macro_names: Iterable[str],
    emitted: set[str],
) -> dict[int, list[ZNode]]:
    """MDL がファイルを読み込むときに実行するトップレベルのフォームを、変換時に評価する。

    MDL-ZIL の作品 (Bureaucracy) は、ファイルを読み込む間に MDL のコードを実行して、表や宣言を
    作る。ZilPy はコンパイラ (ZILCH) の役をするので、ファイルを走査するとき (読み込みと同じ順) に
    評価器で実行し、その結果で置き換える。

    - `<SETG20 NAME 値>` (MDL だけのグローバル): 値を評価して評価器のグローバルにする。値が
      数・文字列・アトムでなければ (表やベクタ。mumble.zil の TST)、フォームは取り除く
    - DEFINE20 の関数の呼び出し (`<LD-FILE "...">`): 実行して、取り除く
    - マクロの呼び出しで、宣言を作るもの (`<BUILD-FORM ...>` の `<EVAL <FORM GLOBAL ...>>`):
      作った宣言で置き換える。宣言を作らないマクロの呼び出しは、そのまま (変換のときに展開する)
    - 値に DEFINE20 の関数か DEFSTRUCT のコンストラクタの呼び出しがある CONSTANT・GLOBAL
      (`<CONSTANT HACK-DIR <DIR-ENTRY ...>>`): 値を評価した結果 (表など) で置き換える

    Args:
        nodes: 1 ファイルのトップレベルのノードの並び。
        evaluator: 作品の評価器 (このファイルの DEFINE と CONSTANT を登録したあとのもの)。
        compile_time_defines: DEFINE20 の名前 (大文字)。
        compile_time_setgs: SETG20 の名前 (大文字)。
        macro_names: 作品のマクロ (DEFMAC) の名前 (大文字)。
        emitted: これまでに作った宣言の原文 (同じ宣言を 2 度作らない。更新する)。

    Returns:
        トップレベルのノードの位置 (span.start) -> 置き換えるノードの並び (空なら取り除く)。
    """
    macros = set(macro_names)
    value_calls = compile_time_defines | {"MAKE-" + name for name in evaluator.structs}
    replacements: dict[int, list[ZNode]] = {}

    def warn(node: ZNode, error: MdlError) -> None:
        print(
            f"Warning: {_shorten_text(zil_text(node))} at line {node.span.line} could not be evaluated"
            f" at compile time: {error}",
            file=sys.stderr,
        )

    def new_declarations() -> list[ZNode]:
        out = []
        for declaration in evaluator.take_declarations():
            text = zil_text(declaration)
            if text not in emitted:
                emitted.add(text)
                out.append(declaration)
        return out

    for node in nodes:
        if not (isinstance(node, ZList) and node.kind == "angle"):
            continue
        name = form_name(node)
        if name is None:
            continue
        args = [item for item in node.items[1:] if not is_ignorable(item)]
        key = node.span.start
        if name == "SETG" and len(args) == 2 and isinstance(args[0], ZSymbol):
            if args[0].text.upper() not in compile_time_setgs:
                continue
            try:
                value = evaluator.run(args[1])
            except MdlError as error:
                warn(node, error)
                continue
            evaluator.compile_globals[args[0].text.upper()] = value
            if not (isinstance(value, (int, MString, Atom)) or value is FALSE):
                replacements[key] = new_declarations()
        elif name in compile_time_defines:
            try:
                evaluator.run(node)
            except MdlError as error:
                warn(node, error)
            replacements[key] = new_declarations()
        elif name in macros:
            try:
                evaluator.run(node)
            except MdlError:
                evaluator.take_declarations()
                continue
            declarations = new_declarations()
            if declarations:
                replacements[key] = declarations
        elif (
            name in ("CONSTANT", "GLOBAL")
            and len(args) == 2
            and isinstance(args[0], ZSymbol)
            and _calls_any(args[1], value_calls)
        ):
            try:
                value = evaluator.run(args[1])
                new_value = to_ast(value, args[1].span)
            except MdlError as error:
                warn(node, error)
                continue
            declaration = ZList("angle", [node.items[0], args[0], new_value], node.span)
            replacements[key] = [*new_declarations(), declaration]
            if name == "CONSTANT":
                evaluator.constant_forms[args[0].text.upper()] = new_value
    return replacements


def apply_compile_time_results(nodes: list[ZNode], replacements: dict[int, list[ZNode]]) -> list[ZNode]:
    """evaluate_compile_time_forms の結果で、トップレベルのノードを置き換える。"""
    if not replacements:
        return nodes
    out: list[ZNode] = []
    for node in nodes:
        if isinstance(node, ZList) and node.kind == "angle" and node.span.start in replacements:
            out.extend(replacements[node.span.start])
        else:
            out.append(node)
    return out


def _shorten_text(text: str, limit: int = 60) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def drop_loaded_includes(nodes: list[ZNode], is_loaded: Callable[[str], bool]) -> list[ZNode]:
    """トップレベルの `<INCLUDE "NAME" ...>` のうち、どのファイルもすでにプログラムに読み込まれて
    いるものを取り除く。

    INCLUDE は MDL のパッケージ (ZSECTION) の定義を読み込む指示 (Bureaucracy)。ZilPy は全ファイルの
    定義を走査してから変換するので、読み込み済みのファイルの INCLUDE は何もしない。読み込まれて
    いないファイルを含む INCLUDE は残す (定義が足りないことに気づけるように)。

    Args:
        nodes: トップレベルのノードの並び。
        is_loaded: ファイル名がプログラムに読み込まれているか。

    Returns:
        取り除いたノードの並び (取り除くものがなければ nodes そのもの)。
    """
    kept: list[ZNode] = []
    dropped = False
    for node in nodes:
        if form_name(node) == "INCLUDE" and isinstance(node, ZList):
            names = [item for item in node.items[1:] if not is_ignorable(item)]
            if names and all(isinstance(item, ZString) and is_loaded(item.text) for item in names):
                dropped = True
                continue
        kept.append(node)
    return kept if dropped else nodes


def _is_oblist_form(node: ZNode) -> bool:
    """MDL のアトムの表 (oblist) を操作するだけのフォームか (`<LOOKUP "X" <ROOT>>`、その OR・AND)。"""
    name = form_name(node)
    if not isinstance(node, ZList) or name is None:
        return False
    args = [item for item in node.items[1:] if not is_ignorable(item)]
    if name in ("LOOKUP", "INSERT"):
        return True
    return name in ("OR", "AND") and bool(args) and all(_is_oblist_form(arg) for arg in args)


def drop_oblist_forms(nodes: list[ZNode]) -> list[ZNode]:
    """トップレベルの、MDL のアトムの表を操作するだけのフォームを取り除く。

    例: Bureaucracy の `<OR <LOOKUP "DEBUGGING?" <ROOT>> <INSERT "DEBUGGING?" <ROOT>>>`
    (ロード時に DEBUGGING? のアトムを ROOT に作る)。生成コードでは意味がない。

    Returns:
        取り除いたノードの並び (取り除くものがなければ nodes そのもの)。
    """
    kept = [node for node in nodes if not _is_oblist_form(node)]
    return nodes if len(kept) == len(nodes) else kept


def _contains_form(node: ZNode | None, name: str) -> bool:
    """node の中 (node 自身を含む) に `<name ...>` のフォームがあるか。"""
    if isinstance(node, ZExp):
        return node.kind not in ("SEMI", "QUOTE") and _contains_form(node.item, name)
    if not isinstance(node, ZList):
        return False
    if form_name(node) == name:
        return True
    return any(_contains_form(item, name) for item in node.items)


def _no_answer(node: ZList) -> ZNode | None:
    """ロード時の対話の REPEAT から、「N」と答えたときに返す式を探す。

    `<COND ... (<MEMQ .CHR "Nn"> ... <RETURN 式>) ...>` の節の 式 を返す。
    """
    for item in node.items:
        if not isinstance(item, ZList):
            continue
        if form_name(item) == "COND":
            for clause in item.items[1:]:
                if not (isinstance(clause, ZList) and clause.kind == "paren"):
                    continue
                parts = [p for p in clause.items if not is_ignorable(p)]
                if not parts or form_name(parts[0]) != "MEMQ" or not isinstance(parts[0], ZList):
                    continue
                chars = [p for p in parts[0].items[1:] if isinstance(p, ZString)]
                if not chars or "N" not in chars[0].text.upper():
                    continue
                for body in parts[1:]:
                    if form_name(body) == "RETURN" and isinstance(body, ZList):
                        args = [p for p in body.items[1:] if not is_ignorable(p)]
                        if len(args) == 1:
                            return args[0]
        found = _no_answer(item)
        if found is not None:
            return found
    return None


def answer_load_prompts(nodes: list[ZNode]) -> list[ZNode]:
    """MDL でロードするときの対話 (キー入力 <TYI> を待つトップレベルの REPEAT) を、「N」と答えたときの式に置き換える。

    例: Suspect の
    `<REPEAT (CHR) <PRINC "Debugging? (Y or N): " ,OUTCHAN> <SET CHR <TYI>> <COND ... (<MEMQ .CHR "Nn"> ... <RETURN <SETG DEBUGGING? <>>>) ...>>`
    は `<SETG DEBUGGING? <>>` になる。ZilPy はコンパイラの役をするので、対話はせず、デバッグ用のコードを外す側を選ぶ。
    「N」の答えが見つからない REPEAT は、そのまま残す。

    Args:
        nodes: トップレベルのノードの並び。

    Returns:
        置き換えたノードの並び (置き換えがなければ nodes そのもの)。
    """
    result: list[ZNode] | None = None
    for index, node in enumerate(nodes):
        if form_name(node) != "REPEAT" or not isinstance(node, ZList) or not _contains_form(node, "TYI"):
            continue
        answer = _no_answer(node)
        if answer is None:
            continue
        if result is None:
            result = list(nodes)
        result[index] = answer
    return nodes if result is None else result


def collect_tell_indicators(nodes: Iterable[ZNode]) -> dict[str, tuple[str, bool]]:
    """後期の作品の `<TELL-TOKENS ...>` の宣言から、書式指定子とルーチンの対応を読み取る。

    例: `<TELL-TOKENS (CRLF CR) <CRLF> D * <DPRINT .X> ...>` (Spellbreaker では D が DPRINT、
    THE が THE-PRINT)。`DEFMAC TELL` で指定子を定める作品の対応は、評価器でマクロを
    展開して作る (compiletime/tell.py。refactor-plan.md Phase 3-4 でパターン読みから置き換えた)。

    Args:
        nodes: トップレベルのノード。

    Returns:
        指定子 (大文字) と、(ルーチン名 (大文字), 直後の引数を取るか) の対応。
    """
    indicators: dict[str, tuple[str, bool]] = {}
    def read_tell_tokens(node: ZList) -> None:
        # <TELL-TOKENS 名前 [引数の型...] <ルーチン ...> ...> の並び。名前は 1 つのアトムか、
        # (CRLF CR) のような別名の並び。引数の型の * は「直後の引数を 1 つ取る」。
        # `D ,PRSO <DPRINT-PRSO>` のように特定の引数に限った指定は、* の指定
        # (`D * <DPRINT .X>`) の特殊化なので読み飛ばす。
        names: list[str] = []
        args: list[ZNode] = []
        for item in node.items[1:]:
            if is_ignorable(item):
                continue
            routine = form_name(item)
            if not names:
                names = token_names(item)  # 名前 (フォームになることはない)
            elif routine is None:
                args.append(item)  # 引数の型 (* や ,PRSO)
            else:
                if all(isinstance(arg, ZSymbol) and arg.text == "*" for arg in args):
                    for name in names:
                        indicators.setdefault(name, (routine, bool(args)))
                names, args = [], []

    def token_names(item: ZNode) -> list[str]:
        if isinstance(item, ZSymbol):
            return [item.text.upper()]
        if isinstance(item, ZList) and item.kind == "paren":
            return [part.text.upper() for part in item.items if isinstance(part, ZSymbol)]
        return []

    for node in nodes:
        if isinstance(node, ZList) and form_name(node) == "TELL-TOKENS":
            read_tell_tokens(node)
    return indicators


def collect_static_values(nodes: Iterable[ZNode]) -> dict[str, int]:
    """トップレベルの `<SETG NAME 整数>` から、コンパイル時に決まる値を集める。
    `<SETG ZORK-NUMBER 1>` のような値は、`%<COND (<==? ,ZORK-NUMBER 1> ...)>` の
    ようにコンパイル時の条件分岐で使われるため、変換時に評価できるようにする。

    Args:
        nodes: トップレベルのノードの並び。

    真偽値の `<SETG NAME T>` / `<SETG NAME <>>` は 1 / 0 として集める。
    ZilPy はコンパイラ (ZILCH) の役をするので、トップレベルの
    `<COND (<GASSIGNED? ZILCH> ...) (ELSE ...)>` の中は ZILCH 側の節だけを読む
    (例: Spellbreaker の `<SETG ZDEBUGGING? <>>` は、デバッグ用のコードを外す)。

    Returns:
        Python の識別子に変換した名前から整数値への辞書。
    """
    values: dict[str, int] = {}

    def static_int(node: ZNode) -> int | None:
        if isinstance(node, ZSymbol):
            if INTEGER_RE.fullmatch(node.text):
                return int(node.text)
            if node.text.upper() == "T":
                return 1
            return None
        return 0 if is_false_constant(node) else None

    def visit(items: Iterable[ZNode]) -> None:
        for node in items:
            if not isinstance(node, ZList):
                continue
            branch = zilch_branch(node)
            if branch is not None:
                visit(branch)  # コンパイラ (ZILCH) が選ぶ節だけを読む
                continue
            name = form_name(node)
            if name == "COMPILATION-FLAG":
                flag = compilation_flag(node)
                if flag is not None:
                    values[flag[0]] = flag[1]
                continue
            if name != "SETG":
                continue
            args = [item for item in node.items[1:] if not is_ignorable(item)]
            if len(args) == 2 and isinstance(args[0], ZSymbol):
                value = static_int(args[1])
                if value is not None:
                    values[to_identifier(args[0].text)] = value

    visit(nodes)
    return values


def compilation_flag(node: ZList) -> tuple[str, int] | None:
    """`<COMPILATION-FLAG NAME [VALUE]>` (または `-DEFAULT`) から (識別子, 値) を返す。

    NAME はアトムか文字列。VALUE を省くと真 (1)。`<>` は偽 (0)、T は真、整数はその値。
    値が変換時に決まらなければ None。
    """
    args = [item for item in node.items[1:] if not is_ignorable(item)]
    if not args or not isinstance(args[0], (ZSymbol, ZString)):
        return None
    if len(args) == 1:
        return to_identifier(args[0].text), 1
    value = args[1]
    if isinstance(value, ZSymbol):
        if INTEGER_RE.fullmatch(value.text):
            return to_identifier(args[0].text), int(value.text)
        if value.text.upper() == "T":
            return to_identifier(args[0].text), 1
        return None
    if is_false_constant(value):
        return to_identifier(args[0].text), 0
    return None


def collect_flag_defaults(nodes: Iterable[ZNode]) -> dict[str, int]:
    """トップレベルの `<COMPILATION-FLAG-DEFAULT NAME VALUE>` の既定値を集める。

    既定値は、どのファイルでも `<COMPILATION-FLAG NAME ...>` が定義していないときだけ使う。
    ファイルの読み込み順に関係なくそうなるよう、ProjectBuilder は全ファイルを走査し終えてから
    static_values に足す (setdefault)。
    """
    defaults: dict[str, int] = {}

    def visit(items: Iterable[ZNode]) -> None:
        for node in items:
            if not isinstance(node, ZList):
                continue
            branch = zilch_branch(node)
            if branch is not None:
                visit(branch)
                continue
            if form_name(node) == "COMPILATION-FLAG-DEFAULT":
                flag = compilation_flag(node)
                if flag is not None:
                    defaults.setdefault(flag[0], flag[1])

    visit(nodes)
    return defaults


def collect_replaced_definitions(nodes: Iterable[ZNode]) -> set[str]:
    """`<REPLACE-DEFINITION NAME ...>` で置き換えられる名前 (大文字) を集める。

    同じ名前の `<DEFAULT-DEFINITION NAME ...>` は変換しない (作品が置き換えたため)。
    """
    names: set[str] = set()
    for node in nodes:
        if isinstance(node, ZList) and form_name(node) == "REPLACE-DEFINITION":
            args = [item for item in node.items[1:] if not is_ignorable(item)]
            if args and isinstance(args[0], ZSymbol):
                names.add(args[0].text.upper())
    return names


def collect_zstart(nodes: Iterable[ZNode]) -> str | None:
    """`<ZSTART NAME>` で指定された開始ルーチンの識別子名を返す (なければ None)。"""
    result: str | None = None
    for node in nodes:
        if isinstance(node, ZList) and form_name(node) == "ZSTART":
            args = [item for item in node.items[1:] if not is_ignorable(item)]
            if len(args) == 1 and isinstance(args[0], ZSymbol):
                result = to_identifier(args[0].text)
    return result


def collect_significant_chars(nodes: Iterable[ZNode]) -> tuple[int | None, int | None]:
    """`<CONSTANT|SETG P-PSOFF N>` と `<VERSION ...>` から辞書の区別文字数を推定する。

    Returns:
        (P-PSOFF 由来の文字数, VERSION 由来の文字数)。未検出の要素は None。
    """
    from_psoff: int | None = None
    from_version: int | None = None

    def visit(items: Iterable[ZNode]) -> None:
        nonlocal from_psoff, from_version
        for node in items:
            if not isinstance(node, ZList):
                continue
            branch = zilch_branch(node)
            if branch is not None:
                visit(branch)
                continue
            name = form_name(node)
            if name in ("CONSTANT", "SETG"):
                args = [item for item in node.items[1:] if not is_ignorable(item)]
                if (
                    len(args) == 2
                    and isinstance(args[0], ZSymbol)
                    and args[0].text.upper() == "P-PSOFF"
                    and isinstance(args[1], ZSymbol)
                    and INTEGER_RE.fullmatch(args[1].text)
                ):
                    from_psoff = 9 if int(args[1].text) > 4 else 6
            elif name == "VERSION":
                args = [item for item in node.items[1:] if not is_ignorable(item)]
                if args and isinstance(args[0], ZSymbol):
                    ver = args[0].text.upper()
                    if ver in ("EZIP", "XZIP", "YZIP"):
                        from_version = 9
                    elif ver == "ZIP":
                        from_version = 6

    visit(nodes)
    return from_psoff, from_version
