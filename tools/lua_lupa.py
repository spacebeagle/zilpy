"""`lua <script> [args...]` の代わりに、lupa (Python に組み込んだ Lua) で Lua のスクリプトを実行する。

    python tools/lua_lupa.py <script.lua> [args...]

PATH に lua がない環境 (Windows など) で、Lua 版の変換結果を動かすのに使う
(tools/replay.py は lua がなければこれを使う)。`pip install lupa` が要る。

- `arg` は lua のコマンドと同じ (arg[0] がスクリプト、arg[1] 以降が引数)
- 標準入出力はこのプロセスのもの。Windows では標準入力がバイナリモードなので、行末に
  CR が残ることがある (ZilRuntime.lua の INPUT は取り除く)
- スクリプトのエラーは、lua と同じく標準エラーに書いて終了コード 1 で終わる
"""

from __future__ import annotations

import sys


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python tools/lua_lupa.py <script.lua> [args...]", file=sys.stderr)
        return 2
    import lupa

    runtime = lupa.LuaRuntime()
    lua_arg = runtime.table()
    for index, value in enumerate(argv):
        lua_arg[index] = value
    runtime.globals().arg = lua_arg
    try:
        runtime.globals().dofile(argv[0])
    except lupa.LuaError as error:
        sys.stdout.flush()
        print(f"lua: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
