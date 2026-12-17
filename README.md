# ZilPy

**English** | [日本語](README_JP.md)

A transpiler that converts ZIL (Zork Implementation Language) source code into Python or Lua 5.1-compatible code.
It reads ZIL source files from Infocom text adventures (such as Zork I, II, and III) and generates runnable Python or Lua modules.

> **Documentation**: See [Learning ZilPy](Learning%20ZilPy.md) for a practical guide to writing interactive fiction with ZilPy.

## Features

- Lexes and parses ZIL source code into an AST, then transpiles it into Python or Lua 5.1-compatible source (`--target python` / `--target lua`).
- Recursively follows `<INSERT-FILE "...">` directives and converts referenced ZIL files into separate modules.
- Automatically copies the runtime used by generated code (`ZilRuntime.py` entry point and `zilrt/` directory; for Lua, `ZilRuntime.lua` and `zilrt/`) into the output directory. Copying the entire output directory lets you run it anywhere.
- You can run and play the generated `.py` / `.lua` files directly (verified to convert and play through to completion on both Python and Lua targets for 27 Infocom titles including Zork I, II, and III; this repository includes only the MIT-licensed Zork I, II, and III).
- In addition to Z-machine version 3 titles, version 4+ (EZIP) titles (Trinity, A Mind Forever Voyaging, Bureaucracy, Nord and Bert Couldn't Make Head or Tail of It) have also been verified to convert and play through to completion. However, some v4 features are simplified (see "Known Limitations").

This repository includes Zork I, II, and III. Other titles can be fetched and converted using `python ZilSetup.py` (see "Converting Other Infocom Titles").

## Requirements

- Python 3.10 or later (uses `X | Y` union type hints)
- No external libraries required.
- To run code generated with `--target lua`, a Lua 5.1-compatible `lua` runtime (Lua 5.1 / LuaJIT / Lua 5.4, etc.) is required.

## Usage

```powershell
python ZilPy.py [--target {python,lua}] [-d DIR] [--print-ast] [options] zilfile [zilfile ...]
```

| Argument | Description |
|---|---|
| `zilfile` | Main ZIL file(s) to convert (multiple allowed) |
| `--target {python,lua}` | Output language (default: `python`) |
| `-d`, `--outdir DIR` | Output directory (default: `out`) |
| `--print-ast` | Print the AST to stdout before conversion |
| `--zil-source` | Insert original ZIL source as comments before each routine (`# | <ROUTINE V-VERBOSE ()`; off by default) |
| `--annotate {normal,full}` | Amount of macro annotations. `full` also annotates macro functions and calls to built-in common macros (default: `normal`) |
| `--no-macro-comments` | Omit macro expansion site annotations and original `DEFMAC` comments |
| `--no-zil-locations` | Omit `# zil: file:line` comments before definitions |
| `--no-zil-comments` | Omit ZIL comments (`;"..."`) |
| `--no-macro-functions` | Inline all macro calls instead of turning macros into functions |
| `--macro-report FILE` | Write a report of macro handling and call counts for the title |
| `--name-report FILE` | Write a report of name collisions between the game and runtime and which is used at each call site |

### Examples

Convert Zork I to Python / Lua:

```powershell
python ZilPy.py -d out\zork1 zork1\zork1.zil
python ZilPy.py --target lua -d lua\zork1 zork1\zork1.zil
```

If no output directory is specified, files are written directly under `out` in the current directory.
To separate games, specify `-d out\<game_name>`.

### Exit Codes

| Code | Meaning |
|---|---|
| 0 | All succeeded |
| 1 | Read/parse failure, or an `INSERT-FILE` target could not be found |

## Running a Converted Game

Change into the output directory and run the main module.
The main module name is the lowercase name of the ZIL file passed to the transpiler.

```powershell
# Python version
python ZilPy.py -d out\zork1 zork1\zork1.zil     # Convert
cd out\zork1
python zork1.py                                   # Run

# Lua version
python ZilPy.py --target lua -d lua\zork1 zork1\zork1.zil
cd lua\zork1
lua zork1.lua
```

The steps are the same for Zork II and III (`zork2.py` in `out\zork2`, `zork3.py` in `out\zork3`).

- Commands are read one line at a time from stdin. To exit, enter `quit` and answer `y`.
- `ZilRuntime.py`, `zilrt/`, and `ZilGlobal.py` are placed in the output directory, so run the game from inside that directory. To run from another directory, add the output directory to `PYTHONPATH`.
- On startup, all global declarations across all files are evaluated before calling the game's entry routine (`GO`).

### Save and Restore

Entering `save` in-game saves the state to `<game_name>.sav` (e.g., `zork1.sav`) in the current directory; `restore` loads it.
By default this overwrites a single file, while the runtime Python API (`SAVE(slot=...)`, `RESTORE(slot=...)`, `LIST_SAVES()`) also supports named multiple slots (`<game_name>.<slot>.sav`).

- Saved state includes global variables, all objects (properties, flags, parent-child relationships), and RNG state.
- If writing to the normal save path fails (e.g., due to permission errors), it automatically falls back to saving/restoring in a temporary directory (`<temp>/zilpy_saves/`) and logs the failure reason to stderr.
- Saving uses Python's `pickle`. Save files depend on the Python version and the generated code. Re-converted games may not be able to load older save files (in which case `Failed.` is displayed).
- Do not load untrusted save files (`pickle` can execute arbitrary code when loading).
- `restart` restarts the game process (for MCP server behavior, see below).

### Batching Commands

You can write commands to a file and pass them via redirection, which is convenient for testing.

```powershell
cmd /c "python zork1.py < commands.txt"
```

PowerShell pipes (`Get-Content ... | python zork1.py`) may prepend a BOM and cause the game to misread the first line, so use `cmd /c` redirection instead. Save the file as ASCII.

### Playing from an LLM as an MCP Server

`ZilMcp.py` (Python) and `ZilMcp.lua` (Lua) expose converted games as an MCP server (JSON-RPC 2.0 over stdio). No external packages are required.

```powershell
python ZilMcp.py out/zork1                 # Python: launches out/zork1/zork1.py
python ZilMcp.py out/zork2
lua ZilMcp.lua lua/zork1 --entry zork1     # Lua: launches lua/zork1/zork1.lua
```

In environments without `lua` (such as Windows), you can run the Lua version via `lupa` (`pip install lupa`): `python tools/lua_lupa.py ZilMcp.lua lua/zork1`.

The project's `.mcp.json` registers both Python and Lua versions for 27 titles (54 entries, e.g., `zork1` and `zork1-lua`). The Lua servers launch via `python tools/lua_lupa.py ZilMcp.lua lua/<title>`, so `lupa` is required in `python` (`pip install lupa`). If you have `lua` installed, you can also edit `.mcp.json` to use `lua ZilMcp.lua lua/<title>`.

`zork1`, `zork2`, and `zork3` (and their `-lua` counterparts) work out of the box (Claude Code will prompt for approval the first time you use an MCP server). Other titles' servers will fail to connect until you convert them into `out/<title>` (or `lua/<title>` for Lua). After converting, restart your tool.

| Tool | Description |
|---|---|
| `send_command` | Sends one English command and returns output up to the next prompt. Starts the game and returns the opening text on the first call |
| `look_state` | Returns what the player can currently perceive (location, lighting, inventory, visible objects) as JSON. Excludes hidden objects and other rooms |
| `restart_game` | Restarts from the beginning (also works after ending with `quit`) |
| `save_state` | Saves the current game state to a named in-memory slot (default: `default`) without advancing the turn or writing to disk |
| `restore_state` | Restores state from a named in-memory slot and returns the resulting perceptual state (`look_state`) |
| `undo` | Reverts to the state N turns ago (default: 1, max: 20) using snapshots automatically saved before each `send_command` |
| `list_states` | Returns a JSON list of saved in-memory slots and undo history |
| `list_games` | Lists available converted games (`out/` for Python, `lua/` for Lua), the currently active game, and cached sessions |
| `switch_game` | Switches the active game in-process/worker (`zork1`, `zork2`, `out/zork2`, etc.), caching the previous game's progress in memory and restoring it when switching back |

- In `ZilMcp.py`, the game runs in a child worker process (`--worker`) and automatically hot-restarts while preserving JSON state when `.py` files in the game directory are modified. Both `ZilMcp.py` and `ZilMcp.lua` support switching games with `switch_game` while keeping per-game progress in memory.

- The game runs normally in a separate thread with only I/O swapped via `ZilRuntime.set_io`. Generated code is not modified.
- In-game `save` / `restore` under the MCP server uses `<game_name>-mcp.sav` (e.g., `out/zork1/zork1-mcp.sav`), separate from CLI play saves. Combined with `save_state` / `restore_state` / `undo`, you can retry quickly in memory without worrying about disk permissions or overwriting files.
- `restart` restores the snapshot saved at startup without restarting the process (`undo` history is cleared, while named memory slots are preserved).

## Generated Files

One Python module is generated per ZIL file.
The module name is the lowercase filename converted into a valid Python identifier
(e.g., `1dungeon.zil` → `_1dungeon.py`).

Startup code is appended to the end of the file specified as the main file:

```python
if __name__ == "__main__":
    ZG._link()
    ZG.GO()
```

Each module imports the runtime at the top with `from ZilRuntime import *` and registers global declarations via `import ZilGlobal`.
`INSERT-FILE` directives are replaced with `from <module> import *` for the corresponding module.

In addition to one module per ZIL file, the following files are created in the output directory:

| File | Description |
|---|---|
| `ZilRuntime.py` | Runtime entry point (copied from `runtime/python/` in the repo). Generated code loads it via `from ZilRuntime import *` |
| `zilrt/` | Runtime internals (`context`, `objects`, `tables`, `vocab`, `saves`, etc.), loaded by `ZilRuntime.py` |
| `ZilGlobal.py` | `GLOBAL`, `CONSTANT`, and top-level `SETG` declarations from all ZIL files |
| `zildict.json` | Game vocabulary list (words and their origins such as verb/noun). Read by the Python runtime to supplement dictionary words |
| `zilmap.json` | Mapping between generated identifiers and original ZIL names, kinds, files, and lines, including per-routine renamed local variables (e.g., `OBJ` → `OBJ_l`) |

### Tracing Back to the Original ZIL

Generated code retains metadata to trace back to the original ZIL source:

- Original file and line are written before definitions (`# zil: gverbs.zil:13  <ROUTINE V-VERBOSE ()>`; `--` in Lua).
- ZIL comments (at top level and between statements in routine bodies) are preserved verbatim (`# ;"V-DIAGNOSE is in ACTIONS.ZIL"`).
- Immediately before expanded macro statements, the original call and definition location are recorded (`# macro: <PROB 30> (macros.zil:66) -> expanded`).
- Routines are also registered under their ZIL names (`@ZG.routine("V-VERBOSE")`).
- Passing `--zil-source` inserts the original ZIL lines as comments before each routine. Since this embeds the original source, only use it for unlicensed titles if you do not distribute the generated output.
- Runtime errors in the MCP server print the ZIL call stack after the traceback (`ZIL call stack: ROUTINE V-TAKE (gverbs.zil:120)`). Python uses `zilmap.json`; Lua uses `-- zil:` annotations.

### Global Namespace (ZG)

In ZIL, `GLOBAL`, `CONSTANT`, `ROUTINE`, and `OBJECT` across all files included via `INSERT-FILE` share a single namespace.
Because Python modules have separate namespaces, shared names are accessed as attributes on the runtime's `ZG` object.

```python
ZG.SCORE = ZG.SCORE + 5       # <SETG SCORE <+ ,SCORE 5>>
ZG.PERFORM(ZG.V_TAKE, obj)    # <PERFORM ,V?TAKE .OBJ>
```

- `GLOBAL`, `CONSTANT`, and top-level `SETG` are collected into `ZilGlobal.py`. In the original module, the declaration is left as a comment:

  ```python
  # GLOBAL LOAD_MAX = 100  ->  ZilGlobal.py
  ```

- `ROUTINE` is registered with `@ZG.routine("ZIL name")` (accessible by both Python function name and ZIL name).
- `OBJECT` and `ROOM` are declared in their original module with `ZG._declare_object(...)`.
- Values are evaluated on first reference, allowing forward references to objects or routines defined later, as well as circular references between objects (such as room exits).
- `ZG._link()` evaluates all remaining unevaluated declarations before the game starts.
- `.X` (local variables) bypass `ZG` and become Python local variables.
- `GLOBAL` and `CONSTANT` inside conditionals (`%<COND ...>`) are declared in place rather than moved to `ZilGlobal.py` to preserve the condition.

## Conversion Rules

- ZIL symbol names are converted to Python identifiers:
  - Leading `.` and `,` (variable references) are stripped.
  - Trailing `?` becomes `_p` (e.g., `FSET?` → `FSET_p`).
  - Characters invalid in identifiers become `_`.
  - Collisions with reserved keywords get a trailing `_`.
- In ZIL everything is an expression, whereas Python distinguishes statements and expressions.
  Forms requiring statements, such as `COND` or `REPEAT`, are hoisted into preceding statements using temporary variables (`_tmp...`).
  In Lua, because functions are limited to 200 local variables, only temporary variables that fit within 150 locals (combined with parameters and local variables) become named variables (`_tmp1`, etc.), and the rest become array elements (`_L[31]`, etc.; top-level statement temporaries are always array elements).
- `ROUTINE` converts to a Python function, `GLOBAL` and `CONSTANT` to `ZilGlobal.py` declarations, and `OBJECT` and `ROOM` to `ZG._declare_object` declarations (see previous section).

## Source Code Structure

Only directly invoked scripts (`ZilPy.py`, `ZilSetup.py`, `ZilMcp.py`, `ZilMcp.lua`) sit at the repository root. The transpiler core lives in the `zilpy/` package, split into frontend (`zilpy/front/`), compile-time processing (`zilpy/compiletime/`), and code generation (`zilpy/backend/`). The runtime lives in `runtime/`.

| File | Description |
|---|---|
| `ZilPy.py` | CLI tool. Follows `INSERT-FILE`, transpiles, and writes output |
| `ZilSetup.py` | Interactive menu for fetching titles, patching sources, converting, and registering MCP servers |
| `zilpy/constants.py` | Constants (form classifications, operator mappings, etc.) |
| `zilpy/front/char_reader.py` | `CharReader`: reads characters while tracking line and column |
| `zilpy/front/lexer.py` | `Lexer`: splits source into a token stream |
| `zilpy/front/parser.py` | `Parser`: builds an AST from tokens |
| `zilpy/front/compiler.py` | `ZilCompiler`: loads ZIL files and builds/prints the AST |
| `zilpy/front/nodes.py` | AST nodes (`Span`, `Token`, `ZSymbol`, `ZString`, `ZList`, `ZExp`) and helpers |
| `zilpy/compiletime/project.py` | Pre-conversion scan across all files to collect shared names, object names, flag names, etc. |
| `zilpy/compiletime/static_eval.py` | Compile-time conditional evaluation (`%<COND ...>`, `<GASSIGNED? ZILCH>` branch selection; `StaticEvaluator`) |
| `zilpy/compiletime/lowering.py` | AST-to-AST lowering (`INC`/`DEC`, `DO`/`MAP-CONTENTS` → `REPEAT`) and routine parameter list parsing |
| `zilpy/compiletime/mdl.py` | Compile-time MDL evaluator; executes `DEFMAC` and helper `DEFINE`s during transpilation |
| `zilpy/compiletime/macro_registry.py` | Per-title macro registration and strategy selection (inline expand, built-in, or function) |
| `zilpy/compiletime/builtin_macros.py` | Canonical expansions of the 12 common macros and comparison against title definitions |
| `zilpy/compiletime/macro_functions.py`, `purity.py` | Decides which macros can be functions and checks expression purity |
| `zilpy/compiletime/tell.py` | Builds the format specifier-to-routine mapping from `DEFMAC TELL` |
| `zilpy/compiletime/names.py` | Resolves call target names (game definitions vs. runtime instructions) |
| `zilpy/compiletime/loader.py` | Macros expanded at load time |
| `zilpy/compiletime/lowcore.py` | Rewrites `LOWCORE` (Z-machine header access) to `GET`, `PUT`, etc. |
| `zilpy/compiletime/zildict.py` | `ZilDict`: game vocabulary list (`zildict.json`) |
| `zilpy/compiletime/errors.py` | `ConversionError`: errors for unsupported constructs |
| `zilpy/compiletime/sourcemap.py` | `ZilMap`: mapping between generated names and original ZIL locations (`zilmap.json`) |
| `zilpy/backend/base.py` | `TranscoderBase`: shared framework for both backends (`Mode` dispatch, temp hoisting, loop management) |
| `zilpy/backend/python.py` | `ZilToPythonTranscoder`: transpiles AST to Python source |
| `zilpy/backend/lua.py` | `ZilToLuaTranscoder`: transpiles AST to Lua 5.1-compatible source |
| `zilpy/backend/runtime_names_*.py` | Public runtime name lists (auto-generated from the runtime, used for local variable renaming) |
| `zilpy/backend/mode.py` | `Mode`: how an expression's value is used in generated code (discard, return, assign) |
| `zilpy/backend/global_file.py` | `ZilGlobalFile`: collects global declarations from each file into `ZilGlobal.py` |
| `zilpy/backend/lua_global_file.py` | `ZilLuaGlobalFile`: collects global declarations from each file into `ZilGlobal.lua` |
| `runtime/python/ZilRuntime.py` | Python runtime entry point (`from zilrt import *`), copied to output on each conversion |
| `runtime/python/zilrt/` | Python runtime internals: `context` (GameContext, ZG, I/O hooks), `io` (output, TELL), `objects`, `tables`, `vocab` (dictionary, syntax tables, READ), `instructions`, `builtin_macros` (common macros), `exits`, `mdl_compat`, `saves` (save/snapshot), `screen`. `PUBLIC_NAMES` is in `__init__.py` |
| `runtime/lua/ZilRuntime.lua`, `runtime/lua/zilrt/` | Lua runtime entry point and internals (same structure as Python). Entry point loads each module sequentially into a shared environment table |
| `ZilMcp.py` | Exposes a converted Python game as an MCP server |
| `ZilMcp.lua` | Exposes a converted Lua game as an MCP server (coroutine-driven) |

### Processing Pipeline

```
ZIL source
  → CharReader → Lexer → Parser              (ZilCompiler.read_zil_file in front/compiler.py; load-time macros in compiletime/loader.py)
  → AST (list of ZNode)
  → Scan all files to collect names & macros (ZilPy.ProjectBuilder.scan: compiletime/project.py, macro_registry.py)
  → Decide handling per macro                (MacroRegistry.finalize: mdl.py expansion, common macro comparison, function eligibility)
  → ZilToPythonTranscoder / ZilToLuaTranscoder (static_eval.py picks %<COND> branches, lowering.py transforms AST, Mode emits statements)
  → Output: modules + ZilGlobal + zilmap.json + zildict.json + runtime (copies ZilRuntime and zilrt/)
```

Before conversion, ZilPy scans all files via `INSERT-FILE` to collect names (`ROUTINE`, `GLOBAL`, `OBJECT`, etc.) and `DEFMAC` definitions.
This allows cross-file names to be referenced as `ZG.NAME` and macro strategies to be decided after seeing the whole project.

Dependencies flow strictly in one direction with no circular imports:

```
zilpy.constants → zilpy.front.nodes → zilpy.compiletime core (static_eval, loader, project, lowering, mdl, names, purity)
                                    → zilpy.compiletime macros (builtin_macros, macro_functions, tell) → macro_registry
zilpy.front.char_reader → lexer → parser → compiler (also uses compiletime.loader)
                                    (builtin_macros reads canonical common macro definitions via front.compiler)
backend.mode, global_file, lua_global_file, zilpy.compiletime → zilpy.backend.base → zilpy.backend.python / lua
                                    zilpy.backend.runtime_names_* ↗
ZilPy.py (CLI) → all of the above
```

The transpiler never imports the runtime (`runtime/`).

## Repository Contents

| Path | Description |
|---|---|
| `ZilSetup.py` | Interactive menu for fetching, patching, and converting titles ("Converting Other Infocom Titles") |
| `ZilPy.py`, `ZilMcp.py`, `ZilMcp.lua`, `zilpy/`, `runtime/` | Transpiler, MCP servers, and runtime (previous section) |
| `zork1/`, `zork2/`, `zork3/` | ZIL sources for Zork I, II, and III (from historicalsource, MIT License) |
| `out/zork1/`, `out/zork2/`, `out/zork3/` | Python conversion outputs for Zork I, II, and III (with original `LICENSE`) |
| `lua/zork1/`, `lua/zork2/`, `lua/zork3/` | Lua conversion outputs for Zork I, II, and III (with original `LICENSE`) |
| `docs/playthroughs/` | Walkthrough notes and architecture docs for Zork I, II, III and other Infocom titles (see below) |
| `docs/refactoring-decisions.md` | Design decisions and rationale from the November 2026 transpiler & runtime rewrite |
| `.mcp.json` | MCP server registrations for Claude Code (27 titles × Python & Lua) |
| `tools/lua_lupa.py` | Script to run Lua versions using `lupa` on systems without `lua` |

The Zork I, II, and III sources were released under the MIT License in November 2025 (`LICENSE` in each folder).

```powershell
python ZilPy.py -d out\zork1 zork1\zork1.zil
python ZilPy.py -d out\zork2 zork2\zork2.zil
python ZilPy.py -d out\zork3 zork3\zork3.zil
```

### Converting Other Infocom Titles

ZIL sources for other Infocom titles are also available on GitHub at [historicalsource](https://github.com/historicalsource). However, only Zork I, II, and III carry the MIT License; the other titles have no license. You can convert and play them locally, but do not redistribute the sources or converted outputs.

#### Installing with ZilSetup.py

```powershell
python ZilSetup.py
```

Select titles and output language (Python, Lua, or Both) from the menu. `git` is not required; network access is needed for downloading.

| Input | Selection |
|---|---|
| `5`, `1,3,5-8` | Titles by number |
| `all` | All titles |
| `p` | All titles marked `needs patch` |
| `z` | Zork I, II, and III (rebuilds both languages without confirmation) |
| `q` | Quit without doing anything |

For each selected title, `ZilSetup.py` performs:

1. Downloads and extracts the ZIP if the source is missing (pinned to a verified commit)
2. Applies source patches (see "Original Source Patches")
3. Converts the title and runs a startup check; if another target language is already built, rebuilds it as well
4. Copies `LICENSE` to the output folder if present in the source folder
5. Registers non-Zork titles in `.gitignore` and `.mcp.json`

Existing sources are not overwritten; only unpatched sections are updated. If you delete the Zork I, II, or III outputs or source folders, `z` restores them.

#### Console Messages

`ZilSetup.py` displays messages in English. Main statuses:

| Message | Meaning |
|---|---|
| `Select games to install` | Choose titles to install |
| `[built: python/lua]` | Already converted to that language |
| `[not built]` | Bundled title has no converted output |
| `[source downloaded]` | Source downloaded, not yet converted |
| `[needs patch]` | Source patches not yet applied |
| `Output language: 1. Python  2. Lua  3. Both` | Select output language by number (Enter defaults to Python) |
| `Continue? [y/N]` | Enter `y` to proceed |
| `Source found (not downloading)` | Using existing source |
| `Downloading:` | Downloading source |
| `Patched <file>:` | Applied patch to source |
| `Warning: ... is not as expected; not patched` | File contents differed from expected; skipped patching. Check for manual edits |
| `Converting` | Transpiling |
| `Copied license:` | Copied license file to output |
| `Startup check ...: OK` / `skipped` | Startup check passed / skipped because Lua runtime is unavailable |
| `Added to <file>:` | Registered MCP server |
| `Done: N succeeded, M failed` | Number of succeeded and failed titles |
| `Failed:` | That title failed; check the details printed below |
| `... has other contents. Move it away and run again` | The title folder contains unexpected files; move them aside and re-run |

#### Manual Conversion

Example with Deadline:

```powershell
git clone https://github.com/historicalsource/deadline.git deadline
python ZilPy.py -d out\deadline deadline\deadline.zil
cd out\deadline
python deadline.py
```

- Manual conversion does not apply "Original Source Patches".
- The main ZIL file usually matches the title name (e.g., `deadline.zil`). Exceptions:

  | Title | File | Title | File |
  |---|---|---|---|
  | A Mind Forever Voyaging | `s5.zil` | Lurking Horror | `h1.zil` |
  | Ballyhoo | `m4.zil` | Nord and Bert | `j3.zil` |
  | Bureaucracy | `b.zil` | Plundered Hearts | `plundered.zil` |
  | Hitchhiker's Guide | `s4.zil` | Spellbreaker | `z6.zil` |
  | Hollywood Hijinx | `hijinx.zil` | Stationfall | `s6.zil` |

- Add downloaded sources (`deadline/`) and converted outputs (`out/deadline/`, `lua/deadline/`) to `.gitignore` so you don't commit them accidentally.
- Launch the MCP server with `python ZilMcp.py out/deadline`. For titles whose main ZIL file differs from the title name, pass `--entry <module_name>` (already configured in `.mcp.json`).

All 24 titles besides Zork I, II, and III have also been verified locally to play through to completion on both Python and Lua targets (see "Known Limitations").

### Walkthroughs and Architecture Docs

`docs/playthroughs/` contains walkthrough notes for the 27 verified titles (listed under "Known Limitations") as well as Sherlock: The Riddle of the Crown Jewels (not yet supported for conversion). **Because these contain full solutions, do not read them if you want to solve the games yourself.**

| File | Description |
|---|---|
| `*-guide.md` (e.g., `zork1-guide.md`) | Walkthrough notes compiled as reference material for LLMs and players |
| `*-architecture.md` (e.g., `zork1-architecture.md`) | Internal structure docs (parser, clock, scoring, softlocks, etc.) referencing `file:line` in the original ZIL source |

For titles other than Zork I, II, and III, only walkthrough notes and architecture docs are included; their sources and converted outputs are not in this repository. The `file:line` references in architecture docs point to the original ZIL sources published on historicalsource so you can read them side by side.

## Compile-Time Processing

In ZIL, the compiler executes MDL code at compile time to expand code. ZilPy handles a subset of this during transpilation.

- `%<COND ...>` blocks written purely with compile-time value comparisons (e.g., `<==? ,ZORK-NUMBER 1>`) are evaluated at transpilation time, emitting only the selected branch. Selecting `COND` clauses at compile time (`<COND %<COND ...> ...>`) is also supported.
- Top-level `<SETG NAME integer>` becomes a compile-time constant value.
- Game `DEFMAC`s and helper `DEFINE`s they call (such as `MULTIFROB`) are executed at transpilation time by the MDL evaluator (`zilpy/compiletime/mdl.py`) according to the game's definitions. Expanded statements are preceded by `# macro: <call> (def_location) -> expanded`, and `DEFMAC` sites retain the original definition as a comment (suppressible with `--no-macro-comments`).
- Macros whose behavior is identical when turned into functions (such as `PROB` and `DISABLE`) are emitted as functions at the `DEFMAC` site, and call sites become function calls (`--no-macro-functions` inlines all of them instead).
- 12 common macros that share the same meaning across most titles use runtime built-ins (next section).
- `TELL` is not expanded; it is emitted in `TELL(...)` form. The mapping from format specifiers to routines is built by expanding the game's `DEFMAC TELL` in the evaluator.
- Macro handling per title can be listed with `ZilPy.py --macro-report FILE`.
- When a macro shares its name with a `ROUTINE`, the `ROUTINE` is called (e.g., `ROOM?` in Zork II).
- `ASSIGNED?` is converted to checking whether an optional parameter is not `None`.
- File-inclusion macros (`<DEFINE IFILE (STR) <INSERT-FILE .STR T>>` and `<IFILE "PARSER" T>` used in some titles) are replaced with `INSERT-FILE`. The macro definition, `<OR <GASSIGNED? X> ...>` compile-time guards, and build directives (`ENDLOAD`, `GC`, `GC-MON`) are stripped.
- When a ZIL local variable shares a name with a runtime function or constant (e.g., `LOC`, `C`), `_l` is appended to the variable name, because `.LOC` and `<LOC>` live in separate namespaces in ZIL.
- Local variables referenced without declaration (typos in original sources) are initialized to `0` at the top of the routine, matching the original compiler's behavior.
- Undefined atoms inside tables become `0`.
- Helper functions defined with `DEFINE` for macros (such as `MULTIFROB`, which only run in MDL) are not transpiled into generated code (the evaluator runs them at transpilation time and preserves the original source as comments).
- Compiler-defined symbolic constants are handled by kind:
  - Property names (`P?ACTION` → `'ACTION'`), words (`W?NORTH` → `'north'`), and flags (`OPENBIT` → `'OPENBIT'`) become strings representing their names.
  - Parts of speech (`PS?VERB`, `P1?VERB`, etc.) become runtime constants (`PS_VERB`, `P1_VERB`).
  - Values numbered by syntax declarations (`V?TAKE`, `ACT?WALK`, `PR?THROUGH`, `A?RED`) become runtime calls to `SYMBOL('V?TAKE')`.

### Common Macros

The following 12 macros share the same meaning in almost every title that defines them, so they are provided as runtime built-in functions. During transpilation, ZilPy expands each title's definition against test arguments in the evaluator to verify it matches the built-in. If it matches, the built-in is called; if it differs, a function with the same name is generated from the title's definition to shadow the built-in (variadic macros generate one function per arity; `RFATAL` is expanded inline).

| Macro | Built-in | Meaning (expanded from original definition) | Titles defining it (out of 27) |
|---|---|---|---|
| `VERB?` | `VERB_p` | `PRSA` equals any of `V?name` | 26 |
| `PRSO?` / `PRSI?` | `PRSO_p` / `PRSI_p` | `PRSO` (`PRSI`) equals any of the arguments | 19 |
| `ROOM?` | `ROOM_p` | `HERE` equals any of the arguments | 17. Zork II and Starcross call a `ROUTINE` of the same name |
| `BSET` / `BCLEAR` / `BSET?` | `BSET` / `BCLEAR` / `BSET_p` | Chains `FSET` / `FCLEAR` on flags, or `OR`s `FSET?` | 14. Not called by any title |
| `OPENABLE?` | `OPENABLE_p` | `<OR <FSET? .OBJ ,DOORBIT> <FSET? .OBJ ,CONTBIT>>` | 17 |
| `FLAMING?` | `FLAMING_p` | `<AND <FSET? .OBJ ,FLAMEBIT> <FSET? .OBJ ,ONBIT>>` | 8 |
| `ABS` | `ABS` | `<COND (<L? .NUM 0> <- 0 .NUM>) (T .NUM)>` | 16 |
| `ENABLE` | `ENABLE` | `<PUT .INT ,C-ENABLED? 1>` | 20. Bureaucracy defines it differently (unused) |
| `RFATAL` | (`return` M-FATAL) | Returns `M-FATAL` (2 in most titles) from the routine | 25. Plundered Hearts and Stationfall define `<PUSH 8>` and expand inline |

The built-in `RFATAL` returns the title's `M-FATAL` constant (defaulting to 2 if undefined). Nord and Bert does not load `misc.zil` (where `RFATAL` is defined) and has `M-FATAL` = 8, so it returns 8 (verified against the compiled `j3.z4` behavior).

`PROB` (uses `>=` vs `>` differently per title), `DISABLE` (AMFV uses `C-RTN`), and `TELL` (format specifiers vary per title) differ across titles, so they are not built-ins and are expanded from each title's definition.

## Dictionary and Syntax Tables

The ZIL parser (`gparser.zil`) relies on dictionary and syntax tables generated by the compiler. ZilPy reproduces these in `zilrt/vocab.py` (and `zilrt/vocab.lua` for Lua).

| ZIL Declaration | Runtime Reproduction |
|---|---|
| `SYNTAX`, `SYNONYM`, `BUZZ`, `DIRECTIONS` | Records declarations and assigns numbers on first use |
| Object `SYNONYM`, `ADJECTIVE` | Registers nouns and adjectives in the dictionary and builds word/number property tables |
| Dictionary words | `Word` class; part of speech and value readable via `GETB`. Version 3 layout (`P-PSOFF` = 4) distinguishes 6 leading chars, with POS at byte 4 and value at bytes 5–6. Version 4+ layout (`P-PSOFF` = 6) distinguishes 9 leading chars, with POS at byte 6 and value at bytes 7–8 |
| `VERBS` | Per-verb syntax table: 8 bytes per entry (object count, 2 prepositions, 2 FIND flags, 2 location masks, action number) |
| `ACTIONS`, `PREACTIONS` | Tables of `V-NAME` and `PRE-NAME` routines indexed by action number |
| `PREPOSITIONS` | Table of preposition words and numbers |
| Room exits | Z-machine-format tables distinguishing exit types by `PTSIZE` (`UEXIT`, `NEXIT`, `FEXIT`, `CEXIT`, `DEXIT`). Supports both 1-byte room layouts (`UEXIT` = 1) and word room layouts (`UEXIT` = 2: Trinity, AMFV) |
| `<ITABLE BYTE n>` | Table with element count `n` in the leading byte (for input buffers); elements are words |

Globals such as `VERBS` are not declared in the game source; `ZG` creates them on first reference.

## Known Limitations

- All 27 target titles have been verified to play through to their endings on both **Python** and **Lua** targets (see `docs/playthroughs/` for walkthroughs). For titles with RNG-dependent events (such as Starcross and Cutthroats), the same command sequence may not always succeed on every run.
  - **Zork I:** 350/350 points (Python: 385 moves / Lua: 397 moves)
  - **Zork II:** 400/400 points (Python: 334 moves / Lua: 395 moves)
  - **Zork III:** 7/7 points (Python: 230 moves / Lua: 228 moves)
  - **A Mind Forever Voyaging (AMFV):** Part I–III & Epilogue completed (reached `ACKNOWLEDGEMENTS`)
  - **Deadline:** Case solved (9/5 guilty verdict letter)
  - **Enchanter:** 400/400 points (Python: 262 moves / Lua: 261 moves)
  - **The Hitchhiker's Guide to the Galaxy:** 400/400 points (Python: 400 turns / Lua: 394 turns)
  - **The Lurking Horror:** 100/100 points (`President of the Institute`, Python: 538 turns / Lua: 289 commands)
  - **Moonmist:** Case solved (Red variation, arrest ending reached; 129 commands on both Python & Lua)
  - **Planetfall:** 80/80 points (`Galactic Overlord`)
  - **Sorcerer:** 400/400 points (Python: 396 moves / Lua: 396 moves)
  - **Spellbreaker:** 600/600 points (Python: 589 moves / Lua: 591 moves)
  - **Stationfall:** 80/80 points (`Intergalactic Mega-Hero`, Python: 412 commands / Lua: 438 commands)
  - **Suspended:** 129 cycles, 29,000 damage (`Ranking: 1`, 114 commands on both Python & Lua)
  - **Trinity:** 100/100 points (Python: 419 moves / Lua: 427 moves)
  - **The Witness:** Case solved (Monica arrested & convicted + author summary; Python: 31 commands / Lua: 29 commands)
  - **Ballyhoo:** 200/200 points
  - **Bureaucracy:** 21/21 points (`Bureaucrat`, apology letter from the bank)
  - **Cutthroats:** 250/250 points (`rich diver`)
  - **Hollywood Hijinx:** 150/150 points
  - **Infidel:** 400/400 points
  - **Nord and Bert Couldn't Make Head or Tail of It:** Solved all 7 chapters with full scores, final chapter 14/14 points (`Key to the City`)
  - **Plundered Hearts:** 25/25 points
  - **Seastalker:** 75/100 points, defeated Thorpe's Sea Cat ending
  - **Starcross:** 400/400 points (`Galactic Overlord`)
  - **Suspect:** Case solved (12/12 detective evidence points, Michael and Alicia arrested)
  - **Wishbringer:** 100/100 points (no-wishes route)

  However, not every scene or unvisited branch has been tested.
- Sherlock: The Riddle of the Crown Jewels is not yet supported (`PROPDEF` patterns and `PROPSPEC` are not implemented).
- `%<...>` whose condition depends on runtime values is not supported. `DEFMAC` is expanded by the evaluator, which supports only the subset of MDL used by the 27 titles' macros (unexpandable calls emit a warning and appear in `ZilPy.py --macro-report`).
- Not all ZIL forms are supported.
  Unsupported forms are emitted as function calls; running them requires a matching function in the runtime (`zilrt/`).
- Property names are handled as strings rather than numbers. Comparisons against `LOW-DIRECTION` are replaced with a check for whether the property is a direction.
- Syntax entries for the same verb are ordered in reverse of their declaration order, verified to match the compiled Zork I (`zork1/zork1.zip`) syntax table (not compared against other compiled titles).
- Z-machine support is based on version 3, with provisional support for version 4+ (EZIP).
  - Dictionary and exit layouts are inferred primarily from game-defined constants rather than `<VERSION>` (`P-PSOFF` = 4 for v3, 6 for v4+ dictionary; `UEXIT` = 2 for word-sized room exits), which may not always match the game's nominal version.
  - Trinity and A Mind Forever Voyaging have also been played through to their endings.
  - Screen splitting, sound effects (`SOUND` is a no-op), and single-character input are simplified. Upper-window contents are printed to normal output only when waiting for single-character input (such as Bureaucracy's application form and hint menus). `INPUT` reads one line and returns characters one by one (lines of 2+ characters also return a trailing newline; empty lines return only a newline).
  - Version display (Release / Serial number) uses fixed runtime values.
- In the MCP server's runtime error output (`ZIL call stack`), the Lua backend omits routines that made tail calls (because Lua does not keep stack frames for tail-called callers).

## Original Source Patches

ZilPy processes all sources uniformly without per-title special cases.

For bugs or omissions in the original ZIL sources that prevent transpiled code from running, `ZilSetup.py` patches the source before conversion (`PATCHES`). A patch is applied only when the target string appears in exactly one place, and is skipped if already applied. Files with unexpected contents emit a warning and are left untouched.

| Title | File | Patch |
|---|---|---|
| Bureaucracy | `parser.zil` | Fixes inability to parse hyphenated phone numbers like `665-4436` as numbers |
| Bureaucracy | `places.zil` | Prevents movement commands from treating directions as objects and reading addresses |
| Infidel | `verbs.zil` | Uses the last message when digging after uncovering the pyramid, avoiding out-of-bounds read on a 5-element table |
| Lurking Horror | `globals.zil` | Turns the `SOUNDS` routine into a no-op (ZilPy does not play sound effects) |
| Nord and Bert | `parser.zil` | Searches unplaced objects as in the compiled release |
| Nord and Bert | `tells.zil` | Adds `PICK-NEXT`, `PICK-ONE`, `DPRINT`, `TELL` format specifiers, and `PROB` missing from the older published source (restored from `j3.z4`) |
| Planetfall | `comptwo.zil` | Fixes a broken line |
| Planetfall, Suspect | `syntax.zil` | Removes debug syntax `Z = V-ESCAPE` so `z` remains an abbreviation for `wait` |
| Suspect | `goal.zil` | Fixes corridor number 0 causing an error and halting the first character's movement |
| Zork III | `3actions.zil` | Adds the leading `0` expected by `PICK-ONE` to the `YUKS` table |

Converting directly with `ZilPy.py` without `ZilSetup.py` does not apply these patches.

## Author

ZilPy is developed by SpaceBeagle, a project of the doujin circle "The Instrumentality of Narrative Description" (物語記述機構).

## License

ZilPy's own code (`Zil*.py`, etc.) is licensed under the MIT License (see `LICENSE` at the root, Copyright (c) 2026 SpaceBeagle).

The ZIL sources for Zork I, II, and III (`zork1/`, etc.) and their converted outputs (`out/zork1/`, etc.) were released by Microsoft under the MIT License (Copyright (c) 2025 Microsoft; see `LICENSE` in each folder).
Names such as ZORK are trademarks of their respective owners; this project is unofficial and unaffiliated with the rights holders.
