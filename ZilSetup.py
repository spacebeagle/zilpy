"""Infocom 作品を、メニューで選んで導入する。

historicalsource (GitHub) から ZIP をダウンロードして展開し、元のソースの不具合を
補正 (PATCHES) してから、ZilPy で変換して起動を確認する。外部パッケージと git は不要。
取得済みのソースや同梱の Zork III も、補正がまだなら適用して変換し直す。
ZilPy はどのソースにも同じ処理をするので、作品ごとの対応はすべてここに置く。
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
ZIP_URL = "https://github.com/historicalsource/{name}/archive/{commit}.zip"


class Game(NamedTuple):
    name: str    # リポジトリ名とフォルダー名
    title: str
    main: str    # メインの ZIL ファイル名 (拡張子なし)
    commit: str  # 動作確認した内容と同じコミット
    bundled: bool = False  # リポジトリに同梱 (MIT ライセンス)。ソースを消したときだけ取得する


GAMES = [
    Game("amfv", "A Mind Forever Voyaging", "s5", "f575c5777a089f3e3e002c722a1ed31fd48ef605"),
    Game("ballyhoo", "Ballyhoo", "m4", "9f779e8025e6fcc0b192d7d39dfc953d029d8744"),
    Game("bureaucracy", "Bureaucracy", "b", "8907a9fa3a95b009f4676c60b18daec47871d21c"),
    Game("cutthroats", "Cutthroats", "cutthroats", "2febadb9508b74d113e0bb3c1d7816063acf23bd"),
    Game("deadline", "Deadline", "deadline", "2602bd50e81e41f731de179f2615e62a3a0d774c"),
    Game("enchanter", "Enchanter", "enchanter", "472c3b938010e0beb54189284e35ab9ac1bba25e"),
    Game("hitchhikersguide", "The Hitchhiker's Guide to the Galaxy", "s4",
         "128885503222367dea5cfed81af3ffeeafd173e4"),
    Game("hollywoodhijinx", "Hollywood Hijinx", "hijinx", "e93d08596db4297d46f3ac0065a546d27f036e74"),
    Game("infidel", "Infidel", "infidel", "dca8235af85e3d69bd49119cade8fff5ac8eb271"),
    Game("lurkinghorror", "The Lurking Horror", "h1", "51d806017f4cc630ede28ca4d92b9c7e9b9f0361"),
    Game("moonmist", "Moonmist", "moonmist", "c85885ffa2a63a52ec6253cb3ecb07d1618dcaf9"),
    Game("nordandbert", "Nord and Bert Couldn't Make Head or Tail of It", "j3",
         "91bb67cfcd96b1bfab0fb3a2d0c5d43557ac350b"),
    Game("planetfall", "Planetfall", "planetfall", "7e7af123451789d7d1e59a057e299d6ceed43df8"),
    Game("plunderedhearts", "Plundered Hearts", "plundered", "f3db3722c68966ad5675406938776b8ab017a47b"),
    Game("seastalker", "Seastalker", "seastalker", "258f8255c61b929d03223a9a598831161463fb3d"),
    Game("sorcerer", "Sorcerer", "sorcerer", "6417e1efd7debc9c7ad188608ad01c1ff9d08302"),
    Game("spellbreaker", "Spellbreaker", "z6", "6f83ba4c285d665362bbcd254cc52852d848803a"),
    Game("starcross", "Starcross", "starcross", "3ceaa9f206b8bc6422e95b5ae7fe257fc123d38f"),
    Game("stationfall", "Stationfall", "s6", "5d05d5e269f22c73e20d098fb5fdbe68f5286616"),
    Game("suspect", "Suspect", "suspect", "a18e10097d098c0afc2daf55f8202c31702f4b63"),
    Game("suspended", "Suspended", "suspended", "ce4b8edf322227593bb8bb96b9f693ee7fb169ac"),
    Game("trinity", "Trinity", "trinity", "16a024ce6bc5b9da85f42e65d7f9fd93b32c808c"),
    Game("wishbringer", "Wishbringer", "wishbringer", "e46c2ed7467cb98c59e6738f7ef8b897bfcbf7fd"),
    Game("witness", "The Witness", "witness", "8fe092a4b12c91546e03a41f5bb61245d98a4077"),
    Game("zork1", "Zork I (bundled)", "zork1",
         "97b7b3d68c075dd9af7da499c3e9690ada3471fd", bundled=True),
    Game("zork2", "Zork II (bundled)", "zork2",
         "3da9661098809788a99cef00f00c865c6c204f96", bundled=True),
    Game("zork3", "Zork III (bundled)", "zork3",
         "3ec9ed412b5f3cafe65d83c727d07db1fe4a86a8", bundled=True),
]

class Patch(NamedTuple):
    """元のソースの補正。old がちょうど 1 か所にあるときだけ、new に置き換える。

    old が None のときは new をファイルの末尾に足す (marker があれば適用済み、
    header の文字列がすべてあれば対象のファイル)。改行は LF で書く。
    """

    file: str
    old: str | None
    new: str
    reason: str
    marker: str = ""
    header: tuple[str, ...] = ()


# Nord and Bert の tells.zil は、コンパイルされた版より古く、次の定義がない。ルーチンは
# COMPILED/j3.z4 の命令から復元した。TELL-TOKENS と PROB は、同じフォルダーの misc.zil のもの
NORDANDBERT_TELLS = r"""
;"ZilSetup: definitions missing from this TELLS.ZIL (routines restored from j3.z4)"

<TELL-TOKENS (CRLF CR)   <CRLF>
	     D *	 <DPRINT .X>
	     A *	 <APRINT .X>
	     T ,PRSO 	 <TPRINT-PRSO>
	     T ,PRSI	 <TPRINT-PRSI>
	     T *	 <TPRINT .X>
	     AR *	 <ARPRINT .X>
	     TR *	 <TRPRINT .X>
	     N *	 <PRINTN .X>
	     C *         <PRINTC .X>>

<DEFMAC PROB ('BASE?)
	<FORM NOT <FORM L? .BASE? '<RANDOM 100>>>>

<ROUTINE PICK-NEXT (TBL "AUX" CNT STR)
	 <SET CNT <GET .TBL 1>>
	 <SET STR <GET .TBL .CNT>>
	 <INC CNT>
	 <COND (<G? .CNT <GET .TBL 0>>
		<SET CNT 2>)>
	 <PUT .TBL 1 .CNT>
	 <RETURN .STR>>

<ROUTINE PICK-ONE (TBL "AUX" LENGTH CNT RND MSG RFROB)
	 <SET LENGTH <GET .TBL 0>>
	 <SET CNT <GET .TBL 1>>
	 <SET LENGTH <- .LENGTH 1>>
	 <SET TBL <REST .TBL 2>>
	 <SET RFROB <REST .TBL <* .CNT 2>>>
	 <SET RND <RANDOM <- .LENGTH .CNT>>>
	 <SET MSG <GET .RFROB .RND>>
	 <PUT .RFROB .RND <GET .RFROB 1>>
	 <PUT .RFROB 1 .MSG>
	 <SET CNT <+ .CNT 1>>
	 <COND (<==? .CNT .LENGTH>
		<SET CNT 0>)>
	 <PUT .TBL 0 .CNT>
	 .MSG>

<ROUTINE DPRINT (OBJ)
	 <COND (<GETP .OBJ ,P?OLDDESC>
		<COND (<FSET? .OBJ ,OLDBIT>
		       <TELL <GETP .OBJ ,P?OLDDESC>>)
		      (T
		       <TELL <GETP .OBJ ,P?NEWDESC>>)>)
	       (<AND <GETP .OBJ ,P?JACKDESC>
		     <EQUAL? .OBJ ,JACK-IS>>
		<TELL <GETP ,JACK-IS ,P?JACKDESC>>)
	       (<GETP .OBJ ,P?SDESC>
		<TELL <GETP .OBJ ,P?SDESC>>)
	       (T
		<PRINTD .OBJ>)>>
"""

_Z_ESCAPE_REMOVED = ';"ZilSetup: removed the MDL debugging SYNTAX Z = V-ESCAPE"'

PATCHES: dict[str, tuple[Patch, ...]] = {
    "bureaucracy": (
        # 「665-4436」のような電話番号を数として読めず、電話がどこにもつながらない
        Patch("parser.zil", "<COND (.MINUS?\n", "<COND (<AND .MINUS? <NOT .EXC>>\n",
              "accept phone numbers such as 665-4436"),
        # 移動のコマンドでは PRSO が方向 (ZilPy では物体でない) なので、住所を読まない
        Patch("places.zil", "<T? <SET Y <GETP ,PRSO ,P?STADDR>>>",
              "<AND <NOT <VERB? WALK>> <T? <SET Y <GETP ,PRSO ,P?STADDR>>>>",
              "do not read the address of a direction"),
    ),
    "infidel": (
        # ピラミッドを掘り出したあとも掘れて、5 要素の表の 6 番目以降を読む
        Patch("verbs.zil", "<GET ,DIGGER-LTBL .COUNTER>",
              "<GET ,DIGGER-LTBL <COND (<G? .COUNTER 5> 5) (T .COUNTER)>>",
              "do not read past the digging message table"),
    ),
    "lurkinghorror": (
        # ZilPy は効果音を出さない。最初の "[Use $SOUND ...]" の表示も要らない
        Patch("globals.zil", '<ROUTINE SOUNDS (N "OPT" (OP ,S-START) (VOL 8))\n',
              '<ROUTINE SOUNDS (N "OPT" (OP ,S-START) (VOL 8)) <RTRUE>\n',
              "disable the sound effect routine"),
    ),
    "nordandbert": (
        # コンパイルした版と同じく、どこにも置かれていない物も探す
        Patch("parser.zil", "%<COND (<GASSIGNED? PREDGEN>\t;<NOT", "%<COND (T\t;<NOT",
              "search objects like the compiled game"),
        Patch("tells.zil", None, NORDANDBERT_TELLS, "add missing routines",
              marker="<ROUTINE PICK-NEXT", header=("TELLS for", "NORD AND BERT")),
    ),
    "planetfall": (
        Patch("comptwo.zil", "(FLAGS ACTORBIL M", "(FLAGS ACTORBIT)>", "fix a corrupted line"),
        Patch("syntax.zil", "%<COND (<NOT <GASSIGNED? PREDGEN>>\n\t<SYNTAX Z = V-ESCAPE>)>",
              _Z_ESCAPE_REMOVED + "\n", "restore z as the abbreviation of wait"),
    ),
    "suspect": (
        # 廊下の番号 0 をエラーにして、最初の人物の移動で止まる
        Patch("goal.zil", "'<OR <GETP .H P?LINE> <ERROR .H LINE>>", "'<GETP .H ,P?LINE>",
              "do not stop when a character moves"),
        Patch("syntax.zil", "%<COND (<NOT <GASSIGNED? PREDGEN>> '<SYNTAX Z = V-ESCAPE>)>",
              _Z_ESCAPE_REMOVED, "restore z as the abbreviation of wait"),
    ),
    "zork3": (
        # 後に読まれる YUKS に、PICK-ONE が使う「使用済みの数」の 0 がない
        Patch("3actions.zil", "<GLOBAL YUKS\n\t<LTABLE\n", "<GLOBAL YUKS\n\t<LTABLE 0\n",
              "make the YUKS table fit PICK-ONE"),
    ),
}

TARGETS = {"1": ["python"], "2": ["lua"], "3": ["python", "lua"]}


def out_dir(game: Game, target: str) -> Path:
    return ROOT / ("out" if target == "python" else "lua") / game.name


def built_targets(game: Game) -> list[str]:
    return [target for target, ext in (("python", "py"), ("lua", "lua"))
            if (out_dir(game, target) / f"{game.main}.{ext}").is_file()]


def patch_state(text: str, patch: Patch) -> str:
    """"applied" (適用済み)、"pending" (未適用)、"unknown" (想定と違う内容) を返す。"""
    if patch.old is None:
        if patch.marker in text:
            return "applied"
        return "pending" if all(h in text for h in patch.header) else "unknown"
    # new が old を含む補正は、適用後も old が見つかる
    if patch.old in patch.new and patch.new in text:
        return "applied"
    if patch.old in text:
        return "pending" if text.count(patch.old) == 1 else "unknown"
    return "applied" if patch.new in text else "unknown"


def read_source(path: Path) -> tuple[str, bool]:
    """バイトを保って読み、改行を LF にそろえる。2 つ目は元が CRLF かどうか。"""
    text = path.read_bytes().decode("latin-1")
    return text.replace("\r\n", "\n"), "\r\n" in text


def has_pending_patch(game: Game) -> bool:
    for patch in PATCHES.get(game.name, ()):
        path = ROOT / game.name / patch.file
        if path.is_file() and patch_state(read_source(path)[0], patch) == "pending":
            return True
    return False


def apply_patches(game: Game) -> None:
    """未適用の補正をソースに適用する。何度呼んでも二重には適用しない。"""
    for patch in PATCHES.get(game.name, ()):
        path = ROOT / game.name / patch.file
        if not path.is_file():
            raise RuntimeError(f"{game.name}/{patch.file} is missing")
        text, crlf = read_source(path)
        state = patch_state(text, patch)
        if state == "unknown":
            print(f"  Warning: {patch.file} is not as expected; not patched ({patch.reason})")
        if state != "pending":
            continue
        if patch.old is None:
            text = text + patch.new
        else:
            text = text.replace(patch.old, patch.new)
        if crlf:
            text = text.replace("\n", "\r\n")
        path.write_bytes(text.encode("latin-1"))
        print(f"  Patched {patch.file}: {patch.reason}")


def status(game: Game) -> str:
    marks = []
    built = built_targets(game)
    if built:
        marks.append("built: " + "/".join({"python": "Python", "lua": "Lua"}[t] for t in built))
    elif game.bundled:
        marks.append("not built")
    elif (ROOT / game.name / f"{game.main}.zil").is_file():
        marks.append("source downloaded")
    if has_pending_patch(game):
        marks.append("needs patch")
    return ", ".join(marks)


def parse_selection(text: str, count: int) -> list[int]:
    """"1,3,5-8" や "all" を 0 始まりの番号の一覧にする。誤りは ValueError。"""
    text = text.strip().lower()
    if text == "all":
        return list(range(count))
    picked: list[int] = []
    for part in text.replace(",", " ").split():
        first, sep, last = part.partition("-")
        low = int(first)
        high = int(last) if sep else low
        if not 1 <= low <= high <= count:
            raise ValueError(part)
        picked.extend(i for i in range(low - 1, high) if i not in picked)
    if not picked:
        raise ValueError(text)
    return picked


def extract_zip(archive: Path, dest: Path) -> None:
    """GitHub の ZIP を、先頭のフォルダーを除いて dest へ展開する。"""
    base = dest.resolve()
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            parts = info.filename.split("/")[1:]
            if info.is_dir() or not parts:
                continue
            path = base.joinpath(*parts).resolve()
            if not path.is_relative_to(base):
                raise RuntimeError(f"Unsafe path in ZIP: {info.filename}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(zf.read(info))


def fetch_source(game: Game) -> None:
    dest = ROOT / game.name
    if (dest / f"{game.main}.zil").is_file():
        print("  Source found (not downloading)")
        return
    if dest.exists() and any(dest.iterdir()):
        raise RuntimeError(f"{dest} has other contents. Move it away and run again")

    url = ZIP_URL.format(name=game.name, commit=game.commit)
    print(f"  Downloading: {url}")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "source.zip"
        request = urllib.request.Request(url, headers={"User-Agent": "ZilSetup"})
        with urllib.request.urlopen(request, timeout=60) as response, archive.open("wb") as f:
            shutil.copyfileobj(response, f)
        unpacked = Path(tmp) / game.name
        extract_zip(archive, unpacked)
        if not (unpacked / f"{game.main}.zil").is_file():
            raise RuntimeError(f"{game.main}.zil is not in the ZIP")

        # 途中で失敗した内容を残さないよう、展開が終わってから置く
        if dest.exists():
            dest.rmdir()
        shutil.move(unpacked, dest)


def run(command: list[str], cwd: Path, stdin: str = "", timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=cwd, input=stdin, capture_output=True, timeout=timeout,
                          encoding="utf-8", errors="replace")


def tail(text: str, lines: int = 15) -> str:
    return "\n".join(text.rstrip().splitlines()[-lines:])


def convert(game: Game, target: str) -> None:
    out = out_dir(game, target)
    print(f"  Converting ({target}): {out.relative_to(ROOT)}")
    result = run([sys.executable, "ZilPy.py", "--target", target, "-d", str(out),
                  f"{game.name}/{game.main}.zil"], ROOT)
    if result.returncode != 0:
        raise RuntimeError("Conversion failed\n" + tail(result.stdout + result.stderr))
    copy_license(game, out)


def copy_license(game: Game, out: Path) -> None:
    """ソースにライセンスのファイルがあれば、変換結果にも置く。"""
    for pattern in ("LICENSE*", "COPYING*"):
        for path in sorted((ROOT / game.name).glob(pattern)):
            if path.is_file():
                shutil.copyfile(path, out / path.name)
                print(f"  Copied license: {path.name}")


def check_start(game: Game, target: str) -> None:
    """ゲームを起動して quit し、例外が出ないことを確かめる。"""
    if target == "python":
        command = [sys.executable, f"{game.main}.py"]
    else:
        lua = shutil.which("lua") or shutil.which("luajit")
        lupa_script = ROOT / "tools" / "lua_lupa.py"
        if lua:
            command = [lua, f"{game.main}.lua"]
        elif importlib.util.find_spec("lupa") and lupa_script.is_file():
            command = [sys.executable, str(lupa_script), f"{game.main}.lua"]
        else:
            print("  Startup check (lua): skipped, neither lua nor lupa was found")
            return
    try:
        result = run(command, out_dir(game, target), stdin="quit\ny\n", timeout=60)
    except subprocess.TimeoutExpired:
        raise RuntimeError(f"Startup check ({target}) did not finish in 60 seconds") from None
    if result.returncode != 0 or "Traceback" in result.stderr or not result.stdout.strip():
        raise RuntimeError(f"Startup check ({target}) failed\n" + tail(result.stdout + result.stderr))
    print(f"  Startup check ({target}): OK")


def update_gitignore(game: Game) -> None:
    """ライセンスのないソースと変換結果を、コミットの対象から外す。"""
    path = ROOT / ".gitignore"
    text = path.read_text(encoding="utf-8") if path.is_file() else ""
    existing = set(text.splitlines())
    missing = [line for line in (f"/{game.name}/", f"/out/{game.name}/", f"/lua/{game.name}/")
               if line not in existing]
    if missing:
        with path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(("" if not text or text.endswith("\n") else "\n") + "\n".join(missing) + "\n")


def format_mcp(config: dict) -> str:
    """.mcp.json の書き方 (args は 1 行) を保って文字列にする。"""
    def dump(value, indent: int) -> str:
        if not isinstance(value, dict) or not value:
            return json.dumps(value, ensure_ascii=False)
        pad = "  " * (indent + 1)
        body = ",\n".join(f"{pad}{json.dumps(k)}: {dump(v, indent + 1)}" for k, v in value.items())
        return "{\n" + body + "\n" + "  " * indent + "}"
    return dump(config, 0) + "\n"


def register_mcp(game: Game, targets: list[str]) -> None:
    """.mcp.json と、あれば .agents/mcp_config.json に、まだないサーバーを足す。"""
    register_mcp_file(ROOT / ".mcp.json", game, targets)
    agents = ROOT / ".agents" / "mcp_config.json"
    if agents.is_file():
        register_mcp_file(agents, game, targets)


def register_mcp_file(path: Path, game: Game, targets: list[str]) -> None:
    config = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    servers = config.setdefault("mcpServers", {})
    entry = [] if game.main == game.name else ["--entry", game.main]
    added = []
    for target in targets:
        key = game.name if target == "python" else f"{game.name}-lua"
        if key in servers:
            continue
        if target == "python":
            servers[key] = {"command": "python", "args": ["ZilMcp.py", f"out/{game.name}", *entry]}
        else:
            # Lua の起動方法は、登録済みの zork1-lua に合わせる
            base = servers.get("zork1-lua", {
                "command": "python",
                "args": ["tools/lua_lupa.py", "ZilMcp.lua", "lua/zork1"]})
            args = [f"lua/{game.name}" if a == "lua/zork1" else a for a in base["args"]]
            servers[key] = {"command": base["command"], "args": [*args, *entry]}
        added.append(key)
    if added:
        path.write_text(format_mcp(config), encoding="utf-8", newline="\n")
        print(f"  Added to {path.relative_to(ROOT).as_posix()}: {', '.join(added)}")


def install(game: Game, targets: list[str]) -> None:
    if not game.bundled:
        update_gitignore(game)
    fetch_source(game)
    apply_patches(game)
    # ソースを直したら、変換済みの言語もすべて作り直す
    for target in dict.fromkeys([*targets, *built_targets(game)]):
        convert(game, target)
        check_start(game, target)
    if not game.bundled:
        register_mcp(game, built_targets(game))


def choose() -> tuple[list[Game], list[str]] | None:
    """メニューを表示して、作品と出力言語を選ぶ。やめるときは None。"""
    print("Select games to install\n")
    for number, game in enumerate(GAMES, 1):
        mark = status(game)
        print(f"  {number:2}. {game.title}" + (f"  [{mark}]" if mark else ""))
    print("\nNumbers (e.g. 5 or 1,3,5-8), all, p (all that need a patch), q (quit)")
    print("z: rebuild Zork I, II and III now, for both Python and Lua")
    while True:
        text = input("> ")
        if text.strip().lower() == "q":
            return None
        if text.strip().lower() == "z":
            return [g for g in GAMES if g.bundled], TARGETS["3"]
        if text.strip().lower() == "p":
            games = [g for g in GAMES if has_pending_patch(g)]
            if games:
                break
            print("No game needs a patch")
            continue
        try:
            games = [GAMES[i] for i in parse_selection(text, len(GAMES))]
            break
        except ValueError:
            print("Invalid input")

    print("\nOutput language: 1. Python  2. Lua  3. Both  (Enter: 1, q: quit)")
    while True:
        text = input("> ").strip().lower() or "1"
        if text == "q":
            return None
        if text in TARGETS:
            break
        print("Enter 1, 2, 3 or q")

    print("\nGames to install: " + ", ".join(g.title for g in games))
    if any(not g.bundled for g in games):
        print("Sources other than Zork have no license. Use them only to play on your own machine,")
        print("and do not redistribute the sources or the converted files.")
    if input("Continue? [y/N] ").strip().lower() != "y":
        return None
    return games, TARGETS[text]


def main() -> int:
    try:
        choice = choose()
    except (EOFError, KeyboardInterrupt):
        print()
        return 1
    if choice is None:
        return 0
    games, targets = choice

    failed = []
    for index, game in enumerate(games, 1):
        print(f"\n[{index}/{len(games)}] {game.title}")
        try:
            install(game, targets)
        except (OSError, RuntimeError, zipfile.BadZipFile) as error:
            print(f"  Failed: {error}")
            failed.append(game)

    done = [g for g in games if g not in failed]
    print(f"\nDone: {len(done)} succeeded, {len(failed)} failed")
    for game in done:
        if "python" in targets:
            print(f"  python ZilMcp.py out/{game.name} --entry {game.main}  (MCP)")
            print(f"  cd out\\{game.name}; python {game.main}.py")
        if "lua" in targets:
            if shutil.which("lua"):
                print(f"  cd lua\\{game.name}; lua {game.main}.lua")
            else:
                print(f"  python tools/lua_lupa.py ZilMcp.lua lua/{game.name} --entry {game.main}  (MCP)")
    if failed:
        print("Failed games: " + ", ".join(g.name for g in failed))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
