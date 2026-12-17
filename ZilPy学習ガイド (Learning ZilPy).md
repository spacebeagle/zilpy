# ZilPy 学習ガイド (Learning ZilPy)

[English](Learning%20ZilPy.md) | **日本語**

— または —

**Python のサブセットとランタイム関数でインタラクティブ・フィクションを書くための実践ガイド**

> 本書は、Infocom の古典的な入門書『Learning ZIL』(1989) の構成と学習の流れをベースに、**ZilPy**（Python のサブセット＋アドベンチャーゲーム用ランタイム関数群）でインタラクティブ・フィクション（IF）を読み書き・実行・コンパイルするためのガイドとして再構成したものです。
>
> **表記と範囲に関する注意**：
> - **ZilPych (`../zilpych_develop`) が中間言語バイナリーへ変換可能な言語範囲** は厳密には **`zilpy-core`** と呼びますが、**本稿内ではこれを単に `zilpy`（または ZilPy）と呼びます**。
> - **`zilpy-core` を超えた拡張フォーマット** では Python のより多くの言語仕様を使用することができますが、その場合であっても **必ず `../zilpy_parser_develop/menu_play.py` の全機能を使用してプレイできなければなりません**。

---

## 目次

- [はじめに：ZIL / ZILCH と ZilPy / ZilPych の関係](#はじめにzil--zilch-と-zilpy--zilpych-の関係)
- [第1章：基本事項 (Chapter 1: The Basics)](#第1章基本事項-chapter-1-the-basics)
- [第2章：部屋の作成 (Chapter 2: Creating Rooms)](#第2章部屋の作成-chapter-2-creating-rooms)
- [第3章：オブジェクトの作成 (Chapter 3: Creating Objects)](#第3章オブジェクトの作成-chapter-3-creating-objects)
- [第4章：ZilPy におけるルーチン (Chapter 4: Routines in ZilPy)](#第4章zilpy-におけるルーチン-chapter-4-routines-in-zilpy)
- [第5章：単純なアクションルーチン (Chapter 5: Simple Action Routines)](#第5章単純なアクションルーチン-chapter-5-simple-action-routines)
- [第6章：イベント (Chapter 6: Events)](#第6章イベント-chapter-6-events)
- [第7章：ZilPy コードについてさらに詳しく (Chapter 7: More About ZilPy Code)](#第7章zilpy-コードについてさらに詳しく-chapter-7-more-about-zilpy-code)
- [第8章：大きな全体像 (Chapter 8: The Bigger Picture)](#第8章大きな全体像-chapter-8-the-bigger-picture)
- [第9章：構文ファイル (Chapter 9: The Syntax File)](#第9章構文ファイル-chapter-9-the-syntax-file)
- [第10章：アクター (Chapter 10: Actors)](#第10章アクター-chapter-10-actors)
- [第11章：記述子 (Chapter 11: The Describers)](#第11章記述子-chapter-11-the-describers)
- [第12章：学びたくないが、学ぶ必要がある複雑なこと (Chapter 12: Complicated Stuff)](#第12章学びたくないが学ぶ必要がある複雑なこと-chapter-12-complicated-stuff)
- [第13章：画面制御・グラフィックスとサウンド (Chapter 13: Screen, Graphics, and Sound)](#第13章画面制御グラフィックスとサウンド-chapter-13-screen-graphics-and-sound)
- [第14章：ZilPy ファイルの整理 (Chapter 14: Organizing Your ZilPy Files)](#第14章zilpy-ファイルの整理-chapter-14-organizing-your-zilpy-files)
- [第15章：ゲームの実行・トランスコンパイル・バイナリー化 (Chapter 15: Running, Transpiling, and Compiling)](#第15章ゲームの実行トランスコンパイルバイナリー化-chapter-15-running-transpiling-and-compiling)
- [付録 A：プロパティ一覧 (Appendix A: Properties)](#付録-aプロパティ一覧-appendix-a-properties)
- [付録 B：フラグ一覧 (Appendix B: Flags)](#付録-bフラグ一覧-appendix-b-flags)
- [付録 C：共通ゲームルーチン一覧 (Appendix C: Common Game Routines)](#付録-c共通ゲームルーチン一覧-appendix-c-common-game-routines)
- [付録 D：ZilPy ランタイム命令・組み込み関数リファレンス (Appendix D: ZilPy Runtime Reference)](#付録-dzilpy-ランタイム命令組み込み関数リファレンス-appendix-d-zilpy-runtime-reference)

---

## はじめに：ZIL / ZILCH と ZilPy / ZilPych の関係

Infocom の名作テキストアドベンチャー（『Zork I』『Planetfall』『Deadline』など）を生み出したシステムは、2つの要素から成り立っています。

1. **ZIL (Zork Implementation Language)**  
   MIT の Lisp 系言語 **MDL のサブセット＋マクロ＋専用関数群** として設計された、アドベンチャーゲーム記述用の言語仕様です。
2. **ZILCH**  
   ZIL で書かれたソースコードをコンパイルし、仮想マシン（Z-machine）向けの中間言語バイナリー（ストーリーファイル）へ変換するコンパイラです。

これとまったく対称的な構造を持つのが **ZilPy** と **ZilPych** です。

1. **ZilPy（言語仕様 ＆ トランスコンパイラ）**  
   - **トランスコンパイラとしての ZilPy**：ZIL で書かれたアドベンチャーゲームを、可読性の高い Python コード（および Lua コード）へ自動変換します。
   - **言語仕様としての ZilPy**：変換によって生成される（あるいは人間が直接書くこともできる）**「Python のサブセット＋ランタイム関数群（`ZilRuntime` / `ZG`）」** で構成されたアドベンチャーゲーム記述言語です。Python 3 でそのまま直接実行・デバッグできるほか、MCP サーバー (`ZilMcp.py`) 経由で LLM からプレイすることもできます。
2. **ZilPych (`../zilpych_develop`)**  
   ZIL に対する ZILCH と同様に、**ZilPy（Python のサブセット＋関数群）で書かれたアドベンチャーゲームをコンパイルして中間言語バイナリー化** できるコンパイラです。

| 役割 | Infocom 原典系 | ZilPy エコシステム |
|---|---|---|
| ベース言語 | MDL | Python 3 |
| アドベンチャー言語仕様 | **ZIL**（MDL サブセット＋マクロ＋関数） | **ZilPy**（Python サブセット＋ランタイム関数） |
| バイナリーコンパイラ | **ZILCH**（ZIL → 中間言語バイナリー） | **ZilPych** (`../zilpych_develop`：ZilPy → 中間言語バイナリー) |
| 直接実行・デバッグ | （MDL 開発環境 / ストーリーファイル実行） | Python 3 + `ZilRuntime.py` (`zilrt/`) でネイティブ実行 |
| 相互変換 | — | `ZilPy.py` により ZIL → ZilPy へトランスコンパイル可能 |

### `zilpy-core` と拡張フォーマット（「Python のサブセット」として書く意味）

ZilPy のコードはそのまま Python 3 で動きますが、言語仕様には次の 2 つのレイヤーがあります。

1. **`zilpy-core`（本稿では単に `zilpy` と表記）**  
   **ZilPych (`../zilpych_develop`) で中間言語バイナリーへ変換可能な最小・厳格な Python サブセット＋ランタイム関数群** です。Python のあらゆる機能（任意のクラス階層、外部ライブラリ、浮動小数点数、動的メタプログラミングなど）を無制限に使うのではなく、以下の枠内で記述します。
2. **拡張フォーマット**  
   ZilPych による中間言語バイナリー化を必須としない代わりに、Python のより多くの言語仕様を使用できる拡張形式です。ただし、拡張フォーマットで記述した場合であっても、**必ず `../zilpy_parser_develop/menu_play.py` の全機能を使用してプレイできなければなりません**（状態参照・メニュー操作・セーブ／リストアなど `menu_play.py` が前提とするランタイム規約を維持する必要があります）。

本稿では、ZilPych でのバイナリー化にも対応できる **`zilpy-core`（本稿内では `zilpy` と表記）** を基準として解説します。主な制約は次の通りです。

- ゲームの共有状態・オブジェクト・ルーチンはすべてグローバル名前空間 **`ZG`** を介して宣言・参照する。
- ルーチンは **`@ZG.routine('ZIL名')`** を付けた通常の Python 関数として定義する。
- 部屋とオブジェクトは **`ZG.world.declare_object(...)`** で宣言し、状態操作は `MOVE`・`REMOVE`・`FSET`・`FCLEAR`・`GETP`・`PUTP` などのランタイム関数で行う。
- 数値演算は 16 ビット符号付き整数（`-32768` 〜 `32767`）の範囲を意識し、除算は整数除算 `//` を使う。
- 配列的なデータ構造には Python の `list` や `dict` を直接使うのではなく、ランタイムの **`TABLE` / `LTABLE` / `PTABLE` / `ITABLE`** と **`GET` / `PUT` / `GETB` / `PUTB`** を使う。
- 出力は `print()` ではなく **`TELL(...)`** や `CRLF()` などのランタイム出力関数を使う。

本書を読み進めれば、この Python サブセットの書き方と、インタラクティブ・フィクションの設計手法の両方を自然に身につけることができます。

---

# 第1章：基本事項 (Chapter 1: The Basics)

## 1.1 基本的な構成要素 (The Basic Ingredients)

インタラクティブ・フィクション（以下 IF）を ZilPy で執筆する際、主に **「オブジェクト (objects)」** と **「ルーチン (routines)」** という2種類の要素を扱います。

- **オブジェクト (objects)** には大きく分けて2つのカテゴリーがあります。
  - **部屋 (rooms)**：『Zork I』の `LIVING_ROOM` や、『Leather Goddesses』の `JOES_BAR` など。
  - **物体 (objects)**：『Zork I』の `LANTERN`（真鍮のランタン）や、『Hitchhiker's Guide』の `GOWN`（ドレッシングガウン）など。
  - ZilPy では、部屋も物体も内部的には同じ `ZObject` として扱われ、`ZG.world.declare_object(...)` で宣言します。
- **ルーチン (routines)** とは、様々な機能を果たす小さな Python 関数（`@ZG.routine(...)` 付き）のことです。多くの種類がありますが、まず関心を持つべきは **「アクションルーチン (action routines)」** です。これらは部屋やオブジェクトに直接結びついています。

## 1.2 ハンドラ (The Handler)

IF においてプレイヤーが入力を与えると、ゲームは応答を生成しなければなりません。

```text
>HIT UNCLE OTTO WITH THE HAMMER
You knock some sense back into Uncle Otto, and he stops insisting that he's Napoleon Bonaparte.
```

どこかで、ゲームはこの応答を表示することを決定しました。この応答を処理・表示した部分を **ハンドラ (handler)** と呼びます。入力は必ずどこかで処理される必要があり、無応答 (non-response) は常にバグです。

```text
>UNCLE OTTO, REMOVE YOUR HAND FROM YOUR SHIRT
>
```

## 1.3 パーサーの役割 (The Parser's Role)

あらゆる IF には **パーサー (parser)** と呼ばれるプログラム（ZilPy では `gparser.py` 内の `ZG.PARSER()`）が存在します。まずパーサーは入力を受け取り、解釈できるか確認します。解読不能な場合は入力を拒否します（**parser failure**）。

```text
>EXAMINE THE FLEECY CLOUD
[I don't know the word "fleecy."]

>ASK UNCLE OTTO ABOUT MOSCOW AND WATERLOO
[You can't use multiple objects with the verb "ask."]
```

パーサーが正常に解析できた場合、次の3つの情報をグローバル変数（`ZG` の属性）としてゲームの残りの部分に渡します。

- **`ZG.PRSA`** (verb / 動詞の内部アクション番号)
- **`ZG.PRSO`** (direct object / 直接目的語オブジェクト)
- **`ZG.PRSI`** (indirect object / 間接目的語オブジェクト)

最初の例では、`ZG.PRSA` は `SYMBOL('V?HIT')`（あるいは構文で割り当てられた `V?ATTACK` 等）、`ZG.PRSO` は `ZG.UNCLE_OTTO`、`ZG.PRSI` は `ZG.HAMMER` となります。

すべての入力に `PRSI` があるわけではありません。

```text
>CALL THE FUNNY FARM
Men in white coats arrive and hustle Uncle Otto into the wagon.
```

この場合、`ZG.PRSO` は `ZG.FUNNY_FARM`、`ZG.PRSI` には `False` が入ります。さらに `YELL`、`PANIC`、`INVENTORY` のように目的語を取らない入力では、`ZG.PRSO` と `ZG.PRSI` の両方が `False` になります。なお、`PRSO` なしに `PRSI` だけが存在することはなく、すべての有効な入力には必ず `ZG.PRSA` が存在します。

## 1.4 基本的な処理シーケンス (The Basic Handling Sequence)

パーサーが `ZG.PRSA`、`ZG.PRSO`、`ZG.PRSI` を特定すると、`ZG.PERFORM()` が誰に入力を処理させるかを順番に試します。

1. まず **`ZG.PRSI` のアクションルーチン**（存在する場合）に最初のチャンスが与えられます。処理して `True` を返せば、そこでターン処理は完了します。
2. 処理されなかった（`False` を返した）場合、次に **`ZG.PRSO` のアクションルーチン** にチャンスが与えられます。
3. それも `False` を返した場合、最後に **動詞のデフォルトルーチン**（`V_...`）に委ねられます。

誰が処理したかによる応答の違いの例：

```text
>HIT THE OAK CHEST WITH THE CROWBAR
The crowbar bends! It appears to be made of rubber, not iron!
  -> (PRSI のアクションルーチンが処理)

The sound of the impact reverberates inside the chest.
  -> (PRSO のアクションルーチンが処理)

Hitting the oak chest accomplishes nothing.
  -> (動詞のデフォルトルーチンが処理)
```

動詞デフォルトは汎用的な応答しかできません。重要なアイテムや場面ではアクションルーチンで色彩豊かな応答を書き、それ以外はデフォルトに任せるバランスが IF 設計の要です。

---

# 第2章：部屋の作成 (Chapter 2: Creating Rooms)

## 2.1 一般的な部屋の定義の形式 (What a Typical Room Definition Looks Like)

『Zork I』の Living Room の定義を ZilPy で書くと、以下のようになります。

```python
ZG.world.declare_object('LIVING_ROOM', 'LIVING-ROOM', lambda: {
    'LOC': ZG.ROOMS,
    'DESC': 'Living Room',
    'EAST': ('TO', ZG.KITCHEN),
    'WEST': ('TO', ZG.STRANGE_PASSAGE, 'IF', 'CYCLOPS_FLED', 'ELSE',
             'The wooden door is nailed shut.'),
    'DOWN': ('PER', ZG.TRAP_DOOR_EXIT),
    'ACTION': ZG.LIVING_ROOM_F,
    'FLAGS': ('RLANDBIT', 'ONBIT', 'SACREDBIT'),
    'GLOBAL': ZG.STAIRS,
    'PSEUDO': ('NAILS', ZG.NAILS_PSEUDO, 'NAIL', ZG.NAILS_PSEUDO),
})
```

各要素を見ていきましょう。

- **`ZG.world.declare_object(py_name, zil_name, props_factory)`**  
  第1引数が Python / `ZG` 上の識別子名（`'LIVING_ROOM'`）、第2引数が元の ZIL 名（`'LIVING-ROOM'`、デバッグやメタ情報用）、第3引数がプロパティ辞書を返す `lambda:` です。  
  なぜ `lambda:` で包むのでしょうか？ 部屋同士は「Living Room から東へ Kitchen、Kitchen から西へ Living Room」のように **相互参照（循環参照）** するためです。`lambda:` にしておくことで、全ファイルの宣言が終わったあと、`ZG._link()` のタイミングで初めて評価され、前方参照や循環参照が安全に解決されます。
- **`'LOC': ZG.ROOMS`**  
  すべての部屋は `ZG.ROOMS` という特別なオブジェクトの中に配置されます。
- **`'DESC': 'Living Room'`**  
  プレイヤーが部屋に入るたびに表示される外部名（短い名前）です。内部名（`LIVING_ROOM`）と外部名（`'Living Room'`）は一致していなくても構いません。

## 2.2 出口 (Exits)

部屋のプロパティの多くは、各方向（`'NORTH'`, `'SOUTH'`, `'EAST'`, `'WEST'`, `'NE'`, `'NW'`, `'SE'`, `'SW'`, `'UP'`, `'DOWN'`, `'IN'`, `'OUT'`）への出口です。ZilPy ランタイム（`zilrt/exits.py`）は、Z-machine 互換の 5 種類の出口表現をすべてサポートしています。

1. **UEXIT（無条件出口：Unconditional Exit）**
   ```python
   'EAST': ('TO', ZG.KITCHEN),
   ```
   プレイヤーが `EAST` と入力すれば、無条件で `ZG.KITCHEN` へ移動します。

2. **CEXIT（条件付き出口：Conditional Exit）**
   ```python
   'WEST': ('TO', ZG.STRANGE_PASSAGE, 'IF', 'CYCLOPS_FLED', 'ELSE',
            'The wooden door is nailed shut.'),
   ```
   グローバル変数 `ZG.CYCLOPS_FLED` が真なら `ZG.STRANGE_PASSAGE` へ移動し、偽なら `'ELSE'` のメッセージを表示します。
   - **重要**：`'IF'` の後ろに書くグローバル変数名は、`ZG.CYCLOPS_FLED` ではなく **文字列 `'CYCLOPS_FLED'`** にします（実行時に最新の値を `VALUE()` で読み出すため、`GlobalRef` として登録されます）。
   - `'ELSE'` 以降は省略可能で、省略するとデフォルトの `"You can't go that way."` が使われます。

3. **FEXIT（関数出口：Function Exit）**
   ```python
   'DOWN': ('PER', ZG.TRAP_DOOR_EXIT),
   ```
   プレイヤーが `DOWN` と入力するとルーチン `ZG.TRAP_DOOR_EXIT()` が呼ばれます。移動先となる部屋オブジェクト（例：`return ZG.CELLAR`）を返せばそこへ移動し、`return False` を返せば移動しません（移動できない理由はルーチン内で `TELL` します）。

4. **NEXIT（非存在出口：Non-Exit）**
   ```python
   'NW': "The soldier at Uncle Otto's front door informs you that only Emperor Bonaparte is allowed through.",
   ```
   あるいはタプル形式で `'NW': ('SORRY', "...")` と書くこともできます。移動できない方向に対して、デフォルトよりも面白いカスタムメッセージを返したいときに使います。

5. **DEXIT（ドア出口：Door Exit）**
   ```python
   'SOUTH': ('TO', ZG.GARAGE, 'IF', 'GARAGE_DOOR', 'IS', 'OPEN', 'ELSE',
             'You ought to use the garage door opener.'),
   ```
   グローバル変数の代わりにオブジェクト（ここでは `'GARAGE_DOOR'`）の `'OPENBIT'` フラグが立っているかを判定します。`'ELSE'` を省略すると、ゲームが `"You'll have to open the garage door, first."` のような標準メッセージを返します。

## 2.3 部屋定義のその他の部分 (Other Parts of a Room Definition)

- **`'ACTION': ZG.LIVING_ROOM_F`**  
  この部屋に結びつくアクションルーチンを指定します。慣習的に末尾に `_F`（または `_FCN`）を付けます。
- **`'FLAGS': ('RLANDBIT', 'ONBIT', 'SACREDBIT')`**  
  部屋に適用される初期フラグをタプル（1個だけなら文字列 `'RLANDBIT'` でも可）で指定します。
  - `'RLANDBIT'`：陸上の部屋であることを示します。
  - `'ONBIT'`：常に明るい部屋であることを示します。
  - `'SACREDBIT'`：『Zork I』固有のフラグで、泥棒が侵入しない部屋を示します。
  - 慣習的にフラグ名は `BIT` で終わらせます。
- **`'GLOBAL': ZG.STAIRS`**  
  この部屋から参照できるローカルグローバルオブジェクト（複数はタプル `(ZG.STAIRS, ZG.CHIMNEY)`）を指定します（7.4節参照）。
- **`'PSEUDO': ('NAILS', ZG.NAILS_PSEUDO, ...)`**  
  実体オブジェクトを作らずに簡単な反応だけを返す擬似オブジェクトを定義します（付録A参照）。

---

# 第3章：オブジェクトの作成 (Chapter 3: Creating Objects)

## 3.1 オブジェクト定義の形式 (What an Object Definition Looks Like)

『Zork I』の真鍮のランタン（brass lantern）を ZilPy で定義すると以下のようになります。

```python
ZG.world.declare_object('LANTERN', 'LANTERN', lambda: {
    'LOC': ZG.LIVING_ROOM,
    'SYNONYM': ('LAMP', 'LANTERN', 'LIGHT'),
    'ADJECTIVE': 'BRASS',
    'DESC': 'brass lantern',
    'FLAGS': ('TAKEBIT', 'LIGHTBIT'),
    'ACTION': ZG.LANTERN_F,
    'FDESC': 'A battery-powered lantern is on the trophy case.',
    'LDESC': 'There is a brass lantern (battery-powered) here.',
    'SIZE': 15,
})
```

## 3.2 オブジェクトのプロパティ (Object Properties)

- **`'LOC'`**  
  ゲーム開始時のオブジェクトの配置場所です。ここでは `ZG.LIVING_ROOM` に置かれています。プレイヤーが拾うと `LOC` は `ZG.PLAYER`（または `ZG.PROTAGONIST` / `ZG.ADVENTURER`）に変わり、床に置くとその部屋になります。
- **`'SYNONYM'`** / **`'ADJECTIVE'`**  
  プレイヤーがそのオブジェクトを指すために使える名詞と形容詞です（1つなら文字列、複数ならタプル）。少なくとも1つの `'SYNONYM'` が必要です。上の例では `lamp`, `lantern`, `light`, `brass lamp`, `brass lantern`, `brass light` のいずれもランタンを指します。ランタイムが自動的にゲーム辞書に登録します。
- **`'DESC'`**  
  外部から見た短い名前です。動詞デフォルト（例：`I doubt the brass lantern would agree with you.`）やインベントリ表示で使われます。
- **`'FLAGS'`**  
  開始時に立っているフラグです。`'TAKEBIT'` は拾えること、`'LIGHTBIT'` は点灯・消灯できることを表します。点灯すると実行時に `FSET(ZG.LANTERN, Flag('ONBIT'))` で `'ONBIT'` が立てられます。
- **`'ACTION'`**  
  ランタンが `ZG.PRSI` または `ZG.PRSO` になったときに呼び出されるアクションルーチン（`ZG.LANTERN_F`）です。
- **`'FDESC'`** / **`'LDESC'`**  
  `'FDESC'` はプレイヤーが一度も触っていない（`'TOUCHBIT'` が立っていない）ときの初回説明文、`'LDESC'` は床に置かれたあとの説明文です。両方なければ `'DESC'` を使って `"There is a brass lantern here."` のように表示されます。
- **`'SIZE'`**  
  オブジェクトの物理的な大きさ（重さ）です。指定しない場合のデフォルトは `PROPDEF('SIZE', 5)` で設定された値（通常 5）になります。

---

# 第4章：ZilPy におけるルーチン (Chapter 4: Routines in ZilPy)

## 4.1 基本構成 (The Basic Parts)

ルーチンは部屋やオブジェクトという「骨格」を動かす「筋肉」です。ZilPy では、`@ZG.routine('ZIL名')` デコレータを付けた Python 関数として定義します。

```python
@ZG.routine('ROUTINE-NAME')
def ROUTINE_NAME(arg1, arg2):
    # ルーチン本体
    ...
```

`@ZG.routine(...)` を付けることで、関数は `ZG.ROUTINE_NAME` としてグローバル名前空間に登録され、他のモジュールからも循環参照を気にせず呼び出せるようになります（また、ZilPych コンパイラがこれを Z-machine ルーチンとして認識します）。

単純なルーチンの例を2つ見てみましょう。

```python
@ZG.routine('TURN-OFF-HOUSE-LIGHTS')
def TURN_OFF_HOUSE_LIGHTS():
    FCLEAR(ZG.LIVING_ROOM, Flag('ONBIT'))
    FCLEAR(ZG.DINING_ROOM, Flag('ONBIT'))
    return FCLEAR(ZG.KITCHEN, Flag('ONBIT'))


@ZG.routine('INCREMENT-SCORE')
def INCREMENT_SCORE(NUM_l):
    ZG.SCORE = (ZG.SCORE + NUM_l)
    if ZG.SCORE_NOTIFICATION_ON:
        return TELL('Your score has just gone up by ', N, NUM_l, '.', CR)
    else:
        return False
```

ここで重要なポイントが3つあります。

1. **グローバルとローカルの明確な区別**  
   - ZIL の `,SCORE` や `,LIVING-ROOM`（グローバル変数・オブジェクト・部屋）は、ZilPy では **`ZG.SCORE`**、**`ZG.LIVING_ROOM`** のように `ZG.` を付けます。
   - ZIL の `.NUM`（ローカル変数・引数）は、`ZG.` を付けず通常の Python ローカル変数になります。
2. **ランタイム公開名との衝突回避（`_l` サフィックス）**  
   上の例で引数が `NUM_l` になっているのは、ランタイムの書式指定子 `NUM` と名前が衝突するからです。ZilPy では `LOC`・`OBJ`・`NUM`・`C`・`O` などランタイムの公開名と同じ名前のローカル変数には末尾に `_l` を付けます。
3. **フラグの指定には `Flag('...')` を使う**  
   `FSET` / `FCLEAR` / `FSET_p` に渡すフラグは `Flag('ONBIT')` のように書きます（文字列 `'ONBIT'` も互換性のため受け入れますが、`Flag('ONBIT')` が標準形式です）。

## 4.2 ルーチンの呼び出し (Calling a Routine)

ルーチンを呼ぶときは、`ZG.ルーチン名(...)` の形で呼び出します。

```python
@ZG.routine('ROUTINE-A')
def ROUTINE_A():
    TELL('Routine-B is about to be called by Routine-A.', CR)
    ZG.ROUTINE_B()
    return TELL('Routine-B just called by Routine-A.', CR)
```

### 引数の3種類（必須引数・オプション引数・補助ローカル変数）

ZIL の引数リスト `(X "OPT" Y "AUX" Z)` に対応する書き方は、Python ではきわめて自然です。

- **必須引数**：通常の関数引数 `def LINE_IN_RHYME(ARG_A, ARG_B):`
- **オプション引数**：デフォルト値 `None` を与え、未指定時に初期化します。
- **補助ローカル変数 (`"AUX"`)**：関数本体の先頭で `0` や `False` に初期化します。

```python
@ZG.routine('RHYME')
def RHYME():
    ARG1 = 0
    ARG2 = 0
    ARG1 = 30
    ARG2 = 'September'
    ZG.LINE_IN_RHYME(ARG1, ARG2)
    ARG1 = 28
    ARG2 = 'February'
    ZG.LINE_IN_RHYME(ARG1, ARG2)


@ZG.routine('LINE-IN-RHYME')
def LINE_IN_RHYME(ARG_A, ARG_B):
    return TELL(N, ARG_A, ' days hath ', ARG_B, ',', CR)
```

オプション引数を持つルーチンの例：

```python
@ZG.routine('OPEN-DOOR')
def OPEN_DOOR(DOOR, KEY=None):
    TELL('You open the ', D, DOOR)
    if KEY:
        TELL(' with the ', D, KEY)
    return TELL('.', CR)
```

`ZG.OPEN_DOOR(ZG.OAK_DOOR)` と呼べば `"You open the oak door."`、`ZG.OPEN_DOOR(ZG.OAK_DOOR, ZG.LARGE_RUSTY_KEY)` と呼べば `"You open the oak door with the large rusty key."` と表示されます。

## 4.3 条件分岐 (Conditionals)

ZIL の `COND` は、ZilPy では Python の **`if` / `elif` / `else`** に対応します。

```python
if predicate_1():
    do_stuff_1()
elif predicate_2():
    do_stuff_2()
elif predicate_3():
    do_stuff_3()
```

複数の条件を独立してチェックしたい場合は、複数の `if` 文を並べます。

```python
if predicate_1():
    do_stuff_1()
if predicate_2():
    do_stuff_2()
```

## 4.4 ルーチンの終了と戻り値 (Exiting a Routine)

IF のハンドラでは、**ルーチンが真（処理した）を返すか偽（処理しなかった）を返すか** が極めて重要です。

- **`return True`**（ZIL の `<RTRUE>`）：即座にルーチンを終了し、真を返します。アクションルーチンが入力を処理したことを `PERFORM` に伝えます。
- **`return False`**（ZIL の `<RFALSE>`）：即座にルーチンを終了し、偽を返します。「このルーチンでは処理しないので次のハンドラへ回してほしい」という意味になります。
- **`return 2`**（ZIL の `<RFATAL>`）：致命的終了（ターンの中断など）を示す値 `2`（`ZG.M_FATAL`）を返します。
- **`return 値`**：オブジェクト・整数・文字列など特定の値を返します。

```python
@ZG.routine('FIND-FOOD')
def FIND_FOOD():
    FOOD = 0
    if IN_p(ZG.HAM_SANDWICH, ZG.HERE):
        FOOD = ZG.HAM_SANDWICH
    elif IN_p(ZG.CANDY_BAR, ZG.HERE):
        FOOD = ZG.CANDY_BAR
    elif IN_p(ZG.BELGIAN_ENDIVE, ZG.HERE):
        FOOD = ZG.BELGIAN_ENDIVE
    else:
        FOOD = False
    return FOOD
```

> **注意**：Python の関数は `return` を省略すると `None`（偽として扱われる）を返します。特に `TELL(...)` は常に `True` を返すため、`return TELL(...)` と書けば「メッセージを表示して、処理完了 (`True`) を返す」という 1 行のイディオムになります。

## 4.5 ZilPy ランタイム命令 (ZilPy Runtime Instructions)

ZilPy コードの中で `ZG.` を付けずに直接呼ばれる関数（`FCLEAR`, `FSET`, `MOVE`, `REMOVE`, `RANDOM`, `SAVE`, `QUIT`, `TELL` など）は、Z-machine のオペコード（ZIL 命令）や組み込みマクロに対応する **ランタイム関数** です（`from ZilRuntime import *` で取り込まれます）。

```python
FCLEAR(ZG.SEARCHLIGHT, Flag('ONBIT'))
LAP_COUNTER = 12
n = RANDOM(100)
SAVE()
QUIT()
```

ランタイム命令の完全な一覧は付録 D を参照してください。

---

# 第5章：単純なアクションルーチン (Chapter 5: Simple Action Routines)

## 5.1 単純なオブジェクトアクションルーチン (A Simple Object Action Routine)

`AVOCADO` オブジェクトに `'ACTION': ZG.AVOCADO_F` を設定したとします。そのアクションルーチン `AVOCADO_F` は次のように書けます。

```python
@ZG.routine('AVOCADO-F')
def AVOCADO_F():
    if VERB_p('EAT'):
        REMOVE(ZG.AVOCADO)
        return TELL('The avocado is so delicious that you eat it all.', CR)
    elif VERB_p('CUT', 'OPEN'):
        FSET(ZG.AVOCADO, Flag('OPENBIT'))
        MOVE(ZG.AVOCADO_PIT, ZG.AVOCADO)
        return TELL('You halve the avocado, revealing a gnarly pit.', CR)
    else:
        return False
```

ここで登場した重要な要素を確認しましょう。

- **`VERB_p('EAT')` / `VERB_p('CUT', 'OPEN')`**  
  ZIL の共通マクロ `<VERB? ...>` に対応するランタイム関数です。現在の動詞 `ZG.PRSA` が、引数に並べた動詞名のいずれかと一致すれば `True` を返します（末尾の `_p` は ZIL の `?` の変換規則です）。
- **`REMOVE(ZG.AVOCADO)`**  
  オブジェクトの `LOC` をなし（ゲーム世界から消去）にします。
- **`FSET(ZG.AVOCADO, Flag('OPENBIT'))`** / **`FCLEAR(ZG.IRON_GATE, Flag('OPENBIT'))`**  
  オブジェクトにフラグを立てる／消す命令です。`CLOSEDBIT` のような逆フラグは作らず、`OPENBIT` の有無だけで開閉を表現します。
- **`MOVE(ZG.AVOCADO_PIT, ZG.AVOCADO)`**  
  `AVOCADO_PIT` を `AVOCADO` の中へ移動させます。
- **`return TELL(..., CR)`**  
  テキストと改行（`CR`）を出力し、同時に `True` を返して「入力を処理した」ことを `PERFORM` に伝えます。どの条件にも当てはまらない場合は `return False` で次のハンドラへ処理を譲ります。

## 5.2 その他の共通述語 (Other Common Predicates)

- **等価比較 (`==`, `in`)**  
  ZIL の `<EQUAL? ,HERE ,DRAGONS-LAIR>` は Python の `==`、複数候補の `<EQUAL? <LOC ,UNCLE-OTTO> ,PARIS ,WATERLOO>` は `in` タプルで表します。
  ```python
  if ZG.HERE == ZG.DRAGONS_LAIR:
      ...

  @ZG.routine('IS-OTTO-ON-ELBA?')
  def IS_OTTO_ON_ELBA_p():
      if LOC(ZG.UNCLE_OTTO) in (ZG.PARIS, ZG.WATERLOO):
          return False
      else:
          return True
  ```
- **グローバル／ローカル変数の真偽判定**  
  ```python
  if ZG.CYCLOPS_FLED:
      ...
  if OTTO_TO_SANITORIUM:
      TELL('The van drives away, turning left toward Happy Dale.', CR)
  ```
- **フラグの確認：`FSET_p(obj, Flag('...'))`**  
  `FSET`（設定）と `FSET_p`（確認）を混同しないように注意してください。
  ```python
  if FSET_p(ZG.AVOCADO, Flag('OPENBIT')):
      ...
  ```
- **包含の確認：`IN_p(obj, container)`**  
  `EGGS` の `LOC` が `BASKET` であるかを確認します。
  ```python
  if IN_p(ZG.EGGS, ZG.BASKET):
      ...
  ```
- **目的語・部屋の共通述語：`PRSO_p(...)`, `PRSI_p(...)`, `ROOM_p(...)`**  
  ```python
  if PRSO_p(ZG.LANTERN, ZG.CANDLES):
      ...
  if ROOM_p(ZG.KITCHEN, ZG.LIVING_ROOM):
      ...
  ```

## 5.3 より複雑な述語 (More Complex Predicates)

`not`、`and`、`or` を使って複雑な条件を組み立てられます。より本格的な `AVOCADO_F` の例です。

```python
@ZG.routine('AVOCADO-F')
def AVOCADO_F():
    if VERB_p('EAT'):
        if ZG.AVOCADO_POISONED:
            REMOVE(ZG.AVOCADO)
            return TELL('You begin to feel sick.', CR)
        elif (ZG.HERE == ZG.GARDEN_OF_EDEN) and IN_p(ZG.SNAKE, ZG.TREE_OF_KNOWLEDGE):
            MOVE(ZG.APPLE, ZG.HERE)
            return TELL(
                'The avocado is so unappetizing. Suddenly, a seductive voice beckons '
                'from the tree. A moment later, a succulent apple lands at your feet.',
                CR,
            )
        else:
            REMOVE(ZG.AVOCADO)
            MOVE(ZG.AVOCADO_PIT, ZG.PLAYER)
            return TELL('You eat the entire avocado. It was filling, if not tasty.', CR)
    elif (
        VERB_p('THROW')
        and (ZG.HERE == ZG.MIDWAY)
        and (not ZG.BALLOON_POPPED)
        and ZG.HAWKER_AT_CIRCUS_p()
    ):
        MOVE(ZG.AVOCADO, ZG.MIDWAY_BOOTH)
        return TELL(
            'The avocado bounces off the balloon. The hawker sneers, '
            '"You\'d have more luck with a dart, kiddo! Only two bits!"',
            CR,
        )
    elif VERB_p('COOK') and ((ZG.HERE != ZG.KITCHEN) or (not IN_p(ZG.COOKPOT, ZG.OVEN))):
        return TELL("Even a master chef couldn't cook an avocado with what you've got!", CR)
    else:
        return False
```

Python ではシングルクォート `'...'` とダブルクォート `"..."` の両方を使えるため、台詞の中にダブルクォートが含まれる場合もエスケープが見やすく書けます。

## 5.4 部屋のアクションルーチン (Room Action Routines)

部屋のアクションルーチンは、どのような目的で呼ばれたかを示す引数 **`RARG`**（Room ARGument）を受け取ります。

- **`ZG.M_LOOK`**：部屋の説明文を表示するとき（`LOOK` や入室時）。状況に応じて説明が変わる部屋で使います。
- **`ZG.M_ENTER`**：プレイヤーが部屋に入った直後。オブジェクトの移動や入室演出に使います。

```python
@ZG.routine('CAFETERIA-F')
def CAFETERIA_F(RARG):
    if RARG == ZG.M_LOOK:
        TELL('This is a lunch room, with windows overlooking a loading dock. ')
        if IN_p(ZG.LUNCH_CROWD, ZG.CAFETERIA):
            TELL('Every table is jammed with patrons. ')
        return TELL('The only exit is north.', CR)
    else:
        return False


@ZG.routine('CRYPT-F')
def CRYPT_F(RARG):
    if RARG == ZG.M_ENTER:
        MOVE(ZG.POLTERGEIST, ZG.HERE)
        return TELL(
            'Upon entering the crypt, a cold icy wind cuts through your skin, '
            'and you realize that the dreaded poltergeist is near!',
            CR, CR,
        )
    elif RARG == ZG.M_LOOK:
        return TELL('This is a spooky room...', CR)
    else:
        return False
```

### 演習一 (EXERCISE ONE)

ここまで学んだ知識を使って、相互に接続された約 5 つの部屋と、約 5 つのオブジェクトで構成される小さなマップを設計し、`ZG.world.declare_object` と `@ZG.routine` で実装してみましょう。すべてのオブジェクトと少なくとも2つの部屋にアクションルーチンを書いてみてください。

---

# 第6章：イベント (Chapter 6: Events)

## 6.1 定義 (Definition)

ランプの電池切れ、地震、殺人者の出現など、プレイヤーの入力とは別に時間経過で起きる出来事を **割り込み (interrupts)** と呼びます。慣習的にルーチン名は `I_` で始めます。

```python
@ZG.routine('I-OTTO-GOES-NUTS')
def I_OTTO_GOES_NUTS():
    FSET(ZG.UNCLE_OTTO, Flag('LOONYBIT'))
    if IN_p(ZG.UNCLE_OTTO, ZG.HERE):
        return TELL(
            "Sigh; it appears that Uncle Otto's delusion has returned; "
            "he has begun shouting orders to unseen troops.",
            CR,
        )
    else:
        return False
```

## 6.2 割り込みシステムの仕組み (How the Interrupt System Works)

時間が進むターン（パーサー失敗や `VERBOSE`・`SCRIPT` 等のメタコマンドを除く）の終わりに、`ZG.CLOCKER()` が呼ばれます。`CLOCKER` はキューに入っている割り込みの残りターン数を減らし、時間になったルーチンを `APPLY(...)` で呼び出します。

- `TELL` などでプレイヤーに何かを知らせた割り込みルーチンは **`return True`** を返します。
- 何も表示しなかった場合は **`return False`** を返します。

これは `WAIT` コマンド（複数ターン待機）を適切に中断させるために不可欠です。何か重要な出来事が起きて `True` が返ると、`V_WAIT` は待機を中断してプレイヤーに判断を委ねます。

## 6.3 割り込みルーチンのキューイング (Queuing Interrupt Routines)

割り込みのスケジュールには `ZG.QUEUE`（および作品によっては `ENABLE(ZG.QUEUE(...))`）を使います。

```python
ZG.QUEUE(ZG.I_SHOOTING_STAR, 10)  # 10 ターン後に実行
```

- `1` を指定すると、そのターンの終了時（次のプロンプトの直前）に実行されます。
- **`-1`** を指定すると、`ZG.DEQUEUE(ZG.I_...)`（または `DISABLE`）で停止するまで **毎ターン** 実行されます。

毎ターン実行されるトラックの割り込み例（`TRUCK_COUNTER` はグローバル変数として 0 で初期化）：

```python
@ZG.routine('I-TRUCK')
def I_TRUCK():
    ZG.TRUCK_COUNTER = (ZG.TRUCK_COUNTER + 1)
    if ZG.TRUCK_COUNTER == 1:
        MOVE(ZG.TRUCK, ZG.STREET)
        return TELL('A truck begins speeding toward you.', CR)
    elif ZG.TRUCK_COUNTER == 2:
        return TELL('The truck loudly honks its horn.', CR)
    elif ZG.TRUCK_COUNTER == 3:
        if ZG.HERE == ZG.STREET:
            return ZG.JIGS_UP(
                'Since you refuse to move out of the way, '
                'the truck merges you into the pavement.'
            )
        else:  # プレイヤーは避けた
            return TELL(
                'The truck blasts you with hot exhaust fumes as it rumbles past.',
                CR,
            )
    else:  # counter == 4
        ZG.DEQUEUE(ZG.I_TRUCK)
        ZG.TRUCK_COUNTER = 0
        return TELL('The truck vanishes in the direction of Hoboken.', CR)
```

`ZG.JIGS_UP(...)` はメッセージを表示してプレイヤーを死亡させる共通ルーチンです。また、Python の `#` で始まるコメントは実行時にも ZilPych コンパイル時にも無視されます。

## 6.4 部屋の `M_END` (Room M-Ends)

毎ターンの終わり（`CLOCKER` の前）に、現在の部屋のアクションルーチンは **`ZG.M_END`** を引数として自動的に呼ばれます。特定の部屋にいる間だけ起きる雰囲気描写やイベントに便利です。

```python
@ZG.routine('AIRPORT-F')
def AIRPORT_F(RARG):
    if RARG == ZG.M_ENTER:
        return ZG.QUEUE(ZG.I_STRAFING, 5)
    elif RARG == ZG.M_LOOK:
        return TELL('You are on the tarmac of an airport runway...', CR)
    elif RARG == ZG.M_END:
        if ZG.BATTLE_BEGUN:
            return ZG.JIGS_UP(
                'The shadow of a bomber sweeps across the airfield. '
                'The tarmac where you were standing is now a giant hole.'
            )
        return TELL('A plane zooms low overhead.', CR)
    else:
        return False
```

---

# 第7章：ZilPy コードについてさらに詳しく (Chapter 7: More About ZilPy Code)

## 7.1 ZilPy での数学的表現 (Math in ZilPy)

ZIL では前置記法（`<+ 4 7>`）でしたが、ZilPy は Python サブセットなので、なじみのある **中置記法** で書けます。

```python
a = 4 + 7
b = 50 - 10
c = 5 * 12
d = 20 // 4          # 整数除算（/ ではなく // を使う）
r = ZG.FAT_LADYS_WEIGHT % 10   # 剰余 (ZIL の MOD)
expr = (10 + 5) * ((26 // 2) - 5)

ZG.SPACESHIP_TEMP = ZG.SPACESHIP_TEMP - 10
```

比較も通常の Python 演算子（`==`, `!=`, `<`, `>`, `<=`, `>=`）を使います。

```python
if (ZG.POPULATION(ZG.BAR) + ZG.POPULATION(ZG.RESTAURANT) + ZG.POPULATION(ZG.COFFEE_SHOP)) > 100:
    MOVE(ZG.POLICEMAN, ZG.RESTAURANT)
    TELL(
        'A policeman shows up, loudly blowing his whistle. '
        '"Occupancy by more than 100 persons is unlawful and hazardous!" he shouts.',
        CR,
    )
```

> **ZilPych（中間言語バイナリー化）を見据えた重要な制約**：  
> Z-machine は **16 ビット符号付き整数（`-32768` 〜 `32767`）** のみを扱います。浮動小数点数（`7.5` や `/` の結果）は使わず、常に整数演算（`//`, `%`）と 16 ビット範囲内に収まる値を使ってください。

## 7.2 グローバル変数と定数 (Globals and Constants)

ゲームの進行状態は `ZG` のグローバル変数に保存します。ZilPy では、すべてのグローバル変数と定数の宣言を **`ZilGlobal.py`** にまとめて記述します（`lambda:` による遅延評価のため、宣言順序に依存しません）。

```python
# ZilGlobal.py
from ZilRuntime import *

# 状態を持つグローバル変数 (セーブ対象: ZIL の <GLOBAL ...>)
ZG.state._declare('SECRET_PASSAGE_OPENED', lambda: False)
ZG.state._declare('SLEEPY', lambda: True)
ZG.state._declare('FUSE_COUNTER', lambda: 0)
ZG.state._declare('NUMBER_OF_MATCHES', lambda: 5)
ZG.state._declare('HERE', lambda: False)

# 定数 (不変値: ZIL の <CONSTANT ...>)
ZG.const._declare('M_BEG', lambda: 1)
ZG.const._declare('M_ENTER', lambda: 2)
ZG.const._declare('M_LOOK', lambda: 3)
ZG.const._declare('M_END', lambda: 6)
```

ルーチン内からの読み書きは通常の属性アクセスで行います。

```python
ZG.PIZZAS_EATEN = ZG.PIZZAS_EATEN + 1
ZG.HERE = ZG.FRONT_PORCH
```

また、式の中で代入とその値の両方が必要な場合（ZIL の `<COND (<SETG P-WON <PARSER>> ...)>` に相当）は、`ZG._set('P_WON', ZG.PARSER())` を使用します。

> **Z-machine の制限**：Python ランタイム上ではグローバル変数の数に上限はありませんが、ZilPych で Z-machine バイナリーへコンパイルする場合は **グローバル変数は最大 240 個まで** というハードウェア仕様の制約があります。

## 7.3 包含システム (The Containment System)

ZilPy のオブジェクトは親子関係（ツリー構造）で配置を管理します。

- `LOC(obj)`：オブジェクトの親（現在の場所）を返します。どこにもなければ `False`（内部的には `None`）です。
- `IN_p(obj, parent)`：`obj` の直接の親が `parent` であれば `True` を返します。
- `MOVE(obj, dest)`：`obj` を `dest` の中へ移動します。
- `REMOVE(obj)`：`obj` を世界から取り除きます（`LOC` がなしになります）。

```python
if LOC(ZG.HORSE) in (ZG.STABLE, ZG.BARN, ZG.LARRYS_BEDROOM):
    ...

ZG.GLOWING_ROOM = LOC(ZG.LEAKY_NUCLEAR_WASTE_DRUM)

if IN_p(ZG.PICKLE, ZG.BARREL):
    ...

MOVE(ZG.HORSE, ZG.STABLE)
REMOVE(ZG.HORSE)
MOVE(ZG.GLUE, ZG.OUTPUT_HOPPER)
```

## 7.4 グローバルオブジェクトとローカルグローバル (Global Objects and Local-Globals)

グローバル「変数」とは別物です。ゲーム世界のどこからでも（あるいは特定の複数の部屋から）プレイヤーが言及できるオブジェクトを定義するための仕組みです。

- **グローバルオブジェクト (`'LOC': ZG.GLOBAL_OBJECTS`)**  
  空、地面、手など、どの部屋にいても参照可能なオブジェクト。
- **ローカルグローバル (`'LOC': ZG.LOCAL_GLOBALS`)**  
  2つの部屋の境界にあるドアや、複数の部屋から見える川岸など、一部の部屋からのみ参照可能なオブジェクト。

```python
ZG.world.declare_object('RIVER_BANK', 'RIVER-BANK', lambda: {
    'LOC': ZG.LOCAL_GLOBALS,
    'SYNONYM': 'BANK',
    'ADJECTIVE': 'RIVER',
    'DESC': 'river bank',
})
```

ローカルグローバルを特定の部屋で見えるようにするには、その部屋の定義に `'GLOBAL'` プロパティを追加します。

```python
'GLOBAL': (ZG.RIVER_BANK, ZG.WATER),
```

> **注意点**：グローバル／ローカルグローバルは実体が1つしか存在しないため、コンテナや状態が場所ごとに異なるスイッチなどには使えません（1か所で開けると全箇所で開いてしまいます）。

## 7.5 `TELL` の全能性 (The Omnipotence of TELL)

プレイヤーへのテキスト出力は、ほぼすべて **`TELL(...)`** を使って行います。`TELL` は任意の個数の引数を取り、文字列・値・書式指定子 (`TellToken`) を左から順に出力して最後に `True` を返します。

```python
# 単純な文字列と改行
TELL('This is just a plain old string.', CR)

# グローバル変数に格納された文字列
TELL(ZG.CANT_SEE_ANY, 'rainbow here.', CR)

# 文字列を返すルーチン
@ZG.routine('PICK-STRING')
def PICK_STRING(OBJ_l):
    if OBJ_l == ZG.DRAGON:
        return 'arty'
    elif OBJ_l == ZG.FOX:
        return 'sly'
    else:
        return 'hungry'

TELL('The animal looks very ', ZG.PICK_STRING(ZG.PRSO), '.', CR)
```

### 主な `TELL` 書式指定子 (Tell Tokens)

| 指定子 | 意味 | 例 | 出力例 |
|---|---|---|---|
| `CR` | 改行 (`CRLF()`) | `TELL('Hello.', CR)` | `Hello.\n` |
| `D` (`DESC`, `OBJ`, `O`) | 直後のオブジェクトの `DESC` を出力 | `TELL('The ', D, ZG.PRSO, '.', CR)` | `The brass lantern.` |
| `A` (`AN`) | 不定冠詞 (`a` / `an`) 付きで `DESC` を出力 | `TELL('It looks like ', A, ZG.PRSO, '.', CR)` | `It looks like an apple.` |
| `N` (`NUM`) | 直後の整数を 10 進数で出力 | `TELL('Dial: ', N, ZG.DIAL_SETTING, '.', CR)` | `Dial: 94.` |
| `C` (`CHR`, `CHAR`) | 文字コード（または1文字）を出力 | `TELL(C, 65, CR)` | `A\n` |

※ 作品によっては、独自の `TELL` 書式（定冠詞 `T` で `NARTICLEBIT` を考慮するなど）をゲーム側のルーチンや書式トークンとして拡張しています。また、改行だけを出力したい場合は `CRLF()` も使えます。ほとんどの応答の末尾には `CR` を付け、次のプロンプト `>` が同じ行にくっつかないようにします。

## 7.6 車両 (Vehicles)

通常、プレイヤー（`ZG.PLAYER`）の `LOC` は部屋ですが、ボート・気球・椅子・ベッドなど「中に入る／上に乗ることができるオブジェクト」の中へ移動する場合があります。これらを **車両 (vehicles)** と呼びます。

オブジェクトを車両にするには、`'FLAGS'` に `'VEHBIT'` を立て、あわせて `'CONTBIT'`, `'OPENBIT'`, `'SEARCHBIT'` を設定します。車両に乗っている間、プレイヤーの `LOC` は車両オブジェクトになりますが、車両自体が部屋にあるため、プレイヤーは間接的にその部屋に留まりつつ、車両独自のアクションルーチンで入力をフックできるようになります。

---

# 第8章：大きな全体像 (Chapter 8: The Bigger Picture)

## 8.1 メインループ (The Main Loop)

ZilPy ゲームのメインモジュール末尾には、次の起動コードが置かれます。

```python
if __name__ == "__main__":
    ZG._link()
    ZG.GO()
```

1. **`ZG._link()`** が、遅延宣言されていた全 `OBJECT` / `ROOM` と `ZilGlobal.py` の全 `GLOBAL` / `CONSTANT` を評価・結合し、初期スナップショットを保存します。
2. **`ZG.GO()`** がオープニングテキスト、バージョン情報 (`ZG.V_VERSION()`)、初期位置 (`ZG.HERE`) の設定、`ZG.V_LOOK()`、初期割り込みのキューイングを行い、最後に **`ZG.MAIN_LOOP()`** を呼び出します。

`MAIN_LOOP` の概念的な構造は以下の通りです。

```python
@ZG.routine('MAIN-LOOP')
def MAIN_LOOP():
    while True:
        if not ZG.PARSER():
            continue
        ZG.PERFORM(ZG.PRSA, ZG.PRSO, ZG.PRSI)
        if ZG.did_time_pass():
            # 現在の部屋の M_END と CLOCKER を実行
            action = GETP(ZG.HERE, 'ACTION')
            if action:
                APPLY(action, ZG.M_END)
            ZG.CLOCKER()
```

パーサーが失敗すればターンをやり直し（`continue`）、成功すれば `ZG.PERFORM` が入力を処理し、時間経過を伴うコマンドであれば部屋の `M_END` と `ZG.CLOCKER()` が実行されます。このループは `QUIT()` 命令（`V_QUIT` や `JIGS_UP` 経由）が呼ばれるまで続きます。

## 8.2 `PERFORM` について詳しく (More About PERFORM)

実際の `ZG.PERFORM(A, O=None, I=None)` は、単純な「PRSI → PRSO → 動詞デフォルト」よりも多くのフックを順に試みます。

1. **`ZG.WINNER` のアクションルーチン**  
   通常 `ZG.WINNER` は `ZG.PLAYER` ですが、NPC に話しかけたときはその NPC が `ZG.WINNER` になります（第10章参照）。
2. **現在の部屋（`ZG.HERE`）のアクションルーチンに `ZG.M_BEG` を渡す**  
   部屋単位で特定の行動を禁止・横取りしたいときに使います。
   ```python
   @ZG.routine('TORTURE-CHAMBER-F')
   def TORTURE_CHAMBER_F(RARG):
       if (RARG == ZG.M_BEG) and ZG.PLAYER_STRAPPED and VERB_p('TAKE', 'WALK', 'LEAP', 'ATTACK'):
           return TELL("You're strapped to the wall and can't move!", CR)
       else:
           return False
   ```
3. **動詞のプリアクション (`PRE_...`)**  
   構文定義で指定された事前チェック用ルーチンです。たとえば銃を持っていないのに `SHOOT` しようとした場合、対象ごとの処理に入る前に一括で弾けます。
   ```python
   @ZG.routine('PRE-SHOOT')
   def PRE_SHOOT():
       if IN_p(ZG.GUN, ZG.PLAYER):
           return False
       else:
           return TELL("You don't have a gun!", CR)
   ```
4. **`ZG.PRSI` のアクションルーチン**（存在する場合）
5. **`ZG.PRSO` のアクションルーチン**（存在する場合。コンテナの `CONTFCN` が挟まる場合もあります）
6. **動詞のデフォルトルーチン (`V_...`)**

## 8.3 `PERFORM` の直接呼び出し (Calling PERFORM Directly)

コードの重複を避けるため、あるアクションルーチンの中から別の動詞として `ZG.PERFORM(...)` を直接呼び出すことができます。第1引数のアクションには **`SYMBOL('V?動詞名')`** を渡します。

```python
ZG.PERFORM(SYMBOL('V?LEAP'))
ZG.PERFORM(SYMBOL('V?EAT'), ZG.PIZZA)
ZG.PERFORM(SYMBOL('V?TAKE-FROM'), ZG.CANDY, ZG.BABY)
ZG.PERFORM(ZG.PRSA, ZG.ELVISH_SWORD)
ZG.PERFORM(SYMBOL('V?GIVE'), ZG.PRSI, ZG.PRSO)
```

たとえば `V_SHOOT` がすでに実装されているなら、`FIRE PISTOL AT UNCLE OTTO` を処理する `PISTOL_F` は次のように書けます。

```python
@ZG.routine('V-SHOOT')
def V_SHOOT():
    if FSET_p(ZG.PRSO, Flag('ACTORBIT')):
        TELL('An expert shot fells the ', D, ZG.PRSO)
        return ZG.JIGS_UP(
            '. The police arrive, and after a long and lurid trial, you get the chair.'
        )
    else:
        return TELL('The shot ricochets off the ', D, ZG.PRSO, ', almost hitting you.', CR)


@ZG.routine('PISTOL-F')
def PISTOL_F():
    if VERB_p('FIRE') and PRSO_p(ZG.PISTOL):
        ZG.PERFORM(SYMBOL('V?SHOOT'), ZG.PRSI)
        return True  # 非常に重要！
    else:
        return False
```

> **重要**：`ZG.PERFORM(...)` を直接呼んだあとは、ほぼ必ず **`return True`** を返してください。`PERFORM` 自体は `False` を返すことがあるため、`return True` を忘れると外側の `PERFORM` が「未処理」と勘違いし、`V_FIRE` のデフォルトメッセージまで二重に表示してしまいます。

---

# 第9章：構文ファイル (Chapter 9: The Syntax File)

## 9.1 基本的な構文 (Basic Syntax)

構文定義（通常 `gsyntax.py` にまとめます）は、パーサーに「どんな英文パターンを受け付け、どの内部アクション (`V-...`) に結びつけるか」を教える宣言です。ZilPy ランタイムの `SYNTAX`、`SYNONYM`、`BUZZ`、`DIRECTIONS` 関数を使って記述します。

```python
DIRECTIONS('NORTH', 'EAST', 'WEST', 'SOUTH', 'NE', 'NW', 'SE', 'SW', 'UP', 'DOWN', 'IN', 'OUT')
BUZZ('A', 'AN', 'THE', 'IS', 'AND', 'OF', 'THEN', 'ALL', 'ONE', 'BUT', 'EXCEPT', '.', ',')

SYNTAX('EAT', 'OBJECT', '=', 'V-EAT')
SYNTAX('SLICE', 'OBJECT', '=', 'V-CUT')
SYNTAX('INVENTORY', '=', 'V-INVENTORY')
```

`SYNTAX('SLICE', 'OBJECT', '=', 'V-CUT')` のように、入力語 (`SLICE`) と内部アクション (`V-CUT` → `VERB_p('CUT')`) は異なっていても構いません。

## 9.2 構文における前置詞 (Prepositions in Syntax)

前置詞はそのまま文字列として間に挟みます。

```python
SYNTAX('LOOK', 'THROUGH', 'OBJECT', '=', 'V-LOOK-INSIDE')
SYNTAX('LOOK', 'UNDER', 'OBJECT', '=', 'V-LOOK-UNDER')
SYNTAX('WALK', 'THROUGH', 'OBJECT', '=', 'V-WALK-THROUGH')
```

## 9.3 間接目的語を伴う構文 (Syntax with Indirect Objects)

`OBJECT` を2つ置くと、1つ目が `ZG.PRSO`、2つ目が `ZG.PRSI` になります。

```python
SYNTAX('GIVE', 'OBJECT', 'TO', 'OBJECT', '=', 'V-GIVE')

# 同じ動詞の構文ファミリー（単純なものから複雑なものへ）
SYNTAX('GET', 'OBJECT', '=', 'V-TAKE')
SYNTAX('GET', 'IN', 'OBJECT', '=', 'V-ENTER')
SYNTAX('GET', 'OUT', 'OBJECT', '=', 'V-EXIT')
SYNTAX('GET', 'OBJECT', 'WITH', 'OBJECT', '=', 'V-TAKE-WITH')
```

## 9.4 プリアクション (Pre-actions)

`'='` の後ろに `'V-...'` に続けて `'PRE-...'` を指定します。

```python
SYNTAX('SHOOT', 'OBJECT', '=', 'V-SHOOT', 'PRE-SHOOT')
```

同じ内部アクション (`V-SHOOT`) を持つ複数の構文には、同じプリアクション (`PRE-SHOOT`) を一貫して指定してください。

## 9.5 `FIND` 機能 (The FIND Feature)

`OBJECT` の直後に `('FIND', 'フラグ名')` タプルを置くと、プレイヤーが目的語を省略した際に、パーサーがそのフラグを持つ唯一のオブジェクトを自動補完（GWIM: Get What I Mean）してくれます。

```python
SYNTAX('TAKE', 'OBJECT', ('FIND', 'TAKEBIT'), '=', 'V-TAKE')
SYNTAX(
    'ATTACK', 'OBJECT', ('FIND', 'ACTORBIT'), ('ON-GROUND', 'IN-ROOM'),
    'WITH', 'OBJECT', ('FIND', 'WEAPONBIT'), ('HELD', 'CARRIED', 'HAVE'),
    '=', 'V-ATTACK',
)
```

また、`LOOK UP` のように「動詞＋前置詞のみ」で目的語を省略させたい場合、Infocom 伝統の `ROOMSBIT`（または `KLUDGEBIT`）テクニックが使えます。

```python
SYNTAX('LOOK', 'UP', 'OBJECT', ('FIND', 'ROOMSBIT'), '=', 'V-LOOK-UP')

@ZG.routine('V-LOOK-UP')
def V_LOOK_UP():
    if PRSO_p(ZG.ROOMS):
        return TELL('You stare up at the sky until you get a stiff neck.', CR)
    else:
        return TELL("You can't look up ", A, ZG.PRSO, '!', CR)
```

## 9.6 構文トークン (Syntax Tokens)

`OBJECT` の直後には、探索範囲や所有条件を指定するトークンのタプルを置けます。

```python
SYNTAX('GIVE', 'OBJECT', ('HAVE',), 'TO', 'OBJECT', ('ON-GROUND', 'IN-ROOM'), '=', 'V-GIVE')
```

- `'HAVE'`：プレイヤーが所持していなければならない。
- `'TAKE'`：持っていなければ暗黙的に取得 (`implicit take`) を試みる。
- `'MANY'`：`TAKE ALL` や `EXAMINE SALT AND PEPPER` のように複数オブジェクトを許可。
- `'EVERYWHERE'`：現在の部屋にないオブジェクトも参照可能。
- `'ON-GROUND'`, `'IN-ROOM'`, `'HELD'`, `'CARRIED'`：探索スコープの細かな指定。

## 9.7 類義語宣言 (Synonyms)

同じ意味の単語をまとめるには `SYNONYM(...)`（または品詞別の `VERB_SYNONYM` / `PREP_SYNONYM` / `ADJ_SYNONYM` / `DIR_SYNONYM`）を使います。

```python
SYNONYM('NORTH', 'N')
SYNONYM('INVENTORY', 'I')
SYNONYM('ATTACK', 'FIGHT', 'HURT', 'INJURE', 'HIT')
PREP_SYNONYM('UNDER', 'BENEATH', 'BELOW')
ADJ_SYNONYM('LARGE', 'BIG', 'GREAT', 'HUGE')
```

## 9.8 "Switch" 構文 ("Switch" Syntax)

`GIVE RAZOR TO DUCK` と `GIVE DUCK RAZOR` のように目的語の順序が逆になる構文は、`V-SGIVE` で入れ替えて `ZG.PERFORM` に転送します。

```python
SYNTAX('GIVE', 'OBJECT', 'TO', 'OBJECT', '=', 'V-GIVE')
SYNTAX('GIVE', 'OBJECT', 'OBJECT', '=', 'V-SGIVE')

@ZG.routine('V-SGIVE')
def V_SGIVE():
    ZG.PERFORM(SYMBOL('V?GIVE'), ZG.PRSI, ZG.PRSO)
    return True
```

---

# 第10章：アクター (Chapter 10: Actors)

## 10.1 アクターの定義 (Defining Actors)

ゲーム内に登場する NPC（泥棒、バクスター氏、フロイドなど）を **アクター (actors)** と呼びます。通常のオブジェクトと同様に `ZG.world.declare_object` で定義し、`'FLAGS'` に `'ACTORBIT'`（後期作品では `'PERSONBIT'`）を立てます。持ち物を見せる場合は `'OPENBIT'`, `'CONTBIT'`, `'SEARCHBIT'` も併せて付けます。

## 10.2 アクターへの話しかけ (Talking to Actors)

プレイヤーが `>SERGEANT DUFFY, PUT THE HANDCUFFS ON MOE` のように話しかけると、パーサーはまず `TELL DUFFY` を処理して `ZG.WINNER` を `ZG.DUFFY` に切り替え、続いて `PUT-ON HANDCUFFS MOE` を実行します。このとき `DUFFY_F` には引数 `ZG.M_WINNER`（または `ZG.WINNER == ZG.DUFFY`）が渡されます。

```python
@ZG.routine('DUFFY-F')
def DUFFY_F(ARG=None):
    if ARG == ZG.M_WINNER:
        if VERB_p('PUT-ON') and PRSO_p(ZG.HANDCUFFS):
            return TELL('Sgt. Duffy arrests the ', D, ZG.PRSI, '.', CR)
        elif VERB_p('ANALYZE'):
            REMOVE(ZG.DUFFY)
            ZG.QUEUE(ZG.I_DUFFY_RETURNS, 20)
            return TELL('Duffy exits, saying "I\'ll have to take this to the lab."', CR)
        else:
            # 包括的 (catch-all) な節：一般の動詞ルーチンへ漏れるのを防ぐ
            return TELL('"Sorry, detective. My expertise extends only to police work."', CR)
    else:
        return False
```

最後の `else:`（catch-all）を書き忘れると、`DUFFY, HIT MRS. ROBNER` が「プレイヤー自身がロブナー夫人を叩いた」として処理されてしまうため、必ず用意してください。

---

# 第11章：記述子 (Chapter 11: The Describers)

## 11.1 定義と `LOOK` の流れ

現在の部屋とそこにある可視オブジェクトを文章で描写するルーチン群を **記述子 (describers)** と呼びます。プレイヤーが `LOOK` を入力したり、`ZG.GOTO(room)` で移動したとき、主に次の2つが呼ばれます。

1. **`ZG.DESCRIBE_ROOM()`**（部屋の名前と説明文）
2. **`ZG.DESCRIBE_OBJECTS()`**（部屋にあるオブジェクトとコンテナの中身）

## 11.2 `DESCRIBE_ROOM`

1. 部屋が暗ければ「暗すぎて何も見えない」と出力して終了します。
2. 明るければ部屋の `'DESC'`（タイトル）を出力します。
3. 初訪問（`'TOUCHBIT'` がない）、`VERBOSE` モード、または明示的な `LOOK` の場合、部屋に `'LDESC'` があればそれを出力し、なければ部屋の `'ACTION'` ルーチンを `ZG.M_LOOK` 付きで呼び出します。

## 11.3 `DESCRIBE_OBJECTS`

部屋の中の可視オブジェクトは、次の優先順で描写されます。

1. **`'DESCFCN'`**（動的描写ルーチン）または **`'FDESC'`**（未接触時の初回描写、`'TOUCHBIT'` が立つまで有効）
2. **`'LDESC'`**（床にあるときの描写）
3. デフォルト描写（`'DESC'` を使った `"There is a ... here."`）

持ち運べないオブジェクトは `'TOUCHBIT'` が立たないため、`'FDESC'` ではなく `'LDESC'` を使います。

## 11.4 `DESCFCN` の書き方

状況によって描写が変化するオブジェクトには `'DESCFCN': ZG.HORN_DESC_F` を指定します。記述子はまず「このルーチンで描写するか？」を `ZG.M_OBJDESC_p` で問い合わせ、次に実際の描写のために `ZG.M_OBJDESC` で呼び出します（作品によっては `M_OBJDESC` のみの1回呼び出しもあります）。

```python
@ZG.routine('HORN-DESC-F')
def HORN_DESC_F(ARG):
    if ARG == ZG.M_OBJDESC_p:
        if ZG.HORN_MOUNTED:
            return True   # この DESCFCN で描写する
        else:
            return False  # 通常の描写に任せる
    elif ZG.HORN_MOUNTED:
        TELL('  A brass bike horn is mounted on the bicycle handlebars.')
        if ZG.HERE == ZG.MAGIC_BIKEPATH:
            TELL(' The horn is glowing with a gentle yellow light.')
        return CRLF()
    else:
        return False
```

## 11.5 便利だが危険なフラグ `NDESCBIT`

部屋の `'LDESC'` や `M_LOOK` の文章中ですでに言及済みのオブジェクト（例：壁に埋め込まれた水飲み場）には `'NDESCBIT'` を立て、`"You can see a water fountain here."` と二重に表示されるのを防ぎます。ただし、**拾えるオブジェクトに `'NDESCBIT'` を付けた場合は、拾われたタイミングで必ず `FCLEAR(obj, Flag('NDESCBIT'))` してください**（忘れると別の部屋に落としたとき見えなくなってしまいます）。

---

# 第12章：学びたくないが、学ぶ必要がある複雑なこと (Chapter 12: Complicated Stuff)

## 12.1 ループ (Loops)

ZIL の `<REPEAT () ...>`・`<RETURN>`・`<AGAIN>` は、ZilPy では Python の **`while True:`**・**`break`**・**`continue`** に対応します。

```python
CNT = 0
while True:
    TELL('Ha')
    CNT = CNT + 1
    if CNT == 5:
        TELL('!')
        break
    else:
        TELL(' ')
```

コンテナの中身をすべて走査するには、`FIRST_p(container)`（最初の子）と `NEXT_p(obj)`（次の兄弟）を使います。**`MOVE` すると兄弟リンクが切れるため、移動する前に必ず `N = NEXT_p(X)` を退避しておく** のが鉄則です。

```python
@ZG.routine('EMPTY-CONTAINER')
def EMPTY_CONTAINER(OBJ_l):
    X = FIRST_p(OBJ_l)
    while True:
        if X:
            N = NEXT_p(X)
            MOVE(X, ZG.HERE)
            X = N
        else:
            break
    return TELL('You completely emptied the ', D, OBJ_l, '.', CR)
```

## 12.2 プロパティ操作 (Property Manipulation)

部屋やオブジェクトのプロパティは、実行時に **`GETP(obj, prop)`** で読み取り、**`PUTP(obj, prop, value)`** で書き換えることができます。ZilPy ではプロパティ名（ZIL の `,P?SIZE` 等）を **文字列 `'SIZE'`** で指定します。

```python
if GETP(ZG.HERE, 'DOWN'):
    TELL('A stair leads to a deeper part of the maze.', CR)

FODDER_SIZE = GETP(ZG.PRSO, 'SIZE')
if FODDER_SIZE > 10:
    TELL('The ', D, ZG.PRSO, " doesn't fit into the cannon.", CR)
else:
    MOVE(ZG.PRSO, ZG.CANNON)
    TELL('The ', D, ZG.PRSO, " falls into the cannon's barrel.", CR)

# プロパティの書き換え
PUTP(ZG.OMARS_TENT, 'LDESC', 'This once-fine tent is now ruined.')
PUTP(ZG.PRSO, 'SIZE', 1)
PUTP(ZG.PROTAGONIST, 'ACTION', ZG.HYPNO_CASE_F)
```

## 12.3 テーブル (Tables)

複数の値を並べて保持するデータ構造が **テーブル (`Table`)** です。Python の `list` ではなくランタイムのテーブル関数を使うことで、Z-machine 互換のバイト／ワード配置や `REST` によるオフセット参照がそのまま動き、ZilPych によるバイナリー化にも対応できます。

```python
# ZilGlobal.py での宣言
ZG.const._declare('MAZE_TABLE', lambda: TABLE(12, 18, 24, 0, 0, 0))
ZG.const._declare('HINTS_LIST', lambda: LTABLE('Hint 1', 'Hint 2', 'Hint 3'))
ZG.state._declare('C_TABLE', lambda: ITABLE('NONE', 180))
```

| 宣言関数 | 意味 |
|---|---|
| `TABLE(...)` | ワード（2バイト）単位の可変テーブル。要素番号は 0 始まり |
| `PTABLE(...)` | 読み取り専用の純粋（Pure）テーブル |
| `LTABLE(...)` | 先頭要素（インデックス 0）に要素数を自動格納するテーブル |
| `PLTABLE(...)` | `PTABLE` と `LTABLE` の両方の性質を持つテーブル |
| `ITABLE(...)` | 指定サイズで初期化したテーブル（入力バッファや割り込みテーブル用） |
| `TBYTE(v)` | テーブル内の1要素だけを 1 バイトとして格納するラッパー（ZIL の `#BYTE`） |

テーブルの読み書きとポインタ移動：

```python
val = GET(ZG.MAZE_TABLE, 0)          # ワード読み取り (12)
PUT(ZG.MAZE_TABLE, 3, 99)            # ワード書き込み
b   = GETB(ZG.P_INBUF, 1)            # バイト読み取り
PUTB(ZG.P_INBUF, 1, 65)              # バイト書き込み
sub = REST(ZG.C_TABLE, 6)            # 先頭を 6 バイト進めたビュー
if INTBL_p(ZG.HERE, ZG.MY_ROOMS, 5): # 先頭 5 ワード内に含まれるか
    ...
```

## 12.4 名前変換規則と Python サブセットの注意点

既存の ZIL コードを ZilPy に変換・移植するとき、あるいは新規に ZilPy コードを書くときは、次の規則を押さえておくとスムーズです。

1. **識別子の変換規則**
   - ハイフン `-` → アンダースコア `_`（`LIVING-ROOM` → `LIVING_ROOM`）
   - 末尾の `?` → `_p`（`FSET?` → `FSET_p`, `VERB?` → `VERB_p`）
   - 先頭の数字 → `_` を付与（`1dungeon.zil` → `_1dungeon.py`）
   - Python 予約語との衝突 → 末尾に `_`（`in` → `in_` 等）
   - ランタイム公開名と衝突するローカル変数 → 末尾に `_l`（`LOC` → `LOC_l`, `OBJ` → `OBJ_l`）
2. **共通マクロのランタイム化**  
   Infocom 作品で広く使われる 11 個の共通マクロ（`VERB_p`, `PRSO_p`, `PRSI_p`, `ROOM_p`, `BSET`, `BCLEAR`, `BSET_p`, `OPENABLE_p`, `FLAMING_p`, `ABS`, `ENABLE`）は `ZilRuntime` に組み込み関数として用意されています（`RFATAL` は `return 2`）。
3. **ZilPych 互換のための Python サブセット原則**
   - 状態はすべて `ZG`（グローバル）と `ZObject`（プロパティ・フラグ・親子関係）と `Table` に置く。
   - ユーザー定義クラス、ジェネレータ、`try/except` による制御フロー、浮動小数点、外部 Python パッケージに依存しない。
   - すべてのルーチンに `@ZG.routine('...')` を付け、明示的に `return` で真偽や値を返す。

---

# 第13章：画面制御・グラフィックスとサウンド (Chapter 13: Screen, Graphics, and Sound)

Z-machine バージョン 3 以降の画面制御・テキスト装飾・効果音に対応する命令も、ZilPy ランタイム関数として用意されています。

```python
SPLIT(1)            # 上部ウィンドウを 1 行に分割
SCREEN(1)           # 上部ウィンドウへ出力先を切り替え
CURSET(1, 1)        # カーソルを (Y=1, X=1) へ移動
HLIGHT(2)           # 太字・反転などのハイライト指定
CLEAR(-1)           # 画面クリア
SCREEN(0)           # メインウィンドウへ戻す
SOUND(1)            # 効果音再生
```

- **Python ランタイム (`ZilRuntime.py`) 上での挙動**：標準入出力（テキスト端末・MCP）向けに設計されているため、上部ウィンドウへの出力や `SOUND`、`HLIGHT` などは安全にノーオペレーション（または簡易処理）として扱われ、ゲームロジックが止まらず動作します。
- **ZilPych によるバイナリー化後の挙動**：Z-machine 中間言語バイナリーへコンパイルすれば、対応する Z-machine インタプリタ上でステータスライン分割・カーソル制御・ハイライト・効果音がそのまま機能します。

---

# 第14章：ZilPy ファイルの整理 (Chapter 14: Organizing Your ZilPy Files)

## 14.1 モジュール分割と取り込み

ZIL の `<INSERT-FILE "GMACROS">` は、ZilPy では Python の `from gmacros import *` に対応します。1つのファイルにすべてを書くこともできますが、役割ごとにモジュールを分けるのが定石です。

メインファイル（例：`mygame.py`）の構成例：

```python
from ZilRuntime import *
import ZilGlobal  # 全モジュールの GLOBAL / CONSTANT を登録

VERSION('ZIP')
PROPDEF('SIZE', 5)
PROPDEF('CAPACITY', 0)
PROPDEF('VALUE', 0)

from gsyntax import *
from dungeon import *
from gglobals import *
from gclock import *
from gmain import *
from gparser import *
from gverbs import *
from actions import *

if __name__ == "__main__":
    ZG._link()
    ZG.GO()
```

## 14.2 ランタイムと自動生成ファイル

1つの ZilPy ゲームディレクトリは、以下のファイル群で構成されます。

| ファイル / フォルダ | 役割 |
|---|---|
| `ZilRuntime.py` + `zilrt/` | Python 実行用ランタイム（オブジェクト・テーブル・辞書・IO・セーブ等） |
| `ZilGlobal.py` | 全モジュールの `ZG.state._declare` / `ZG.const._declare` を集約したファイル |
| `zilmap.json` | （`ZilPy.py` 変換時）生成名と元 ZIL のファイル・行番号の対応表 |
| `gsyntax.py`, `gparser.py`, `gverbs.py`, `gclock.py`, `gmain.py`, `gglobals.py` | **サブストレート (Substrate)**：パーサー・時計・基本動詞・共通オブジェクト群 |
| `dungeon.py`, `actions.py`（等） | **ゲーム固有ファイル**：あなたの部屋・オブジェクト・パズル・物語 |

ゲーム固有ファイルは、『Planetfall』のように **地理（エリア別）**、『Deadline』のように **人・場所・物（People / Places / Things）**、あるいは **シーン別** に分割すると見通しがよくなります。

---

# 第15章：ゲームの実行・トランスコンパイル・バイナリー化 (Chapter 15: Running, Transpiling, and Compiling)

原本の『Learning ZIL』では未執筆だった第15章ですが、ZilPy エコシステムでは **「Python で即座に動かしてデバッグし、必要なら ZIL からの変換や ZilPych でのバイナリー化まで一貫して行える」** のが最大の強みです。

## 15.1 Python として直接実行する

出力先（または作成したゲームディレクトリ）に移動して `python` で起動するだけです。外部パッケージは不要です。

```powershell
cd out\zork1
python zork1.py
```

- ゲーム内で `save` / `restore` を使うと、カレントディレクトリに `<ゲーム名>.sav` が保存・復元されます。
- **`ZilMcp.py`** を使うと、変換・作成した ZilPy ゲームをそのまま MCP サーバー（JSON-RPC 2.0）として公開し、AI エージェントからテストプレイや自動攻略検証を行うこともできます。
  ```powershell
  python ZilMcp.py out/zork1
  ```

## 15.2 既存の ZIL ソースから ZilPy へトランスコンパイルする

既存の ZIL 作品（例：MIT ライセンスの『Zork I』）を ZilPy（Python）コードへ変換するには `ZilPy.py` を実行します。

```powershell
# Python (ZilPy) へ変換
python ZilPy.py -d out\zork1 zork1\zork1.zil

# Lua 5.1 互換コードへ変換することも可能
python ZilPy.py --target lua -d lua\zork1 zork1\zork1.zil
```

主なオプション：
- `--zil-source`：各ルーチンの直前に元の ZIL ソースをコメントとして埋め込む。
- `--macro-report FILE` / `--name-report FILE`：マクロの扱いと名前解決のレポートを出力する。
- `--no-macro-functions`：すべてのマクロを関数化せずその場で展開する。

## 15.3 ZilPych (`../zilpych_develop`) で中間言語バイナリー化する

ZilPy（Python サブセット＋ランタイム関数）で書いたゲームは、Python 上でインタラクティブに動作確認・デバッグしたあと、**ZilPych (`../zilpych_develop`)** によって **Z-machine などの中間言語バイナリー** へコンパイルすることができます。

```text
[ZIL ソース]  --(ZilPy.py)-->  [ZilPy ソース (Python サブセット + 関数)]
                                      │
                   ┌──────────────────┴──────────────────┐
                   ▼                                     ▼
        [Python 3 + ZilRuntime]             [ZilPych (../zilpych_develop)]
          直接実行・デバッグ・MCP                  中間言語バイナリー生成
                                             (Z-machine ストーリーファイル等)
```

開発サイクルのおすすめ手順：
1. 既存のバニラシェル（`gsyntax.py`, `gparser.py`, `gverbs.py`, `gclock.py`, `gmain.py` 等）をベースに、自分の部屋・オブジェクト・アクションルーチンを ZilPy サブセットで書く。
2. `python mygame.py` や `ZilMcp.py` で即座に実行し、Python のトレースバックやテストスクリプトを活用して素早くデバッグする。
3. 仕様が固まったら、ZilPych (`../zilpych_develop`) にかけて中間言語バイナリーへコンパイルし、各種インタプリタで配布・実行する。

### 最終演習 (FINAL EXERCISE)

ここまで学んだ内容を使い、約 5 つの部屋、約 5 つのオブジェクト、少なくとも 1 つの割り込みイベント（`QUEUE` + `I_...`）、そして 1 つ以上の条件付き出口または関数出口を備えたミニゲームを ZilPy で実装してみましょう。`python` で直接プレイして通しテストができたら、立派な ZilPy 実装者（Imp）への第一歩です！

---

# 付録 A：プロパティ一覧 (Appendix A: Properties)

`ZG.world.declare_object` の辞書キーとして定義し、`GETP(obj, '名前')` / `PUTP(obj, '名前', 値)` で読み書きします（Z-machine の仕様上、カスタムプロパティを含め上限は最大 64 個程度です）。

- **`'NORTH'`, `'SOUTH'`, `'EAST'`, `'WEST'`, `'NE'`, `'SE'`, `'NW'`, `'SW'`, `'UP'`, `'DOWN'`, `'IN'`, `'OUT'`**：部屋の出口プロパティ。`('TO', ...)`, `('PER', ...)`, 文字列 (NEXIT) などを指定。
- **`'SYNONYM'`**：オブジェクトを指す名詞（文字列またはタプル）。
- **`'ADJECTIVE'`**：オブジェクトを修飾する形容詞（文字列またはタプル）。
- **`'ACTION'`**：部屋またはオブジェクトのアクションルーチン（例：`ZG.LANTERN_F`）。
- **`'DESCFCN'`**：オブジェクトの動的描写ルーチン。
- **`'CONTFCN'`**：コンテナの特殊フック（通常は使わない）。
- **`'GENERIC'`**：曖昧な名詞を解決するルーチン。
- **`'DESC'`**：短い名前（部屋タイトル、動詞デフォルトでの表示名）。
- **`'SDESC'`**：動的に書き換え可能な `DESC` 用プロパティ。
- **`'LDESC'`**：部屋なら不変の説明文、オブジェクトなら床に置かれたときの説明文。
- **`'FDESC'`**：オブジェクトが最初に拾われる（`TOUCHBIT` が立つ）前の初回説明文。
- **`'LOC'`**：初期配置の親オブジェクト（部屋は `ZG.ROOMS`、グローバルは `ZG.GLOBAL_OBJECTS` / `ZG.LOCAL_GLOBALS`）。
- **`'SIZE'`**：オブジェクトの大きさ・重さ（デフォルトは通常 5）。
- **`'CAPACITY'`**：コンテナの収容量。
- **`'VALUE'` / `'TVALUE'`**：取得時・配置時・入室時のスコア値。
- **`'GLOBAL'`**：部屋で参照可能なローカルグローバルオブジェクトのタプル。
- **`'TEXT'`**：`READ` したときに表示される文字列。
- **`'PSEUDO'` / `'THINGS'`**：簡易反応用の擬似オブジェクト定義。
- **`'FLAGS'`**：初期状態で立っているフラグ（文字列またはタプル）。

---

# 付録 B：フラグ一覧 (Appendix B: Flags)

初期状態は `'FLAGS'` に指定し、実行時は `FSET(obj, Flag('...'))`、`FCLEAR(obj, Flag('...'))`、`FSET_p(obj, Flag('...'))` で操作します（Z-machine v3 では最大 32 個、v4 以降では最大 48 個）。

| フラグ | 意味 |
|---|---|
| `TAKEBIT` | プレイヤーが拾って運べる |
| `TRYTAKEBIT` | 暗黙の取得時にアクションルーチンを通す |
| `CONTBIT` | 中に物を入れられるコンテナ |
| `DOORBIT` | ドア（開閉の対象） |
| `OPENBIT` | ドアやコンテナが開いている |
| `SURFACEBIT` | 机や棚などの表面（通常 `CONTBIT`・`OPENBIT` と併用） |
| `LOCKEDBIT` | 鍵がかかっている |
| `WEARBIT` / `WORNBIT` | 着用可能 / 現在着用中 |
| `READBIT` | `READ` 可能 |
| `LIGHTBIT` | 点灯・消灯が可能 |
| `ONBIT` | 部屋が明るい / オブジェクトが発光・稼働中 |
| `FLAMEBIT` / `BURNBIT` | 火種である / 可燃物である |
| `TRANSBIT` | 透明で、閉じていても中身が見える |
| `NDESCBIT` | 記述子による自動リスト表示をスキップする |
| `INVISIBLE` | パーサーから見えない |
| `TOUCHBIT` | 部屋を訪問済み / オブジェクトを一度動かした |
| `SEARCHBIT` | コンテナ内部を深く探索対象にする |
| `VEHBIT` | プレイヤーが入れる車両（椅子・ボート等） |
| `ACTORBIT` / `PERSONBIT` | 会話や行動の対象となる NPC アクター |
| `RLANDBIT` | 陸上の部屋 |
| `OUTSIDEBIT` / `RAIRBIT` | 屋外の部屋 / 空中の部屋 |
| `ROOMSBIT` / `KLUDGEBIT` | 構文定義で目的語省略時に `ZG.ROOMS` を補う |
| `NALLBIT` | `TAKE ALL` の対象から除外する |

---

# 付録 C：共通ゲームルーチン一覧 (Appendix C: Common Game Routines)

サブストレート（`gverbs.py`, `gclock.py`, `gparser.py` 等）に定義され、`ZG.ルーチン名(...)` で呼び出される代表的なルーチンです。

- **`ZG.GOTO(room)`**：プレイヤーを指定の部屋へ強制移動し、`M_ENTER` と記述子を実行する。
- **`ZG.DO_WALK(direction)`**：指定方向への移動を試みる（ロックされたドア等の判定が働く）。
- **`ZG.JIGS_UP(msg)`**：死亡メッセージを表示してプレイヤーを死亡させる。
- **`ZG.THIS_IS_IT(obj)`**：代名詞 `it` の参照先 (`ZG.P_IT_OBJECT`) を `obj` に設定する。
- **`ZG.QUEUE(rtn, ticks)` / `ZG.DEQUEUE(rtn)`**：割り込みルーチンの予約・解除。
- **`ZG.PICK_ONE(table)`**：テーブルからランダムに1要素を選ぶ。
- **`ZG.ROB(src, dst)`**：オブジェクトの中身をすべて移動・空にする。
- **`ZG.WEIGHT(obj)`**：オブジェクトとその中身の総重量を再帰計算する。
- **`ZG.VISIBLE_p(obj)` / `ZG.ACCESSIBLE_p(obj)` / `ZG.HELD_p(obj)`**：可視性・到達可能性・所持判定。
- **`ZG.META_LOC(obj)`**：オブジェクトが最終的にどの部屋にあるかを再帰探索して返す。
- **`ZG.GLOBAL_IN_p(obj, room)`**：`obj` が `room` のローカルグローバルに含まれているか判定する。
- **`ZG.PERFORM(action, prso=None, prsi=None)`**：アクションのディスパッチを実行する。

---

# 付録 D：ZilPy ランタイム命令・組み込み関数リファレンス (Appendix D: ZilPy Runtime Reference)

`from ZilRuntime import *` で提供される主要なランタイム関数と、対応する ZIL 命令・構文の対照表です。

### オブジェクト・フラグ・プロパティ操作

| ZilPy 関数 | ZIL 原典 | 説明 |
|---|---|---|
| `MOVE(obj, dest)` | `<MOVE .OBJ .DEST>` | オブジェクトを `dest` へ移動 |
| `REMOVE(obj)` | `<REMOVE .OBJ>` | オブジェクトを世界から除去（`LOC` をなしにする） |
| `LOC(obj)` | `<LOC .OBJ>` | 現在の親オブジェクトを返す |
| `FIRST_p(obj)` | `<FIRST? .OBJ>` | 最初の子オブジェクトを返す（なければ `False`） |
| `NEXT_p(obj)` | `<NEXT? .OBJ>` | 次の兄弟オブジェクトを返す（なければ `False`） |
| `IN_p(obj, parent)` | `<IN? .OBJ .PARENT>` | `obj` の親が `parent` なら `True` |
| `FSET(obj, Flag('...'))` | `<FSET .OBJ ,BIT>` | フラグを立てる |
| `FCLEAR(obj, Flag('...'))` | `<FCLEAR .OBJ ,BIT>` | フラグを消す |
| `FSET_p(obj, Flag('...'))` | `<FSET? .OBJ ,BIT>` | フラグが立っていれば `True` |
| `GETP(obj, 'PROP')` | `<GETP .OBJ ,P?PROP>` | プロパティの値を取得 |
| `PUTP(obj, 'PROP', val)` | `<PUTP .OBJ ,P?PROP .VAL>` | プロパティの値を変更 |
| `GETPT(obj, 'PROP')` / `PTSIZE(tbl)` | `<GETPT ...>` / `<PTSIZE ...>` | プロパティテーブルの取得とバイト長取得 |
| `NEXTP(obj, 'PROP')` | `<NEXTP .OBJ ,P?PROP>` | 次のプロパティ名を取得 |

### テーブル操作

| ZilPy 関数 | ZIL 原典 | 説明 |
|---|---|---|
| `TABLE(...)`, `PTABLE(...)`, `LTABLE(...)`, `PLTABLE(...)`, `ITABLE(...)` | `<TABLE ...>` 等 | テーブルを生成 |
| `GET(tbl, i)` / `PUT(tbl, i, v)` | `<GET .T .I>` / `<PUT .T .I .V>` | ワード単位の読み書き |
| `GETB(tbl, i)` / `PUTB(tbl, i, v)` | `<GETB .T .I>` / `<PUTB .T .I .V>` | バイト単位の読み書き |
| `REST(tbl, n=1)` / `BACK(tbl, n=1)` | `<REST .T .N>` / `<BACK .T .N>` | テーブルのオフセットを進めた／戻したビューを返す |
| `INTBL_p(val, tbl, cnt)` | `<INTBL? .V .T .C>` | 先頭 `cnt` ワードに `val` があるか |

### 入出力・画面・サウンド

| ZilPy 関数 | ZIL 原典 | 説明 |
|---|---|---|
| `TELL(*args)` | `<TELL ...>` | 文字列・値・書式指定子 (`CR`, `D`, `A`, `N`, `C`) を連続出力し `True` を返す |
| `PRINT(v)` / `PRINTI(s)` / `PRINTD(o)` / `PRINTA(o)` / `PRINTN(n)` / `PRINTC(c)` / `PRINTB(w)` | `<PRINT ...>` 等 | 低レベル出力命令 |
| `CRLF()` | `<CRLF>` | 改行を出力し `True` を返す |
| `READ(inbuf, lexbuf)` | `<READ .IN .LEX>` | 1 行入力を読み取り、字句解析してバッファへ格納 |
| `INPUT(dev=1)` | `<INPUT 1>` | 1 文字（キーコード）を読み取る |
| `BUFOUT`, `DIROUT`, `DIRIN`, `HLIGHT`, `SPLIT`, `SCREEN`, `CURSET`, `CLEAR`, `ERASE`, `USL`, `SOUND` | 同名命令 | 画面・ストリーム・ステータスライン・効果音制御 |

### 演算・制御・ゲーム管理

| ZilPy 関数 / 構文 | ZIL 原典 | 説明 |
|---|---|---|
| `+`, `-`, `*`, `//`, `%`, `&`, `\|` | `<+ ...>`, `<- ...>`, `<MOD ...>` 等 | 整数・ビット演算 |
| `RANDOM(limit)` | `<RANDOM .N>` | `1..limit` の乱数（負数でシード設定） |
| `BTST(val, mask)` | `<BTST .V .M>` | ビットマスク判定 |
| `APPLY(fn, *args)` | `<APPLY .FN ...>` | 変数に入ったルーチンを呼び出す |
| `VALUE(ref)` | `<VALUE .X>` | `GlobalRef` から現在のグローバル値を取得 |
| `SAVE()` / `RESTORE()` | `<SAVE>` / `<RESTORE>` | ゲーム状態の保存・復元 |
| `RESTART()` / `QUIT()` / `VERIFY()` | `<RESTART>` / `<QUIT>` / `<VERIFY>` | 再起動・終了・整合性チェック |

### 共通マクロ（ランタイム組み込み）

| ZilPy 関数 | ZIL 原典 | 説明 |
|---|---|---|
| `VERB_p(*verbs)` | `<VERB? V1 V2 ...>` | `ZG.PRSA` がいずれかの動詞に一致するか |
| `PRSO_p(*objs)` / `PRSI_p(*objs)` | `<PRSO? ...>` / `<PRSI? ...>` | `ZG.PRSO` / `ZG.PRSI` がいずれかに一致するか |
| `ROOM_p(*rooms)` | `<ROOM? ...>` | `ZG.HERE` がいずれかの部屋に一致するか |
| `BSET(obj, *flags)` / `BCLEAR(obj, *flags)` / `BSET_p(obj, *flags)` | `<BSET ...>` 等 | 複数フラグの一括設定・解除・いずれかの確認 |
| `OPENABLE_p(obj)` / `FLAMING_p(obj)` | `<OPENABLE? ...>` / `<FLAMING? ...>` | 開閉可能か / 燃焼点灯中か |
| `ABS(n)` / `ENABLE(cint)` | `<ABS .N>` / `<ENABLE .INT>` | 絶対値 / 割り込みエントリの有効化 |
| `return 2` | `<RFATAL>` | 致命的終了コード（`2`）を返す |

### 宣言用組み込み関数

- `ZG.world.declare_object(py_name, zil_name, props_lambda)`：部屋・オブジェクトの宣言
- `ZG.state._declare(name, val_lambda)` / `ZG.const._declare(name, val_lambda)`：グローバル変数・定数の宣言
- `@ZG.routine('ZIL-NAME')`：ルーチンの登録
- `SYNTAX(...)`, `SYNONYM(...)`, `VERB_SYNONYM(...)`, `PREP_SYNONYM(...)`, `ADJ_SYNONYM(...)`, `DIR_SYNONYM(...)`, `BUZZ(...)`, `DIRECTIONS(...)`, `PROPDEF(name, default)`, `VERSION(ver)`：語彙・構文・プロパティ既定値・Z-machine バージョン宣言
- `SYMBOL('V?NAME')`, `Flag('NAME')`, `Direction('NAME')`：アクション記号・フラグ・方向定数の参照
