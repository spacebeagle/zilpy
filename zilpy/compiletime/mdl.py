"""コンパイル時の MDL 評価器 (refactor-plan.md Phase 3、§2.3)。

ゲームの `DEFMAC` と、それが呼ぶ補助の `DEFINE` (`MULTIFROB` など) を、変換時に
ZIL の AST をデータとして実行して展開する。ZILCH が MDL インタプリタの上で
やっていたことと同じ。扱うのは、14 作品のマクロが使う MDL のサブセットだけ。

値の表し方:
- FIX: int / STRING: MString / CHARACTER: Char / ATOM: Atom (名前で同一視する)
- `.X`: LVal、`,X`: GVal (どちらも TYPE? では LVAL・GVAL であり、FORM でもある。
  古い MDL では `.X` は `<LVAL X>` という FORM だったため。Deadline の TELL は
  `<TYPE? .E FORM>` だけで `.X` を受け付ける)
- LIST・FORM: MList。要素はセル (Cell) の連鎖で持ち、REST や CHTYPE は連鎖を共有する
  (PUTREST で後ろをつなぎ替える MULTIFROB が、この共有に頼っている)
- `#FALSE ()` と `<>`: FALSE
- `'X`: Quote (評価すると X)、`!X`: Segment (リストの中で X の要素を展開する)
- 評価器が中身を見ない AST (`%<...>`・`#BYTE` など): Opaque

変換時に値の分からない `,X` (GVAL) は、評価しても `,X` のまま残す (生成コードで
実行時に読む)。ローカル変数は MDL と同じく動的に束縛する (TELL マクロの FUNCTION が、
外側のマクロの `.A` を読むため)。

評価器が対応していない機能に当たると MdlError を投げる。呼び出し側は、そのマクロを
展開せずに警告を出す。
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from zilpy.compiletime.static_eval import gassigned
from zilpy.constants import AUX_MARKERS, INTEGER_RE, OPTIONAL_MARKERS, PART_OF_SPEECH_VALUES
from zilpy.front.nodes import Span, ZExp, ZList, ZNode, ZString, ZSymbol, form_name, is_ignorable, to_identifier

# 1 回の展開で評価する式の数の上限 (無限ループを止める)
MAX_STEPS = 200_000


class MdlError(Exception):
    """評価器が式を評価できなかった (未対応の機能・ERROR の呼び出し・型の誤り)。"""


# ----------------------------------------------------------------------
# 値
# ----------------------------------------------------------------------


@dataclass(frozen=True)
class Atom:
    name: str

    def __repr__(self) -> str:
        return self.name


@dataclass(frozen=True)
class LVal:
    name: str

    def __repr__(self) -> str:
        return "." + self.name


@dataclass(frozen=True)
class GVal:
    name: str

    def __repr__(self) -> str:
        return "," + self.name


@dataclass(frozen=True)
class MString:
    text: str

    def __repr__(self) -> str:
        return repr(self.text)


@dataclass(frozen=True)
class Char:
    ch: str

    def __repr__(self) -> str:
        return "!\\" + self.ch


class _False:
    def __repr__(self) -> str:
        return "<>"


FALSE = _False()


@dataclass(eq=False)
class Cell:
    car: object
    cdr: Cell | None = None


@dataclass(eq=False)
class MList:
    """LIST・FORM。head から始まるセルの連鎖。"""

    kind: str  # "LIST" | "FORM"
    head: Cell | None
    span: Span | None = None

    @staticmethod
    def of(kind: str, items: Iterable[object], span: Span | None = None) -> MList:
        head: Cell | None = None
        tail: Cell | None = None
        for item in items:
            cell = Cell(item)
            if tail is None:
                head = cell
            else:
                tail.cdr = cell
            tail = cell
        return MList(kind, head, span)

    def items(self) -> Iterator[object]:
        cell = self.head
        while cell is not None:
            yield cell.car
            cell = cell.cdr

    def __len__(self) -> int:
        return sum(1 for _ in self.items())

    def __repr__(self) -> str:
        inner = " ".join(repr(item) for item in self.items())
        return f"<{inner}>" if self.kind == "FORM" else f"({inner})"


@dataclass(frozen=True)
class Quote:
    value: object


@dataclass(frozen=True)
class Segment:
    value: object


@dataclass(frozen=True)
class Opaque:
    node: ZNode


class _WordTail:
    """表にワード (2 バイト) で書いた値の、2 バイト目。"""

    def __repr__(self) -> str:
        return "<word>"


WORD_TAIL = _WordTail()


@dataclass(eq=False)
class CTable:
    """コンパイル時に作る ZIL の表 (`<ITABLE n (BYTE)>`。Bureaucracy の BUILD-FORM・DIR-ENTRY)。

    実行時の Table (zilrt/tables.py) と同じく、バイト位置ごとのセルで持つ。ワードで書いた値は
    先頭のセルに置き、次のセルを WORD_TAIL にする。生成コードには `<TABLE ...>` のフォームとして
    出力する (to_ast。ワードの値はそのまま、バイトの値は `#BYTE` を付ける)。

    Attributes:
        cells: バイト位置ごとの値。
        pure: `(PURE)` の表か (ITABLE の `(BYTE PURE)`)。
        type_name: CHTYPE で付けた型の名前 (DEFSTRUCT の名前。TYPE? で使う)。
    """

    cells: list[object]
    pure: bool = False
    type_name: str = "TABLE"

    def read(self, pos: int) -> object:
        if not 0 <= pos < len(self.cells):
            raise MdlError(f"table index {pos} out of range")
        value = self.cells[pos]
        return 0 if value is WORD_TAIL else value

    def write(self, pos: int, value: object, word: bool) -> None:
        if not 0 <= pos < len(self.cells) - (1 if word else 0):
            raise MdlError(f"table index {pos} out of range")
        self.cells[pos] = value
        if word:
            self.cells[pos + 1] = WORD_TAIL


@dataclass(eq=False)
class MBuffer:
    """書き換えられる文字列 (ISTRING) とベクタ (IVECTOR)。REST は同じ中身を共有する。"""

    items: list[object]
    offset: int = 0
    is_string: bool = True

    def values(self) -> list[object]:
        tail = self.items[self.offset :]
        return [Char(ch) for ch in tail] if self.is_string else list(tail)  # type: ignore[arg-type]


@dataclass(eq=False)
class Channel:
    """`<OPEN "READ" ファイル名>` で開いたファイル (Bureaucracy の mumble.zil の LD-FILE)。"""

    text: str
    pos: int = 0


@dataclass
class Function:
    """DEFINE・DEFMAC・FUNCTION で作った関数。"""

    name: str
    params: list[Param]
    body: list[object]
    is_macro: bool = False
    span: Span | None = None


@dataclass(frozen=True)
class Param:
    name: str
    section: str  # "req" | "opt" | "aux" | "args" | "tuple"
    quoted: bool
    default: object | None  # 既定値の式 (評価前)。なければ None


@dataclass
class Builtin:
    name: str
    fn: Callable[..., object]
    special: bool = False  # True なら引数を評価せずに渡す (FSUBR)


def truthy(value: object) -> bool:
    return value is not FALSE


# ----------------------------------------------------------------------
# AST との変換
# ----------------------------------------------------------------------


def from_ast(node: ZNode) -> object:
    """AST のノードを MDL の値 (データ) にする。"""
    if isinstance(node, ZSymbol):
        text = node.text
        if INTEGER_RE.fullmatch(text):
            return int(text)
        if len(text) > 1 and text[0] == ".":
            return LVal(text[1:])
        if len(text) > 1 and text[0] == ",":
            return GVal(text[1:])
        return Atom(text)
    if isinstance(node, ZString):
        return MString(node.text)
    if isinstance(node, ZList):
        kind = "FORM" if node.kind == "angle" else "LIST"
        # 式の後ろの型の宣言 (`<2 .FIELD>:STRING` の `:STRING`。ADECL) は読み飛ばす
        return MList.of(
            kind,
            (from_ast(item) for item in node.items if not is_ignorable(item) and not _is_adecl(item)),
            node.span,
        )
    if isinstance(node, ZExp):
        if node.kind == "QUOTE" and node.item is not None:
            return Quote(from_ast(node.item))
        if node.kind == "LOAD" and node.item is not None:
            item = node.item
            if isinstance(item, ZSymbol) and len(item.text) == 2 and item.text[0] == "\\":
                return Char(item.text[1])  # !\M は文字
            return Segment(from_ast(item))
    return Opaque(node)


def _is_adecl(node: ZNode) -> bool:
    return isinstance(node, ZSymbol) and len(node.text) > 1 and node.text[0] == ":"


def _table_ast(table: CTable, span: Span) -> ZNode:
    """コンパイル時の表を `<TABLE [(PURE)] ワードの値 #BYTE バイトの値 ...>` のフォームにする。"""
    items: list[ZNode] = [ZSymbol("TABLE", span)]
    if table.pure:
        items.append(ZList("paren", [ZSymbol("PURE", span)], span))
    cells = table.cells
    index = 0
    while index < len(cells):
        cell = cells[index]
        if index + 1 < len(cells) and cells[index + 1] is WORD_TAIL:
            items.append(to_ast(cell, span))
            index += 2
            continue
        if cell is WORD_TAIL:
            cell = 0
        elif isinstance(cell, Char):
            cell = ord(cell.ch)
        items.append(ZExp("#BYTE", to_ast(cell, span), span))
        index += 1
    return ZList("angle", items, span)


def to_ast(value: object, span: Span) -> ZNode:
    """MDL の値を AST のノードに戻す。span は新しく作るノードに付ける位置。"""
    if isinstance(value, bool):
        raise MdlError(f"not a ZIL value: {value!r}")
    if isinstance(value, int):
        return ZSymbol(str(value), span)
    if isinstance(value, Atom):
        return ZSymbol(value.name, span)
    if isinstance(value, LVal):
        return ZSymbol("." + value.name, span)
    if isinstance(value, GVal):
        return ZSymbol("," + value.name, span)
    if isinstance(value, MString):
        return ZString(value.text, span)
    if isinstance(value, Char):
        return ZExp("LOAD", ZSymbol("\\" + value.ch, span), span)
    if value is FALSE:
        return ZList("angle", [], span)
    if isinstance(value, MList):
        items = list(value.items())
        own = value.span or span
        if (
            value.kind == "FORM"
            and len(items) == 2
            and isinstance(items[0], Atom)
            and items[0].name in ("GVAL", "LVAL")
            and isinstance(items[1], Atom)
        ):
            # <GVAL X> は ,X、<LVAL X> は .X と同じ
            prefix = "," if items[0].name == "GVAL" else "."
            return ZSymbol(prefix + items[1].name, own)
        kind = "angle" if value.kind == "FORM" else "paren"
        return ZList(kind, [to_ast(item, own) for item in items], own)
    if isinstance(value, Quote):
        return ZExp("QUOTE", to_ast(value.value, span), span)
    if isinstance(value, Segment):
        return ZExp("LOAD", to_ast(value.value, span), span)
    if isinstance(value, Opaque):
        return value.node
    if isinstance(value, CTable):
        return _table_ast(value, span)
    if isinstance(value, MBuffer) and value.is_string:
        return ZString("".join(str(ch) for ch in value.items[value.offset :]), span)
    raise MdlError(f"cannot turn {type(value).__name__} into ZIL code")


# ----------------------------------------------------------------------
# 制御の脱出
# ----------------------------------------------------------------------


class _Return(Exception):
    def __init__(self, value: object) -> None:
        self.value = value


class _MapRet(Exception):
    def __init__(self, values: list[object]) -> None:
        self.values = values


class _MapStop(Exception):
    def __init__(self, values: list[object]) -> None:
        self.values = values


_UNASSIGNED = object()  # "AUX" で初期値のない変数など (ASSIGNED? が偽)


def _strip_decl(name: str) -> str:
    """`STR:STRING` のような、型の宣言の付いた変数の名前から本体を取り出す。"""
    return name.split(":", 1)[0] if ":" in name[1:] and "!-" not in name else name


def _base_name(name: str) -> str:
    """`RETURN!-` のような、OBLIST の指定の付いた名前から本体を取り出す。"""
    return name[:-2] if name.endswith("!-") and len(name) > 2 else name


# ----------------------------------------------------------------------
# 評価器
# ----------------------------------------------------------------------


@dataclass
class MdlEvaluator:
    """MDL のサブセットの評価器。関数 (DEFINE・DEFMAC) を登録して、マクロを展開する。"""

    functions: dict[str, Function] = field(default_factory=dict)
    # コンパイル時に値の決まるグローバル (トップレベルの <SETG X T>・<SETG X <>>・<SETG X 3>)。
    # `%<...>` で DEFINE を呼ぶとき (call) だけ使う。マクロの展開 (expand) では `,X` のまま
    # 残す (例: Zork の <SETG C-ENABLED? 0> を ENABLE の展開に 0 として埋め込まない。
    # 生成コードが実行時に同じグローバルを読むので、意味は同じ)
    globals: dict[str, object] = field(default_factory=dict)
    # <GASSIGNED? X> の判定に使う (static_eval.gassigned。StaticEvaluator と同じ規則)。
    # static_values はコンパイル時に決まる値 (識別子 -> 整数)、defined_names はソースのどこかで
    # 定義される名前 (識別子)。ProjectBuilder が全ファイルを走査したあとで設定する
    static_values: dict[str, int] = field(default_factory=dict)
    defined_names: set[str] | None = None
    # コンパイル時の関数が <SETG> したグローバル (名前は大文字)。SETG20 (MDL だけのグローバル) と、
    # Bureaucracy の BUILD-FORM の CURRENT-FORM-NAME・FIELDS など
    compile_globals: dict[str, object] = field(default_factory=dict)
    # トップレベルの <CONSTANT 名前 値> (MSETG) の値の式 (名前は大文字)。数が要る場所
    # (<+ ,FIELD-DATA-OFFSET 3> など) と `,.X` で、値を評価して使う
    constant_forms: dict[str, ZNode] = field(default_factory=dict)
    # DEFSTRUCT の構造体: 名前 (大文字) -> [(フィールド (大文字), 書く命令, 位置, 既定値の式)]。
    # コンストラクタ <MAKE-名前 '名前 表 'フィールド 値 ...> に使う
    structs: dict[str, list[tuple[str, str, int, ZNode | None]]] = field(default_factory=dict)
    # <OPEN "READ" ファイル名> でファイルを探すフォルダ (作品のフォルダ)
    source_dir: Path | None = None
    # run の間に <EVAL <FORM GLOBAL 名前 値>> などで作った宣言 (take_declarations で取り出す)
    declarations: list[ZNode] = field(default_factory=list)
    _use_globals: bool = False
    _collecting: bool = False
    _span: Span = field(default_factory=lambda: Span(0, 0, 0, 0))
    _constant_values: dict[str, object] = field(default_factory=dict)
    _frames: list[dict[str, object]] = field(default_factory=list)
    _steps: int = 0

    def __post_init__(self) -> None:
        self._builtins: dict[str, Builtin] = {}
        self._install_builtins()

    # -------------------------------------------------- 登録

    def define(self, node: ZList) -> Function | None:
        """`<DEFINE NAME (ARGS) BODY...>` / `<DEFMAC ...>` を登録する。"""
        items = [item for item in node.items if not is_ignorable(item)]
        if len(items) < 3 or not isinstance(items[1], ZSymbol):
            return None
        rest = items[2:]
        if isinstance(rest[0], ZSymbol) and len(rest) > 1:
            rest = rest[1:]  # 活性化名
        if not (isinstance(rest[0], ZList) and rest[0].kind == "paren"):
            return None
        fn = Function(
            items[1].text,
            _parse_params(from_ast(rest[0])),
            [from_ast(item) for item in rest[1:]],
            is_macro=form_name(node) == "DEFMAC",
            span=node.span,
        )
        self.functions[items[1].text.upper()] = fn
        return fn

    # -------------------------------------------------- 展開

    def expand(self, name: str, args: list[ZNode], span: Span) -> ZNode:
        """マクロ name を、引数 args (評価前の AST) で展開した AST を返す。

        Raises:
            MdlError: 展開できなかった。
        """
        fn = self.functions.get(name.upper())
        if fn is None or not fn.is_macro:
            raise MdlError(f"{name} is not a macro")
        self._frames = []
        self._steps = 0
        try:
            value = self._apply(fn, [from_ast(arg) for arg in args], evaluated=False)
        except (_Return, _MapRet, _MapStop) as e:
            raise MdlError(f"{type(e).__name__[1:]} outside of its form") from None
        except RecursionError:
            raise MdlError("recursion too deep") from None
        return to_ast(value, span)

    def call(self, name: str, args: list[ZNode], span: Span) -> ZNode:
        """コンパイル時の関数 (DEFINE) を呼んだ結果を AST で返す (`%<DEBUG-CODE ...>` など)。

        Raises:
            MdlError: 呼べなかった。
        """
        fn = self.functions.get(name.upper())
        if fn is None or fn.is_macro:
            raise MdlError(f"{name} is not a compile-time function")
        self._frames = []
        self._steps = 0
        self._use_globals = True
        try:
            value = self._apply(fn, [from_ast(arg) for arg in args], evaluated=False)
        except (_Return, _MapRet, _MapStop) as e:
            raise MdlError(f"{type(e).__name__[1:]} outside of its form") from None
        except RecursionError:
            raise MdlError("recursion too deep") from None
        finally:
            self._use_globals = False
        return to_ast(value, span)

    def run(self, node: ZNode) -> object:
        """トップレベルのフォームを、MDL がファイルを読み込むときと同じく評価した値を返す。

        コンパイル時の関数の呼び出し (`<LD-FILE ...>`)、副作用のあるマクロの呼び出し
        (`<BUILD-FORM ...>`)、コンパイル時の関数を呼ぶ CONSTANT の値 (`<DIR-ENTRY ...>`) に使う。
        評価の途中で作った宣言は take_declarations で取り出す。

        Raises:
            MdlError: 評価できなかった。
        """
        self._frames = [{}]
        self._steps = 0
        self._use_globals = True
        self._collecting = True
        self._span = node.span
        self.declarations = []
        try:
            return self.eval(from_ast(node))
        except (_Return, _MapRet, _MapStop) as e:
            raise MdlError(f"{type(e).__name__[1:]} outside of its form") from None
        except RecursionError:
            raise MdlError("recursion too deep") from None
        finally:
            self._use_globals = False
            self._collecting = False
            self._frames = []

    def take_declarations(self) -> list[ZNode]:
        """run の間に作った宣言 (`<GLOBAL ...>`・`<CONSTANT ...>`) を取り出す。"""
        declarations, self.declarations = self.declarations, []
        return declarations

    def known_global(self, name: str) -> object | None:
        """`,NAME` の値がコンパイル時に分かれば、その値 (分からなければ None)。

        コンパイル時の関数が SETG した値、CONSTANT (MSETG) の値の式を評価した値、
        トップレベルの SETG の整数の値の順に探す。
        """
        key = name.upper()
        if key in self.compile_globals:
            return self.compile_globals[key]
        if key in self.constant_forms:
            if key not in self._constant_values:
                self._constant_values[key] = None  # 自分を参照する定義で止まらないように
                saved = self._frames
                self._frames = [{}]
                try:
                    value = self.eval(from_ast(self.constant_forms[key]))
                except MdlError:
                    value = None
                finally:
                    self._frames = saved
                self._constant_values[key] = value if isinstance(value, (int, MString, Char)) else None
            if self._constant_values[key] is not None:
                return self._constant_values[key]
        ident = to_identifier(name)
        if ident in self.static_values:
            return self.static_values[ident]
        if key in PART_OF_SPEECH_VALUES:
            return PART_OF_SPEECH_VALUES[key]  # ,P1?VERB など (Bureaucracy の WT? の <G? .B1 4>)
        return None

    def number(self, value: object) -> int:
        """数を返す。値の分かる `,X` (MSETG の定数など) はその値にする。"""
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        if isinstance(value, GVal):
            known = self.known_global(value.name)
            if isinstance(known, int):
                return known
        raise MdlError(f"arithmetic on a non-number: {value!r}")

    # -------------------------------------------------- 評価

    def eval(self, value: object) -> object:
        self._steps += 1
        if self._steps > MAX_STEPS:
            raise MdlError("too many steps (infinite loop?)")
        if isinstance(value, (int, MString, Char, Atom, Function, Builtin, Opaque, CTable, MBuffer, Channel)) or value is FALSE:
            return value
        if isinstance(value, LVal):
            return self._lval(value.name)
        if isinstance(value, GVal):
            return self._gval(value.name)
        if isinstance(value, Quote):
            return value.value
        if isinstance(value, Segment):
            raise MdlError("segment (!) outside of a structure")
        if isinstance(value, MList):
            if value.kind == "LIST":
                return MList.of("LIST", self._eval_items(value.items()))
            return self._eval_form(value)
        raise MdlError(f"cannot evaluate {value!r}")

    def _eval_items(self, items: Iterable[object]) -> list[object]:
        """要素を評価する。`!X` は X の要素を展開する。"""
        out: list[object] = []
        for item in items:
            if isinstance(item, Segment):
                seg = self.eval(item.value)
                if isinstance(seg, MList):
                    out.extend(seg.items())
                elif seg is FALSE:
                    pass
                else:
                    raise MdlError(f"cannot splice {seg!r}")
            else:
                out.append(self.eval(item))
        return out

    def _eval_form(self, form: MList) -> object:
        items = list(form.items())
        if not items:
            return FALSE
        head, args = items[0], items[1:]
        if isinstance(head, int):
            # <1 .L> は <NTH .L 1>、<1 .L X> は <PUT .L 1 X>
            values = self._eval_items(args)
            if len(values) == 1:
                return _nth(values[0], head)
            raise MdlError("<N struct value> (PUT) is not supported")
        if isinstance(head, Atom):
            name = _base_name(head.name).upper()
            builtin = self._builtins.get(name)
            if builtin is not None:
                if builtin.special:
                    return builtin.fn(args)
                return builtin.fn(*self._eval_items(args))
            if name.startswith("MAKE-") and name[5:] in self.structs:
                return self._construct(name[5:], self._eval_items(args))
            fn = self.functions.get(name)
            if fn is not None:
                if any(isinstance(arg, Segment) for arg in args):
                    # <REALLY-BUILD-FORM !.FIELDS>: `!` の要素は評価済みの値として渡す
                    return self._apply(fn, self._eval_items(args), evaluated=True)
                return self._apply(fn, args, evaluated=False)
            raise MdlError(f"{head.name} is not supported at compile time")
        if isinstance(head, (Function, Builtin)):
            return self._call_value(head, self._eval_items(args))
        raise MdlError(f"cannot apply {head!r}")

    def _construct(self, struct: str, values: list[object]) -> object:
        """DEFSTRUCT のコンストラクタ `<MAKE-名前 '名前 表 'フィールド 値 ...>`。

        既にある表 (2 番目の引数) のフィールドに値を書く。書かなかったフィールドに既定値
        ('NONE でないもの) があれば、それを書く。
        """
        if len(values) < 2 or not (isinstance(values[0], Atom) and values[0].name.upper() == struct):
            raise MdlError(f"MAKE-{struct} without an existing object is not supported")
        table = values[1]
        if not isinstance(table, CTable):
            raise MdlError(f"MAKE-{struct} of {table!r}")
        pairs = values[2:]
        if len(pairs) % 2:
            raise MdlError(f"MAKE-{struct}: odd number of field arguments")
        given: dict[str, object] = {}
        for key, value in zip(pairs[::2], pairs[1::2]):
            if not isinstance(key, Atom):
                raise MdlError(f"MAKE-{struct}: field name {key!r}")
            given[key.name.upper()] = value
        fields = self.structs[struct]
        unknown = set(given) - {name for name, *_ in fields}
        if unknown:
            raise MdlError(f"MAKE-{struct}: unknown fields {sorted(unknown)}")
        for name, putter, offset, default in fields:
            if name in given:
                value = given[name]
            elif default is not None:
                value = self.eval(from_ast(default))
            else:
                continue
            if putter.upper() == "PUT":
                table.write(offset * 2, value, word=True)
            elif putter.upper() == "PUTB":
                table.write(offset, self._byte(value), word=False)
            else:
                raise MdlError(f"MAKE-{struct}: field {name} is written with {putter}")
        return table

    def _byte(self, value: object) -> object:
        """表のバイトに書く値。値の分かる `,X` は数にする。"""
        if isinstance(value, GVal):
            known = self.known_global(value.name)
            if isinstance(known, int):
                return known
        if isinstance(value, Char):
            return ord(value.ch)
        return value

    def _call_value(self, fn: object, values: list[object]) -> object:
        if isinstance(fn, Builtin):
            return fn.fn(*values)
        if isinstance(fn, Function):
            return self._apply(fn, values, evaluated=True)
        raise MdlError(f"cannot apply {fn!r}")

    def _apply(self, fn: Function, args: list[object], evaluated: bool) -> object:
        """関数を呼ぶ。

        evaluated=False なら args は評価前の式で、クォートした引数と "ARGS" は評価せず、
        それ以外の引数は評価する (マクロでも同じ。MDL の DEFMAC は、引数の宣言どおりに
        束縛してから本体を実行する)。evaluated=True なら args は評価済みの値 (MAPF など)。
        """
        frame: dict[str, object] = {}
        pending = list(args)

        def take(param: Param) -> object:
            arg = pending.pop(0)
            return arg if param.quoted or evaluated else self.eval(arg)

        self._frames.append(frame)
        try:
            for param in fn.params:
                if param.section == "req":
                    if not pending:
                        raise MdlError(f"{fn.name}: too few arguments")
                    frame[param.name] = take(param)
                elif param.section == "opt":
                    if pending:
                        frame[param.name] = take(param)
                    elif param.default is not None:
                        frame[param.name] = self.eval(param.default)
                    else:
                        frame[param.name] = _UNASSIGNED
                elif param.section == "args":
                    frame[param.name] = MList.of("LIST", pending)
                    pending = []
                elif param.section == "tuple":
                    frame[param.name] = MList.of("LIST", pending if evaluated else [self.eval(a) for a in pending])
                    pending = []
                else:  # aux
                    frame[param.name] = _UNASSIGNED if param.default is None else self.eval(param.default)
            if pending:
                raise MdlError(f"{fn.name}: too many arguments")
            result: object = FALSE
            for expr in fn.body:
                result = self.eval(expr)
            return result
        except _Return as ret:
            # 関数の本体で直接 RETURN したとき (MDL では関数も活性化を持つ)
            return ret.value
        finally:
            self._frames.pop()

    # -------------------------------------------------- 変数

    def _lval(self, name: str) -> object:
        for frame in reversed(self._frames):
            if name in frame:
                value = frame[name]
                if value is _UNASSIGNED:
                    raise MdlError(f".{name} is unassigned")
                return value
        raise MdlError(f".{name} is unbound")

    def _set(self, name: str, value: object) -> object:
        for frame in reversed(self._frames):
            if name in frame:
                frame[name] = value
                return value
        if not self._frames:
            raise MdlError(f"SET {name} outside of a function")
        self._frames[0][name] = value  # 束縛のない変数は、いちばん外側に作る
        return value

    def _gval(self, name: str) -> object:
        if len(name) > 1 and name[0] == ".":
            # `,.BIT`: ローカル変数 BIT の値の名前のグローバル (Bureaucracy の DIR-ENTRY)
            target = self._lval(name[1:])
            if not isinstance(target, Atom):
                raise MdlError(f",{name}: .{name[1:]} is not an atom")
            known = self.known_global(target.name)
            return GVal(target.name) if known is None else known
        builtin = self._builtins.get(name.upper())
        if builtin is not None:
            return builtin
        if name.upper() in self.compile_globals:
            return self.compile_globals[name.upper()]
        if self._use_globals and name in self.globals:
            return self.globals[name]
        fn = self.functions.get(name.upper())
        if fn is not None and not fn.is_macro:
            return fn
        return GVal(name)  # 変換時に値の分からないグローバルは、そのまま残す

    # -------------------------------------------------- 組み込み

    def _install_builtins(self) -> None:
        b = self._builtins

        def sub(name: str, *aliases: str) -> Callable[[Callable[..., object]], Callable[..., object]]:
            def deco(fn: Callable[..., object]) -> Callable[..., object]:
                for n in (name, *aliases):
                    b[n] = Builtin(n, fn)
                return fn

            return deco

        def fsub(name: str, *aliases: str) -> Callable[[Callable[..., object]], Callable[..., object]]:
            def deco(fn: Callable[..., object]) -> Callable[..., object]:
                for n in (name, *aliases):
                    b[n] = Builtin(n, fn, special=True)
                return fn

            return deco

        @fsub("QUOTE")
        def _quote(args: list[object]) -> object:
            return args[0] if args else FALSE

        @fsub("COND")
        def _cond(clauses: list[object]) -> object:
            for clause in clauses:
                if not (isinstance(clause, MList) and clause.kind == "LIST"):
                    raise MdlError("COND clause is not a list")
                parts = list(clause.items())
                if not parts:
                    continue
                test = self.eval(parts[0])
                if truthy(test):
                    result = test
                    for expr in parts[1:]:
                        result = self.eval(expr)
                    return result
            return FALSE

        @fsub("AND")
        def _and(args: list[object]) -> object:
            result: object = Atom("T")
            for arg in args:
                result = self.eval(arg)
                if not truthy(result):
                    return result
            return result

        @fsub("OR")
        def _or(args: list[object]) -> object:
            result: object = FALSE
            for arg in args:
                result = self.eval(arg)
                if truthy(result):
                    return result
            return result

        def loop(args: list[object], repeat: bool) -> object:
            if args and isinstance(args[0], Atom):
                args = args[1:]  # 活性化名
            frame: dict[str, object] = {}
            if args and isinstance(args[0], MList) and args[0].kind == "LIST":
                for binding in args[0].items():
                    if isinstance(binding, Atom):
                        frame[_strip_decl(binding.name)] = _UNASSIGNED
                    elif isinstance(binding, MList) and binding.kind == "LIST":
                        parts = list(binding.items())
                        if not parts or not isinstance(parts[0], Atom):
                            raise MdlError("bad binding")
                        # 初期値は順に評価する (後の束縛は前の束縛を読める。BIND と同じ)
                        self._frames.append(frame)
                        try:
                            value = self.eval(parts[1]) if len(parts) > 1 else _UNASSIGNED
                        finally:
                            self._frames.pop()
                        frame[_strip_decl(parts[0].name)] = value
                    elif isinstance(binding, MString):
                        continue
                    else:
                        raise MdlError("bad binding")
                args = args[1:]
            self._frames.append(frame)
            try:
                while True:
                    result: object = FALSE
                    try:
                        for expr in args:
                            result = self.eval(expr)
                    except _Return as ret:
                        return ret.value
                    if not repeat:
                        return result
            finally:
                self._frames.pop()

        @fsub("PROG", "BIND")
        def _prog(args: list[object]) -> object:
            return loop(args, repeat=False)

        @fsub("REPEAT")
        def _repeat(args: list[object]) -> object:
            return loop(args, repeat=True)

        @sub("RETURN")
        def _return(*values: object) -> object:
            raise _Return(values[0] if values else Atom("T"))

        @fsub("FUNCTION")
        def _function(args: list[object]) -> object:
            if not args or not isinstance(args[0], MList):
                raise MdlError("bad FUNCTION")
            return Function("FUNCTION", _parse_params(args[0]), list(args[1:]))

        @sub("MAPF", "MAPR")
        def _mapf(final: object, fn: object, *structs: object) -> object:
            collected: list[object] = []
            seqs = [list(s.items()) if isinstance(s, MList) else _seq(s) for s in structs]
            index = 0
            while True:
                if seqs and any(index >= len(s) for s in seqs):
                    break
                call_args = [s[index] for s in seqs]
                index += 1
                try:
                    collected.append(self._call_value(fn, call_args))
                except _MapRet as e:
                    collected.extend(e.values)
                except _MapStop as e:
                    collected.extend(e.values)
                    break
            if final is FALSE:
                return collected[-1] if collected else FALSE
            return self._call_value(final, collected)

        @sub("MAPRET")
        def _mapret(*values: object) -> object:
            raise _MapRet(list(values))

        @sub("MAPSTOP")
        def _mapstop(*values: object) -> object:
            raise _MapStop(list(values))

        @sub("SET")
        def _set(atom: object, value: object) -> object:
            if not isinstance(atom, Atom):
                raise MdlError("SET of a non-atom")
            return self._set(atom.name, value)

        @sub("ASSIGNED?")
        def _assigned(atom: object) -> object:
            if not isinstance(atom, Atom):
                raise MdlError("ASSIGNED? of a non-atom")
            for frame in reversed(self._frames):
                if atom.name in frame:
                    return Atom("T") if frame[atom.name] is not _UNASSIGNED else FALSE
            return FALSE

        @sub("BOUND?")
        def _bound(atom: object) -> object:
            if not isinstance(atom, Atom):
                raise MdlError("BOUND? of a non-atom")
            return Atom("T") if any(atom.name in frame for frame in self._frames) else FALSE

        @sub("GASSIGNED?")
        def _gassigned(atom: object) -> object:
            if not isinstance(atom, Atom):
                raise MdlError("GASSIGNED? of a non-atom")
            if atom.name.upper() in self.compile_globals or atom.name.upper() in self.constant_forms:
                return Atom("T")
            # 例: Moonmist の <DEFMAC GET/B> の <AND <GASSIGNED? PLUS-MODE> ,PLUS-MODE> は、
            # V3 の作品では PLUS-MODE がどこにも定義されないので偽になり、GETB の側に展開される
            result = gassigned(atom.name, self.static_values, self.defined_names)
            if result is None:
                raise MdlError(f"GASSIGNED? {atom.name}: not known at compile time")
            return Atom("T") if result else FALSE

        @sub("FORM")
        def _form(*values: object) -> object:
            return MList.of("FORM", values)

        @sub("LIST")
        def _list(*values: object) -> object:
            return MList.of("LIST", values)

        @sub("PLTABLE")
        def _pltable(*values: object) -> object:
            # 評価した要素を並べた <PLTABLE ...> のフォームを返す。表そのものは生成コードが作る
            # (例: Seastalker の LT5 の <MAPF ,PLTABLE <FUNCTION ...> ...>)
            return MList.of("FORM", [Atom("PLTABLE"), *values])

        def table_form(name: str) -> Callable[..., object]:
            def make(*values: object) -> object:
                # PLTABLE と同じく、評価した要素を並べた <TABLE ...> のフォームを返す
                # (例: Bureaucracy の FINISH-FORM-BUILD の <TABLE (PURE LENGTH) !<REST ,FIELDS>>、
                # mumble.zil の TABLEIZE の <MAPF ,TABLE ...>)
                return MList.of("FORM", [Atom(name), *values])

            return make

        for table_name in ("TABLE", "PTABLE", "LTABLE"):
            b[table_name] = Builtin(table_name, table_form(table_name))

        @sub("ITABLE")
        def _itable(count: object, *rest: object) -> object:
            # <ITABLE n (BYTE)> / <ITABLE n (BYTE PURE)> [初期値]。コンパイル時に中身を書き込む表
            n = self.number(count)
            flags: set[str] = set()
            values = list(rest)
            if values and isinstance(values[0], MList) and values[0].kind == "LIST":
                flags = {item.name.upper() for item in values.pop(0).items() if isinstance(item, Atom)}
            if len(values) > 1 or flags - {"BYTE", "WORD", "PURE"}:
                raise MdlError(f"ITABLE {flags} {values!r} is not supported")
            init = values[0] if values else 0
            unit: list[object] = [init] if "BYTE" in flags else [init, WORD_TAIL]
            return CTable(unit * n, pure="PURE" in flags)

        def table_arg(value: object) -> CTable:
            if not isinstance(value, CTable):
                raise MdlError(f"{value!r} is not a compile-time table")
            return value

        @sub("GET")
        def _get(table: object, index: object) -> object:
            return table_arg(table).read(self.number(index) * 2)

        @sub("GETB")
        def _getb(table: object, index: object) -> object:
            return table_arg(table).read(self.number(index))

        @sub("PUT")
        def _put(table: object, index: object, value: object) -> object:
            table_arg(table).write(self.number(index) * 2, value, word=True)
            return value

        @sub("PUTB")
        def _putb(table: object, index: object, value: object) -> object:
            table_arg(table).write(self.number(index), self._byte(value), word=False)
            return value

        @sub("BYTE", "STACK")
        def _identity(value: object) -> object:
            # <BYTE x> (表に 1 バイトで書く値) と <STACK x> (スタックに置く) は値そのもの
            return value

        @sub("SETG")
        def _setg(atom: object, value: object) -> object:
            if not isinstance(atom, Atom):
                raise MdlError("SETG of a non-atom")
            self.compile_globals[atom.name.upper()] = value
            return value

        @sub("EVAL")
        def _eval_(value: object) -> object:
            if isinstance(value, MList) and value.kind == "FORM":
                items = list(value.items())
                if items and isinstance(items[0], Atom) and items[0].name.upper() in ("GLOBAL", "CONSTANT"):
                    # <EVAL <FORM GLOBAL 名前 値>>: 宣言を作る (Bureaucracy の BUILD-FORM)
                    if not self._collecting:
                        raise MdlError(f"EVAL of a {items[0].name} declaration outside of a top-level form")
                    if len(items) != 3 or not isinstance(items[1], Atom):
                        raise MdlError(f"bad {items[0].name} declaration")
                    node = to_ast(value, self._span)
                    self.declarations.append(node)
                    if items[0].name.upper() == "CONSTANT" and isinstance(node, ZList):
                        self.constant_forms[items[1].name.upper()] = node.items[2]
                        self._constant_values.pop(items[1].name.upper(), None)
                    return items[1]
            return self.eval(value)

        # -------- 書き換えられる文字列・ベクタと、ファイルの読み込み (mumble.zil の LD-FILE)

        @sub("ISTRING")
        def _istring(count: object, fill: object = None) -> object:
            ch = fill.ch if isinstance(fill, Char) else "\0"
            return MBuffer([ch] * self.number(count))

        @sub("IVECTOR")
        def _ivector(count: object, init: object = FALSE) -> object:
            # 初期値がフォームなら、要素ごとに評価する (<IVECTOR 38 '<ISTRING 16 <ASCII 32>>>)
            items = [
                self.eval(init) if isinstance(init, MList) and init.kind == "FORM" else init
                for _ in range(self.number(count))
            ]
            return MBuffer(items, is_string=False)

        @sub("SUBSTRUC")
        def _substruc(source: object, start: object = 0, count: object = None, dest: object = None) -> object:
            items = _seq(source)[self.number(start) :]
            if count is not None:
                items = items[: self.number(count)]
            if dest is None:
                if isinstance(source, (MString, MBuffer)) and (not isinstance(source, MBuffer) or source.is_string):
                    return MString("".join(item.ch for item in items))  # type: ignore[union-attr]
                return MList.of("LIST", items)
            if not isinstance(dest, MBuffer) or len(items) > len(dest.items) - dest.offset:
                raise MdlError(f"SUBSTRUC into {dest!r}")
            for index, item in enumerate(items):
                dest.items[dest.offset + index] = item.ch if dest.is_string and isinstance(item, Char) else item
            return dest

        @sub("OPEN")
        def _open(mode: object, name: object) -> object:
            if not (isinstance(mode, MString) and mode.text.upper() == "READ" and isinstance(name, MString)):
                raise MdlError(f"OPEN {mode!r} {name!r} is not supported")
            # "SS:<BUREAUCRACY>TEXT.FILE" は、作品のフォルダの text.file
            base = name.text.rsplit(">", 1)[-1].rsplit(":", 1)[-1].strip()
            if self.source_dir is None or not base:
                return FALSE
            for path in self.source_dir.iterdir():
                if path.is_file() and path.name.upper() == base.upper():
                    return Channel(path.read_text(encoding="latin-1"))
            return FALSE

        def channel_arg(value: object) -> Channel:
            if not isinstance(value, Channel):
                raise MdlError(f"{value!r} is not a channel")
            return value

        @sub("FILE-LENGTH")
        def _file_length(channel: object) -> object:
            return len(channel_arg(channel).text)

        @sub("CLOSE")
        def _close(channel: object) -> object:
            channel_arg(channel)
            return Atom("T")

        @sub("READSTRING")
        def _readstring(buffer: object, channel: object, stop: object = FALSE) -> object:
            # 区切りの文字 (stop の文字列のどれか) を読むまで、buffer に読み込む。区切りの文字も
            # 読み込み、数に入れる。返す値は読んだ文字の数 (ファイルの終わりなら 0)
            ch = channel_arg(channel)
            if not (isinstance(buffer, MBuffer) and buffer.is_string):
                raise MdlError("READSTRING into a non-string")
            count = 0
            limit = len(buffer.items) - buffer.offset
            while count < limit and ch.pos < len(ch.text):
                char = ch.text[ch.pos]
                ch.pos += 1
                buffer.items[buffer.offset + count] = char
                count += 1
                if isinstance(stop, MString) and char in stop.text:
                    break
                if isinstance(stop, int) and count >= stop:
                    break
            return count

        @sub("NTH")
        def _nth_(struct: object, n: object = 1) -> object:
            if not isinstance(n, int):
                raise MdlError("NTH index is not a number")
            return _nth(struct, n)

        @sub("REST")
        def _rest(struct: object, n: object = 1) -> object:
            if not isinstance(n, int):
                raise MdlError("REST count is not a number")
            if isinstance(struct, MList):
                cell = struct.head
                for _ in range(n):
                    if cell is None:
                        raise MdlError("REST past the end")
                    cell = cell.cdr
                return MList(struct.kind if struct.kind == "LIST" else "FORM", cell)
            if isinstance(struct, MString):
                return MString(struct.text[n:])
            if isinstance(struct, MBuffer):
                if struct.offset + n > len(struct.items):
                    raise MdlError("REST past the end")
                return MBuffer(struct.items, struct.offset + n, struct.is_string)
            raise MdlError(f"REST of {struct!r}")

        @sub("EMPTY?")
        def _empty(struct: object) -> object:
            return Atom("T") if len(_seq(struct)) == 0 else FALSE

        @sub("LENGTH")
        def _length(struct: object) -> object:
            return len(_seq(struct))

        @sub("LENGTH?")
        def _length_p(struct: object, n: object) -> object:
            length = len(_seq(struct))
            return length if isinstance(n, int) and length <= n else FALSE

        @sub("PUTREST")
        def _putrest(target: object, rest: object) -> object:
            if not (isinstance(target, MList) and target.head is not None):
                raise MdlError("PUTREST of an empty list")
            if not isinstance(rest, MList):
                raise MdlError("PUTREST with a non-list")
            target.head.cdr = rest.head
            return target

        @sub("CHTYPE")
        def _chtype(value: object, kind: object) -> object:
            if not isinstance(kind, Atom):
                raise MdlError("CHTYPE to a non-atom")
            t = kind.name.upper()
            if t in ("GVAL", "LVAL") and isinstance(value, Atom):
                return GVal(value.name) if t == "GVAL" else LVal(value.name)
            if t in ("FORM", "LIST") and isinstance(value, MList):
                return MList(t, value.head, value.span)
            if t == "FIX" and isinstance(value, int):
                # 整数はもともと FIX (例: Seastalker の LT5 の <CHTYPE .VAL FIX>)
                return value
            if t == "FIX" and isinstance(value, Char):
                return ord(value.ch)  # 文字の文字コード (mumble.zil の TRANS)
            if isinstance(value, CTable):
                # 表に DEFSTRUCT の型を付ける (<CHTYPE <ITABLE ...> FIELD>)。中身は同じ表
                value.type_name = t
                return value
            raise MdlError(f"CHTYPE {value!r} {t}")

        @sub("MAKE-GVAL")
        def _make_gval(value: object) -> object:
            if isinstance(value, Atom):
                return GVal(value.name)
            raise MdlError("MAKE-GVAL of a non-atom")

        @sub("SPNAME")
        def _spname(atom: object) -> object:
            if isinstance(atom, Atom):
                return MString(atom.name)
            raise MdlError(f"SPNAME of {atom!r}")

        @sub("PARSE")
        def _parse(text: object) -> object:
            if not isinstance(text, MString):
                raise MdlError("PARSE of a non-string")
            parsed = from_ast(ZSymbol(text.text, Span(0, 0, 0, 0)))
            return parsed

        @sub("ASCII")
        def _ascii(value: object) -> object:
            # 文字なら文字コード、数なら文字 (例: Moonmist の TELL の <PRINTC <ASCII .E>>)
            if isinstance(value, Char):
                return ord(value.ch)
            if isinstance(value, int) and 0 <= value < 0x110000:
                return Char(chr(value))
            raise MdlError(f"ASCII of {value!r}")

        @sub("STRING")
        def _string(*parts: object) -> object:
            out = []
            for part in parts:
                if isinstance(part, MString):
                    out.append(part.text)
                elif isinstance(part, Char):
                    out.append(part.ch)
                else:
                    raise MdlError(f"STRING of {part!r}")
            return MString("".join(out))

        def same(a: object, b: object) -> bool:
            if isinstance(a, MList) and isinstance(b, MList):
                return a.head is b.head and a.kind == b.kind
            return a == b and type(a) is type(b)

        def equal(a: object, b: object) -> bool:
            if isinstance(a, MList) and isinstance(b, MList):
                return a.kind == b.kind and len(a) == len(b) and all(
                    equal(x, y) for x, y in zip(a.items(), b.items())
                )
            return same(a, b)

        @sub("==?")
        def _eq(a: object, b: object) -> object:
            return Atom("T") if same(a, b) else FALSE

        @sub("N==?")
        def _neq(a: object, b: object) -> object:
            return FALSE if same(a, b) else Atom("T")

        @sub("=?", "EQUAL?")
        def _equal(a: object, *others: object) -> object:
            return Atom("T") if any(equal(a, b) for b in others) else FALSE

        @sub("N=?")
        def _nequal(a: object, b: object) -> object:
            return FALSE if equal(a, b) else Atom("T")

        @sub("NOT")
        def _not(value: object) -> object:
            return FALSE if truthy(value) else Atom("T")

        def numbers(*values: object) -> list[int]:
            # 値の分かる `,X` (MSETG の定数) は、その値にする (例: Bureaucracy の
            # <+ ,FIELD-DATA-OFFSET 3>)。分からなければ MdlError
            return [self.number(v) for v in values]

        @sub("L?")
        def _lt(a: object, b: object) -> object:
            x, y = numbers(a, b)
            return Atom("T") if x < y else FALSE

        @sub("G?")
        def _gt(a: object, b: object) -> object:
            x, y = numbers(a, b)
            return Atom("T") if x > y else FALSE

        @sub("L=?")
        def _le(a: object, b: object) -> object:
            x, y = numbers(a, b)
            return Atom("T") if x <= y else FALSE

        @sub("G=?")
        def _ge(a: object, b: object) -> object:
            x, y = numbers(a, b)
            return Atom("T") if x >= y else FALSE

        @sub("0?")
        def _zero(a: object) -> object:
            return Atom("T") if numbers(a)[0] == 0 else FALSE

        @sub("1?")
        def _one(a: object) -> object:
            return Atom("T") if numbers(a)[0] == 1 else FALSE

        @sub("+")
        def _add(*values: object) -> object:
            return sum(numbers(*values))

        @sub("-")
        def _sub(first: object, *rest: object) -> object:
            values = numbers(first, *rest)
            return -values[0] if not rest else values[0] - sum(values[1:])

        @sub("*")
        def _mul(*values: object) -> object:
            result = 1
            for x in numbers(*values):
                result *= x
            return result

        @sub("/")
        def _div(first: object, *rest: object) -> object:
            result, *divisors = numbers(first, *rest)
            for d in divisors:
                if d == 0:
                    raise MdlError("division by zero")
                quotient = abs(result) // abs(d)  # MDL の割り算は 0 の方へ切り捨てる
                result = quotient if (result < 0) == (d < 0) else -quotient
            return result

        @sub("MOD")
        def _mod(a: object, b: object) -> object:
            x, d = numbers(a, b)
            if d == 0:
                raise MdlError("division by zero")
            return x % d  # MDL の MOD は割る数と同じ符号 (Python の % と同じ)

        @sub("MIN")
        def _min(*values: object) -> object:
            return min(numbers(*values))

        @sub("MAX")
        def _max(*values: object) -> object:
            return max(numbers(*values))

        # MDL の語は 36 ビット (PDP-10)。LSH は論理シフトなので、語の幅で切り詰める
        word_mask = (1 << 36) - 1

        @sub("LSH")
        def _lsh(value: object, amount: object) -> object:
            # 正なら左へ、負なら右へずらす (例: Seastalker の LT5 の <LSH <1 .A> 12>)
            x, n = numbers(value, amount)
            x &= word_mask
            return (x << n) & word_mask if n >= 0 else x >> -n

        @sub("ORB")
        def _orb(*values: object) -> object:
            result = 0
            for x in numbers(*values):
                result |= x
            return result

        @sub("ANDB")
        def _andb(*values: object) -> object:
            result = -1
            for x in numbers(*values):
                result &= x
            return result

        @sub("XORB")
        def _xorb(*values: object) -> object:
            # Sherlock の SET-MYCROFT-STATE の <ANDB ,MYCROFT-STATE <XORB .BITS -1>>
            result = 0
            for x in numbers(*values):
                result ^= x
            return result

        type_names = {
            "ATOM": lambda v: isinstance(v, Atom),
            "FIX": lambda v: isinstance(v, int),
            "STRING": lambda v: isinstance(v, MString) or (isinstance(v, MBuffer) and v.is_string),
            "VECTOR": lambda v: isinstance(v, MBuffer) and not v.is_string,
            "TABLE": lambda v: isinstance(v, CTable) and v.type_name == "TABLE",
            "ZSTRING": lambda v: False,
            "CHARACTER": lambda v: isinstance(v, Char),
            "LIST": lambda v: isinstance(v, MList) and v.kind == "LIST",
            # MDL では ,X・.X・'X もフォーム (<GVAL X>・<LVAL X>・<QUOTE X>)
            "FORM": lambda v: (isinstance(v, MList) and v.kind == "FORM") or isinstance(v, (LVal, GVal, Quote)),
            "LVAL": lambda v: isinstance(v, LVal),
            "GVAL": lambda v: isinstance(v, GVal),
            "FALSE": lambda v: v is FALSE,
        }

        @sub("TYPE?")
        def _type_p(value: object, *kinds: object) -> object:
            if isinstance(value, Opaque):
                raise MdlError("TYPE? of a value the evaluator does not know")
            for kind in kinds:
                if not isinstance(kind, Atom):
                    raise MdlError("TYPE? with a non-atom")
                if isinstance(value, CTable) and kind.name.upper() == value.type_name:
                    return kind  # DEFSTRUCT の型 (<TYPE? .X FIELD>)
                test = type_names.get(kind.name.upper())
                if test is None and isinstance(value, CTable):
                    continue
                if test is None:
                    raise MdlError(f"TYPE? {kind.name} is not supported")
                if test(value):
                    return kind
            return FALSE

        @sub("ERROR")
        def _error(*values: object) -> object:
            raise MdlError("ERROR " + " ".join(repr(v) for v in values))


def _seq(struct: object) -> list[object]:
    if isinstance(struct, MList):
        return list(struct.items())
    if isinstance(struct, MString):
        return [Char(c) for c in struct.text]
    if isinstance(struct, MBuffer):
        return struct.values()
    if struct is FALSE:
        return []
    if isinstance(struct, (GVal, LVal)):
        # MDL では ,X は <GVAL X>、.X は <LVAL X> のフォーム (TYPE? の FORM も真になる)。
        # 例: Moonmist の TELL マクロは <NTH .E 1> で、引数が 'X (QUOTE) かを調べる
        return [Atom("GVAL" if isinstance(struct, GVal) else "LVAL"), Atom(struct.name)]
    if isinstance(struct, Quote):
        return [Atom("QUOTE"), struct.value]  # 'X は <QUOTE X>
    raise MdlError(f"{struct!r} is not a structure")


def _nth(struct: object, n: int) -> object:
    items = _seq(struct)
    if not 1 <= n <= len(items):
        raise MdlError(f"NTH {n} out of range")
    return items[n - 1]


def _parse_params(params: object) -> list[Param]:
    """関数の引数リスト (評価前の LIST) を解釈する。"""
    if not (isinstance(params, MList) and params.kind == "LIST"):
        raise MdlError("argument list is not a list")
    out: list[Param] = []
    section = "req"
    skip_next = False
    for item in params.items():
        if skip_next:
            skip_next = False
            continue
        if isinstance(item, MString):
            marker = item.text.upper()
            if marker in AUX_MARKERS:
                section = "aux"
            elif marker in OPTIONAL_MARKERS:
                section = "opt"
            elif marker == "ARGS":
                section = "args"
            elif marker == "TUPLE":
                section = "tuple"
            else:
                raise MdlError(f'"{item.text}" in an argument list is not supported')
            continue
        default: object | None = None
        target = item
        if isinstance(item, MList) and item.kind == "LIST":
            parts = list(item.items())
            if not parts:
                raise MdlError("empty argument")
            target = parts[0]
            if isinstance(target, Atom) and target.name.endswith(":") and len(parts) > 1:
                if len(parts) > 2:
                    default = parts[2]
            elif len(parts) > 1:
                default = parts[1]
        quoted = isinstance(target, Quote)
        if quoted:
            target = target.value  # type: ignore[union-attr]
        if not isinstance(target, Atom):
            raise MdlError(f"bad argument {target!r}")
        name = target.name
        if name.endswith(":"):
            name = name[:-1]
            if not isinstance(item, MList):
                skip_next = True
        elif ":" in name and "!-" not in name:
            name = name.split(":", 1)[0]
        out.append(Param(name, section, quoted, default))
    return out
