# Wishbringer (Python 版) の内部構造と因果解析

ZilPy が Wishbringer の ZIL ソース (`wishbringer/`) から生成した Python 版 (`out/wishbringer/`) を、構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン・固有サブシステム・クリアを阻む因果的ターニングポイントの観点から詳細に解説します。

- **ネタバレ注意:** 仕掛けの解き方、不可逆なソフトロック条件、全 7 つの願いの条件、エンディング条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）にまとめています。
- **元の ZIL の位置:** `parser.zil:129` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/wishbringer/zilmap.json` から対応を引けます。

---

## 1. 全体像

### 1.1 規模

数値は `python tools/analyze_game.py out\wishbringer` の出力に基づきます。

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 21 |
| ルーチン | 975 |
| 部屋 | 52 |
| オブジェクト (部屋以外) | 201 |
| 構文 (`SYNTAX`) | 321 (動詞の語 123 個) |
| 割り込みの `QUEUE` 登録箇所 | 57 |
| グローバル変数・定数 | 306 |
| 満点 (`GSCORE`) | 100 点 (`VALUE` 40 点 [14 個] ＋ イベント 60 点) |

ルーチンを役割で分けると、次のようになります (`tools/analyze_game.py` による自動分類)。

| 役割 | 数 | 例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 140 | `V-TAKE`、`V-WALK`、`V-WISH`、`V-SCORE` |
| 事前アクション (`PRE-*`) | 9 | `PRE-TAKE`、`PRE-PUT`、`PRE-GIVE` |
| オブジェクトのアクション | 196 | `WISHBRINGER-F`、`TROLL-F`、`MAILBOX-F`、`DCASE-F` |
| 部屋のアクション | 49 | `HILLTOP-F`、`TORTURE-CHAMBER-F`、`THRONE-ROOM-F` |
| 割り込み (`I-*`) | 53 | `I-BOOT-PATROL`、`I-BEFORE-FIVE`、`I-ECLIPSE`、`I-FINALE` |
| パーサー (`parser.py` 内その他) | 87 | `PARSER`、`SYNTAX-CHECK`、`GET-OBJECT`、`SESAME?` |
| 共通オブジェクト処理 | 54 | `HANDLE-WATER?`、`TALKING-TO?`、`UPDATE-SCORE` |
| 動詞の補助 | 50 | `ITAKE`、`IDROP`、`DO-WALK`、`GOTO` |
| マクロから作った関数 | 2 | `PROB` 等 |
| そのほか | 335 | `GO`、`MAIN-LOOP`、`CLOCKER`、`SKEW`、`DO-END` |

### 1.2 モジュールと読み込みの順

メインの `wishbringer.py` が `from ... import *` で 21 モジュールを順に読み込み、最後に `ZG._link()` と `ZG.GO()` を実行します。

| # | モジュール | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な中身 |
|---|---|---|---|---|---|---|---|
| 1 | `wishbringer.py` | 70 | 0 | 0 | 0 | 0 | 入口、読み込み順、`PROPDEF('SIZE', 5)` / `PROPDEF('CAPACITY', 0)` |
| 2 | `misc.py` | 699 | 19 | 0 | 1 | 0 | `GO`、`MAIN-LOOP`、`CLOCKER`、`QUEUE`、`INT`、`GAME-VERB?` |
| 3 | `parser.py` | 3,086 | 101 | 0 | 2 | 0 | `PARSER`、`PERFORM`、`BUZZER-WORD?`/`SESAME?`、一部割り込み (`I-BOOT-PATROL` 等) |
| 4 | `globals.py` | 989 | 63 | 0 | 22 | 0 | 共通オブジェクト (`GROUND`・`HANDS`・`IT`・`HER`・`HIM`・`THEM` 等)、`UPDATE-SCORE`、`FIRED` |
| 5 | `syntax.py` | 1,307 | 0 | 0 | 0 | 321 | 語彙と `SYNTAX` 321 個 |
| 6 | `verbs.py` | 2,793 | 199 | 0 | 0 | 0 | 標準動詞 (`V-*`)、`V-TIME`、`V-SCORE`、`V-AGAIN`、`V-WAIT`、`BAD-ENDING` |
| 7 | `people.py` | 1,379 | 41 | 0 | 9 | 0 | 登場人物 (`CRISP`・`MISS-VOSS`・`OLD-WOMAN`・`PELICAN`・`HORSE` 等) と `SKEW` |
| 8 | `south.py` | 1,100 | 50 | 5 | 16 | 0 | `HILLTOP`、郵便局、墓地前、コテージ周辺、`POODLE`/`HELLHOUND`/`ALEXIS` |
| 9 | `center.py` | 2,998 | 119 | 12 | 44 | 0 | 街の中心 (`PARK`・`ROTARY-*`・映画館・警察署・図書館・博物館・教会・留置所) と `DO-END` |
| 10 | `west.py` | 800 | 28 | 3 | 9 | 0 | `EDGE-OF-LAKE`、`PIT`、`PLATYPUS`、`LOOKOUT-HILL`、`DRAW-X` |
| 11 | `east.py` | 921 | 38 | 5 | 14 | 0 | `PLEASURE-WHARF`、`WHARF`、`VIDEO-ARCADE` (`TRANSMATTER`)、`TIDAL-POOL`、`FESTERON-POINT` |
| 12 | `north.py` | 239 | 11 | 3 | 4 | 0 | `WEST-OF-HOUSE` (Zork I オマージュ)、`ROCKY-PATH`、`SOUTH-OF-BRIDGE` |
| 13 | `bridge.py` | 705 | 32 | 3 | 8 | 0 | `ON-BRIDGE`、`NORTH-OF-BRIDGE`、`CLIFF-BOTTOM`、`TROLL`、`VULTURE`、`BRANCH` |
| 14 | `fog.py` | 278 | 17 | 2 | 0 | 0 | `FOG` / `STEEP-TRAIL` (`TLOC` 状態機械) |
| 15 | `shoppe.py` | 913 | 38 | 3 | 14 | 0 | `CLIFF-EDGE`、`INSIDE-SHOPPE`、`END-ROOM`、`SNAKE-CAN`、`CAN-BOTTOM`、`TO-FINISH`、`I-FINALE` |
| 16 | `cemetery.py` | 901 | 43 | 4 | 10 | 0 | 墓地 4 部屋 (`CREEPY-CORNER` 等)、`GRAVEDIGGER`、`VAPORS`、`UMBRELLA` |
| 17 | `under.py` | 649 | 26 | 5 | 6 | 0 | 地下通路、`UNDER-CELL`、`UNDER-HILL`、`GRUE-NEST`、`BABY`、`MILK` |
| 18 | `tower.py` | 1,670 | 74 | 5 | 23 | 0 | `VESTIBULE`、`ROUND-CHAMBER`、`TORTURE-CHAMBER`、`FUZZY`、`LABORATORY`、`BROOM`、`KITTY` |
| 19 | `island.py` | 499 | 20 | 2 | 7 | 0 | `ISLAND`、`THRONE-ROOM`、`KING`、`PRINCESS`、`WHISTLE`、`HAT` |
| 20 | `boxes.py` | 624 | 32 | 0 | 3 | 0 | `MAILBOX`、`SMALL-BOX`、`BOOTS`、`TO-JAIL`、`INTO-BAY`、`SAVED-BY-HORSES`、`DESTINATIONS` |
| 21 | `magick.py` | 639 | 24 | 0 | 9 | 0 | `WISHBRINGER` と 7 つの願い (`FLIGHT`・`FREEDOM`・`RAIN`・`FORESIGHT`・`LUCK`・`ADVICE`・`DARKNESS`)、`MOON` |

### 1.3 グローバル変数の分類 (`ZilGlobal.py`)

全 306 個のグローバル変数・定数は次のように分かれます（`misc.py` の `C-ENABLED?` の再定義 1 件を含む）。

- **`state` (セーブ対象の状態変数)**: `HERE`, `LIT`, `SCORE` (時: 初期値 `15`), `MOVES` (分: 初期値 `0`), `GSCORE` (実スコア: 初期値 `0`), `GMOVES` (総ターン数), `SPELLS` (使用した願いの数), `SKEWED?` (街が Witchville へ変貌したか), `ECLIPSE?` (皆既月食中か), `LUCKY?`, `CHAINED?`, `CLAMPED?`, `HOUSE-VISITED?`, `HORSE-SAVED?`, `ENDING?`, `SUCCESS?` 等。
- **`const` (定数)**: `C-TABLELEN` (`330`), `C-INTLEN` (`6`), `P-PSOFF` (`4`), `P-P1OFF` (`5`), `P-P1BITS` (`3`), `LOAD-ALLOWED` (`35`), `FUMBLE-NUMBER` (`8`), `BOOT-MAX` (`18`) 等。
- **`scratch` (作業用)**: `PRSA`, `PRSO`, `PRSI`, `P-ITBL`, `P-OTBL`, `P-VTBL`, `P-PRSO`, `P-PRSI`, `POWER` (`0..2` の魔術語インデックス) 等。

---

## 2. 起動とメインループ・時計システム

### 2.1 起動 (`GO`、`misc.zil:137`)

`GO` はゲーム開始時に 1 回だけ以下を初期化し、`DO-MAIN-LOOP` に入ります。

1. `HERE = HILLTOP`、`WINNER = PROTAGONIST`。
2. **時計の初期化**: `SCORE = 15` (午後 3 時)、`MOVES = 0` (00 分)。Wishbringer では `SCORE` と `MOVES` がゲーム内時刻を表し、プレイヤーの得点は `GSCORE`、総ターン数は `GMOVES` で別管理されます。
3. **初期割り込みの登録 (`QUEUE` + `ENABLE`)**:
   - `I-PROMPT-1` (tick `1`)、`I-PROMPT-2` (tick `10`)
   - デーモン (`-1`): `I-CRISP-CALLING`、`I-VOSS-CALLING`、`I-BARKING`、`I-BEFORE-FIVE`
4. `RESET-THEM()` で代名詞を初期化し、導入テキスト・`V-VERSION`・`V-LOOK` を出力して `DO-MAIN-LOOP` を開始します。

### 2.2 メインループ (`MAIN-LOOP`、`misc.zil:167`)

`MAIN-LOOP` は Zork I 等の `MAIN-LOOP-1` に相当し、1 ターンごとに次を実行します。

1. `P-WON = PARSER()`。解析失敗 (`False`) なら `P-CONT = False` としてターンを終了し、時計は進みません。
2. `P-IT-OBJECT` がアクセス可能 (`ACCESSIBLE?`) なら、`P-PRSI` / `P-PRSO` 内の `IT` を置換します。
3. `PRSA == V?WALK`・目的語 0 個・目的語 1 個以上の 3 系統に分岐して `PERFORM(PRSA, PRSO, PRSI)` を呼び出します。複数目的語時はループで 1 件ずつ実行し、`M-FATAL` (`2`) が返ると即中断します。
4. メタ動詞 (`GAME-VERB?` または `AGAIN` または `P-OFLAG`) でなければ `L-PRSA`, `L-PRSO`, `L-PRSI` に直前コマンドを保存します (`V-AGAIN` 用)。
5. `P-WON` が真であり、かつ **`GAME-VERB?()` でない**（および `AGAIN` かつ `GAME-VERB?(L-PRSA)` でない）場合にのみ `CLOCKER()` を実行します。
   - **`GAME-VERB?` 一覧 (`misc.zil:406`)**: `BRIEF`, `SCORE`, `VERBOSE`, `QUIT`, `RESTART`, `RESTORE`, `SAVE`, `SCRIPT`, `SUPER-BRIEF`, `TELL`, `UNSCRIPT`, `VERSION`, `TIME`。

### 2.3 `PERFORM` のディスパッチと特徴 (`parser.zil:537`)

`PERFORM(A, O, I)` は呼び出し前の `(PRSA, PRSO, PRSI)` をローカル変数 `(OA, OO, OI)` に退避し、終了時に復元するため **再入可能** です。ただし Wishbringer では以下の特徴があります。

1. **暗闇と金縛りチェック**:
   - `not LIT and SEE-VERB?()` なら `TOO-DARK()` で `M-FATAL` (`2`) を返します。
   - `IMMOBILIZED?`（老女が額に触れる場面など）かつ `SEE-VERB?` / `GAME-VERB?` / `V?AGAIN` 以外なら `"Your body seems unwilling to respond."` で `2` を返します。
2. **代名詞解決 (`IT`, `THEM`, `HER`, `HIM`)**: 視認/接触可能かを検証し、不可なら `FAKE-ORPHAN` または `CANT-SEE-ANY` で `2` を返します。
3. **ディスパッチ優先順位**:
   1. `NOT-HERE-OBJECT` チェック (`NOT-HERE-OBJECT-F`)
   2. `WINNER` の `ACTION` (`M-WINNER`)
   3. `LOC(WINNER)` の `ACTION` (`M-BEG`)
   4. `PREACTIONS[A]` (`PRE-*`)
   5. `WINNER != PROTAGONIST` の場合、`ACTIONS[A]` を実行して終了
   6. `LOC(I)` の `CONTFCN` (`M-CONT`) → `I` の `ACTION`
   7. `LOC(O)` の `CONTFCN` (`M-CONT`) → `O` の `ACTION`
   8. `ACTIONS[A]` (`V-*`)
   - ※ 原作 ZIL の `M-END` 呼び出しはコメントアウトされており、`PERFORM` 末尾で `M-END` は呼ばれません。

### 2.4 時計と割り込み (`CLOCKER`、`misc.zil:511`)

- `V-WAIT` は内部で `CLOCKER()` を最大 3 回呼び出し、`CLOCK-WAIT = True` を立てて `MAIN-LOOP` 側の二重加算を防ぎます。
- **Magick Shoppe 内での時間停止**: `HERE == INSIDE-SHOPPE` かつ `CLOCK` に `RMUNGBIT` が立っていない間は、`GMOVES`・`MOVES`・`SCORE` が一切進みません（`misc.py:653`）。第一幕の 5:00 PM タイムリミット直前に駆け込めば時間を止めて安全に進行できます。
- **`I-ECLIPSE` の優先実行**: `ECLIPSE?` が真かつ `I-ECLIPSE` の `C-TICK < 2` の場合、他のどの割り込みよりも先に `I-ECLIPSE` が実行され、皆既月食を解除して視界を戻します。

---

## 3. パーサーの詳細処理 (`parser.py`)

Wishbringer のパーサーは ZIP (Z-machine v3) 世代の標準パーサーをベースにしつつ、**魔術語・禁止語・質問語の割り込み処理** と **通貨 (`$`) 解析** を備えています。

### 3.1 バッファとテーブルのメモリ配置

| テーブル / 定数 | サイズ・値 | 役割 |
|---|---|---|
| `P-INBUF` | `ITABLE('BYTE', 100)` | `READ` が生入力文字列を書き込む入力バッファ |
| `P-LEXV` | `ITABLE('BYTE', 120)` | 字句解析結果テーブル（最大 59 語、`P-LEXSTART=1`, `P-LEXELEN=2` ワード/語） |
| `SIBREAKS` | `'.,"!?'` | 単語区切り文字 |
| 辞書オフセット | `P-WORDLEN=4`, `P-PSOFF=4`, `P-P1OFF=5`, `P-P1BITS=3` | ZIP 標準 6 文字辞書・品詞マスク構造 |
| `P-ITBL` / `P-OTBL` | `TABLE(10 要素)` | 文構造テーブル（`P-VERB=0`, `P-VERBN=1`, `P-PREP1=2`, `P-PREP1N=3`, `P-PREP2=4`, `P-NC1=6`, `P-NC1L=7`, `P-NC2=8`, `P-NC2L=9`） |
| `P-VTBL` / `P-OVTBL` | `TABLE(4 要素)` | 動詞トークンと入力バッファ位置の退避 |
| `P-PRSO` / `P-PRSI` / `P-BUTS` / `P-MERGE` / `P-OCLAUSE` | `ITABLE('NONE', 25)` | 解決済み目的語列・除外列・マージ用テーブル |

- **`OOPS` 不在と `V-AGAIN` の独自方式**: `OOPS-INBUF` や `AGAIN-LEXV` は存在せず、`AGAIN` (`G`) は `MAIN-LOOP` が保存した `(L-PRSA, L-PRSO, L-PRSI)` を用いて `V-AGAIN` (`verbs.zil:314`) が直接 `PERFORM(L-PRSA, L-PRSO, L-PRSI)` を再実行します。

### 3.2 `PARSER` の処理パイプライン (`parser.zil:129`)

1. **入力取得**: `P-CONT` が残っていれば継続トークンから再開し、なければプロンプトを出して `READ(P-INBUF, P-LEXV)` を実行。先頭の `quote` / `then` / `go <動詞>` を除去します。
2. **字句走査 & `BUZZER-WORD?` フック (`parser.zil:692`)**:
   各トークン `WRD` に対し、品詞判定より先に **`BUZZER-WORD?(WRD)`** が呼ばれます。これが真を返すと `PARSER` は即座に `False` を返してターンを消費せずに終了します。
   - `QUESTION-WORD?`: `WHERE` → `FIND` を案内、`WHAT`/`WHO`/`HOW` 等 → `ASK CHARACTER ABOUT` を案内。
   - `NAUGHTY-WORD?`: 卑語に対し `OFFENDED` テーブルから返答。
   - `MAGIC-WORD?`: `PLUGH`/`XYZZY`/`YOHO`/`ECHO`/`ODYSSEUS`/`ULYSSES`/`SAILOR`/`ZORK`/`OZMOO` に対し `"A hollow voice says, 'Fool!'"` と返す。
   - `MOUSE`/`RAT`/`RODENT`: 教会初回訪問時は消えた演出、それ以外は `CANT-SEE-ANY`。
   - `FUZZY`/`BLURRY`/`BLURRED`: `FUZZY?` が偽なら無視。
   - `CORKY`: Crisp の目の前で唱えると赤面して怒る。
   - **`SESAME?` (`parser.zil:726`)**: 跳ね橋を下ろす 3 つの魔術語 **`KALUZE` / `FRATTO` / `SORKIN`** を直読みします。`SKEWED?` が真、現在地が `HILLTOP`、`POWER` (0/1/2) と一致、かつ **`PELICAN` の `RMUNGBIT` が解除済み**（灯台でペリカンに魔術師の帽子を被せて雲の文字を見た証拠）で、`ECLIPSE?` でない場合に跳ね橋を下ろし、`UPDATE-SCORE(3)` と `GOOD-PLACE-TO-SAVE()` を実行します。
3. **`NUMBER?` の拡張 (`parser.zil:824`)**:
   `hh:mm` 形式の時刻に加え、先頭の `$` (`CURRENCY-SYMBOL`) を認識して `P-DOLLAR-FLAG = True`、`P-AMOUNT = SUM` を設定し、`WORD('money')` を返します。
4. **構文照合・補完・聞き返し (`SYNTAX-CHECK` / `GWIM` / `ORPHAN`)**:
   `VERBS[255 - VERB]` から構文エントリ（長さ `P-SYNLEN=8`）を走査し、完全一致がなければ `DRIVE1` / `DRIVE2` に対して `GWIM` で自動補完を試み、失敗すれば `ORPHAN` で聞き返します（`P-OFLAG = True`）。
5. **目的語解決 (`SNARF-OBJECTS` / `GET-OBJECT` / `GLOBAL-CHECK`)**:
   `GET-OBJECT` は `P-SLOCBITS = -1`（全位置許可）と `XBITS` の 2 パス探索を行い、見つからなければ `GLOBAL-CHECK`（部屋の `GLOBAL` → `PSEUDO` → `GLOBAL-OBJECTS` → 特定動詞での `ROOMS` 検索）へフォールバックし、それでも無ければ `NOT-HERE-OBJECT` を登録します。
6. **明るさ判定 (`LIT?`、`parser.zil:1890`)**:
   `ALWAYS-LIT?` が真なら常に明、**`ECLIPSE?` が真なら光源の有無に関わらず強制的に暗闇 (`False`)** を返します。それ以外は部屋の `ONBIT` と `DO-SL` による `ONBIT` 所持品・配置物の探索で判定します。

### 3.3 通常パーサー外の `READ()` 呼び出し箇所

`Select-String -Pattern "READ\("` で検出された、通常 `PARSER()` 以外の `READ` は **`verbs.py` の `FINISH` (`verbs.py:147`) と `YES?` (`verbs.py:182`)** の 2 箇所のみです。`YES?` はゲームセンターの `BUTTON-F` などで Yes/No 確認に、`FINISH` は終了時の `RESTART`/`RESTORE`/`QUIT` 入力に用いられます。

---

## 4. 固有サブシステム解析

### 4.1 二幕構造と世界変容 (`SKEW`、`people.zil:1392`)

Wishbringer 最大の構造的特徴は、単一マップを **`SKEWED?` フラグで昼の平和な町 Festeron から夜の悪夢の町 Witchville へ一括書き換えする `SKEW()`** です。

- **第一幕 (`SKEWED? = False`, 15:00〜17:00)**:
  - `I-BEFORE-FIVE` が `SCORE == 17` (5:00 PM) を監視し、`INSIDE-SHOPPE` に到達できていなければ `FIRED(True)` でゲームオーバーになります。
  - 街の住民（郵便局長 Crisp、図書館司書 Miss Voss、墓掘り人）や施設（映画館、博物館、教会、公園の噴水、桟橋のタツノオトシゴ）が昼の姿で配置されています。
- **転換点 (`READ-LETTER-TO-WOMAN` → `I-RECRUIT` → `SKEW`)**:
  - 魔法店の老女に封筒を渡し、脅迫状 (`RANSOM-LETTER`) を読み聞かせると、`I-RECRUIT` が進行して `SNAKE-CAN` を授け、行方不明の黒猫 `CHAOS`（額に白い斑点がある）の捜索を依頼します。
  - 4 ターン目に老女がプレイヤーを `CLIFF-EDGE` へ押し出して `SKEW()` を実行し、時刻を `18:00` に進め、`I-BEFORE-MOONSET`（翌朝 `06:00` 期限）と `I-FOG-RISING` を起動します。
- **第二幕 (`SKEWED? = True`, 18:00〜06:00)**:
  - 全部屋の `TOUCHBIT` がクリアされ、プードルは地獄犬 (`HELLHOUND`)、金魚はピラニア (`PIRANHA`)、橋にはトロール (`TROLL`)、ゲームセンターには人型怪物 (`HUMANOIDS`)、桟橋にはサメ (`SHARKS`)、墓地には亡霊霧 (`VAPORS`)、郵便局の周囲には堀 (`MOAT`) と塔 (`TOWER`) が出現し、**ブーツパトロール (`I-BOOT-PATROL`)** が夜間外出禁止令の巡回を始めます。

### 4.2 7 つの願い (`magick.py`) と「願いゼロ」設計

`SNAKE-CAN` の上げ底 (`CAN-BOTTOM`) を押し出して入手する魔法石 `WISHBRINGER` を使うと、7 種類の願い (`WISH FOR <願い>`) を唱えられます。それぞれ特定の所持品・状態・場所条件を要求します。

| 願い (`WISHBIT`) | 必須条件 | コード上の効果 | 0-Wish での代替手段 |
|---|---|---|---|
| **FLIGHT** | `BROOM` に跨る (`BROOM-SIT?`) ＋ 屋外または `LABORATORY` | 塔の窓等から `CLIFF-EDGE` へ直行し `TO-FINISH()`（最終帰還ショートカット） | 物理的に塔を出て崖を戻る |
| **FREEDOM** | `CHOCOLATE` 完食済み (`CHOCOLATE-SCRIPT != 0`) | 拷問室の鎖を解く（ただし `CRISP` 在室時は再拘束＋石を奪われる）、またはセメント封鎖後の留置所から脱出 | `VIOLET-NOTE` で Crisp を追い出し `KEY` で解錠 |
| **RAIN** | `UMBRELLA` を所持・開く (`OPENBIT`) ＋ 屋外 | 霧 (`FOG`) を晴らす／湖畔の落とし穴 (`PIT`) を水で満たし `PLATYPUS` を救出 | 霧の道 (`TLOC`) を自力踏破／`BRANCH` でカモノハシ救出 |
| **FORESIGHT** | `GLASSES` を着用 (`WORNBIT`) | 博物館 (`MUSEUM`) の黒猫像の額が光る幻視を見せ、真実を示唆 | `MUSEUM` を直接探索して確認 |
| **LUCK** | `SHOE` (蹄鉄) を所持 | `LUCKY? = True`。霧から脱出、橋のトロールを偽金貨で騙せる、墓地の霧に荷物を 1 つずつしか奪われない等（不運行為 `BAD-LUCK` で解除） | `SNAKE-CAN` でトロールを撃退、霧は自力踏破 |
| **ADVICE** | `CONCH-SHELL` を所持 | `I-SHELL-TALK` を有効化し、各場面のヒントを囁く | プレイヤー自身の推理 |
| **DARKNESS** | `MILK` 飲用済み (`MILK-SCRIPT != 0`) ＋ 明るい部屋 | 2 ターンの皆既月食 (`I-ECLIPSE`) を起こし、`HELLHOUND`・`TROLL`・`GRAVEDIGGER`・`BOOT-PATROL` を無力化 | `BONE` / `ALEXIS, HEEL`、`SNAKE-CAN`、`TICKET`、巡回回避 |

`I-FINALE` (`shoppe.zil:808`) はエンディング時に `SPELLS == 0` かどうかを検査し、願いを 1 つでも使っていると *"Did you know that it's possible to complete the story without using any of the 7 Wishes?"* とメッセージを出します。**すべての障害に物理的・会話的な 0-Wish 解が用意されている** のが本作の設計美学です。

### 4.3 自律追跡・巡回システム (`I-BOOT-PATROL`, `I-WAKE-BOX` / `I-BAD-BOX`)

- **`I-BOOT-PATROL` (`parser.zil:2730`)**:
  - `BOOT-PATH`（`FESTERON-POINT` から始まる 19 地点の環状ルート、`BOOT-MAX=18`）を巡回します。
  - **重要アルゴリズム**: `LAST-PLACE == HERE`（プレイヤーが前のターンに部屋移動しなかった）ときだけ `BOOT-LOC` を 1 歩進めます。つまり、**プレイヤーが歩き続けている限りブーツ隊は追いつきにくいが、同じ部屋で待機・探索すると接近してくる** 仕組みです。
  - 接触時、`JAIL-VISITS` が 0・1 回目なら警察署の留置所 (`TO-JAIL`) へ送られ、3 回目 (`>= 2`) になると桟橋からサメの海へ投げ込まれます (`INTO-BAY`)。ただし第一幕でタツノオトシゴ (`HORSE`) を海へ返して `HORSE-SAVED? = True` にしておくと、`SAVED-BY-HORSES` が発動して救出され、ブーツ隊そのものが永久消滅します。
- **`MAILBOX` (`boxes.py`)**:
  - 第二幕で `PLEASURE-WHARF` を通ると `I-WAKE-BOX` → `I-BAD-BOX` が起動し、巨大な郵便ポストが `"Feed me MAIL!"` と叫びながらプレイヤーを追跡します。`WEST-OF-HOUSE` の小ポストから取った `LEAFLET`（消印付きジャンクメール）を食わせると満足して退場します。

### 4.4 仮想迷路 (`FOG`) と転送盤面 (`TRANSMATTER`)

- **霧の崖道 (`fog.py`, `TLOC = 1..6`)**:
  `CLIFF-BOTTOM` (`1`) と `CLIFF-EDGE` (`6`) を結ぶ 6 状態の有向グラフです。正規ルートは登りが **`W → N → U → E → S → U`**、下りが **`N → W → D → S → E → D`**。誤った方向へ進むと崖壁にぶつかる (`BUMP-CLIFF`) か転落 (`PROB-TUMBLE`) します。
- **アーケード転送機 `TRANSMATTER` (`east.py`, `boxes.py:623`)**:
  `FOUNTAIN` の `TOKEN` を `SLOT` に投入すると `VIDEO-SCREEN` 上の 5×5 菱形グリッド（`DESTINATIONS`）が起動します。初期位置は `(HORZ=5, VERT=3)` (`PLEASURE-WHARF`)。`JOYSTICK` を **`W → W → S → S`** と倒して `(HORZ=3, VERT=5)` に合わせ、`BUTTON` を 2 度確認して押すと、`HILLTOP`（塔の目の前）へ直接テレポートし、`+5` 点が入ります。

---

## 5. エンドツーエンド・コマンドトレース

### トレース ①: 魔術語直読み (`kaluze` 等) による跳ね橋降下
1. 入力: `> kaluze`（`HILLTOP`、Witchville、灯台イベント済み、`POWER == 0`）
2. `PARSER` (`parser.py:331`) が各語を走査中、動詞・名詞判定より先に `BUZZER-WORD?(WRD)` → `SESAME?(WRD)` (`parser.py:732`) を呼ぶ。
3. `MWORD == WORD('kaluze')`、`SKEWED? == True`、`HERE == HILLTOP`、`not RMUNGBIT(PELICAN)`、`not ECLIPSE?` を満たすため、`DRAWBRIDGE` に `OPENBIT` と `RMUNGBIT` を付与し、`UPDATE-SCORE(3)` を実行して `True` を返す。
4. `PARSER` は `False` を返すため `MAIN-LOOP` は `PERFORM` も `CLOCKER` も呼ばず、ターン経過なしで跳ね橋が下りる。

### トレース ②: NPC 命令 (`alexis, heel`)
1. 入力: `> alexis, heel`（`OUTSIDE-COTTAGE`）
2. `PARSER` が `alexis` + `,` (`then`) を検出し、`P-ITBL[P-VERB] = ACT?TELL`、`P-CONT` を `heel` に設定して `WINNER = ALEXIS` に切り替える。
3. `MAIN-LOOP` → `PERFORM(V?TELL, ALEXIS)` → `V-TELL` が `P-CONT` を再開し、次ループで `PARSER` が `PRSA = V?HEEL` を生成。
4. `PERFORM` が `GETP(ALEXIS, 'ACTION')` (`ALEXIS-F`) を `M-WINNER` で呼び出す (`south.py:748`)。
5. `HELLHOUND-HAPPY? = True`、`DISABLE(I-BARKING)`、`UPDATE-SCORE(5)` が実行され、地獄犬が大人しくなる。その後 `CLOCKER` が 1 ターン進める。

### トレース ③: 最終決戦とエンディング (`touch sculpture with stone`)
1. 入力: `> touch sculpture with stone`（`MUSEUM`、`WISHBRINGER` 所持、3 回目）
2. `PARSER` が `PRSA = V?TOUCH` (または `PUT-ON`/`GIVE`)、`PRSO = SCULPTURE`、`PRSI = WISHBRINGER` を解決。
3. `PERFORM` → `SCULPTURE-F` → `DO-END()` (`center.py:2202`) が呼ばれる。
4. `WIN-TRY` は `2` (Evil One 出現・`I-PLEA` 起動) → `1` (警告) → `0` で本発動：偽装が剥がれて `EVIL-ONE` が消滅、`SCULPTURE` を `REMOVE` し、`CHAOS` を `CLIFF-EDGE` へ移動、`GSCORE += 5`、`SCORE = 6`、`MOVES = 0` に設定して `TO-FINISH()` (`shoppe.py:736`) を呼ぶ。
5. `TO-FINISH()` が `ENDING? = True`、`HERE = CLIFF-EDGE`、移動と同時に `I-FINALE` (`-1`) を有効化。
6. `CLOCKER()` が `I-FINALE` を動かし、`WOMAN-SCRIPT` が 1 → 3 → 6 と進むと老女が魔法店から現れ、`CHAOS` と再会して祝福し、`END-ROOM` へ移動して `FINISH(True)` で勝利終了する。

---

## 6. 点数・ペナルティ・エンディング分岐

### 6.1 満点 100 点の内訳

- **アイテム取得 (`VALUE`, 14 個 = 40 点)**: `ENVELOPE`(5), `WISHBRINGER`(5), `BONE`(1), `LIBRARY-KEY`(3), `GLASSES`(3), `COIN`(1), `VIOLET-NOTE`(3), `BLANKET`(3), `TOKEN`(3), `SNAKE-CAN`(3), `WORM`(3), `KEY`(3), `WHISTLE`(3), `HAT`(1)。
- **イベント達成 (`UPDATE-SCORE` 等, 20 件 = 60 点)**: 郵便局入室(1), 霧の崖登頂(1), 老女へ封筒渡し(5), 脅迫状朗読(1), プードルに骨(3), `ALEXIS, HEEL`(5), 恋文朗読(3), 図書館解錠(3), 映画券購入(3), トークン投入(1), 丘上へ転送(5), トロール撃退(3), グルーの子に毛布(3), カモノハシ救出(5), ペリカンに帽子(5), 魔術語で跳ね橋降下(3), クランク回し(1), 鎖解錠(1), 警報スイッチ `SW2` 解除(3), 彫刻に石を触れさせる(5)。
- 合計: `40 + 60 = 100` 点。

### 6.2 死・ゲームオーバー・`-10` 点ペナルティ

Wishbringer には Zork I のような `JIGS-UP` はなく、致命的ミスは即 `BAD-ENDING()` か `-10` 点ペナルティになります。

- **即ゲームオーバー (`BAD-ENDING`)**: 17:00 超過／配達後未帰還 (`FIRED`)、3 度目の逮捕でサメの海 (`INTO-BAY` ※タツノオトシゴ救出時は生存)、`SW2` 警報解除前に博物館の展示ケース破壊 (`TORTURE-ENDING`)、06:00 月没 (`I-BEFORE-MOONSET`)、拷問室で賄賂切れ／Evil One に石を渡す。
- **`-10` 点ペナルティ**: `PIT` 転落 (`west.py:385`)、ハゲワシに石を投げる (`bridge.py:538`: **石喪失で詰み**)、ペリカンに石を渡す (`people.py:979`: **石喪失で詰み**)、拷問機械で王女または偽猫を粉砕 (`tower.py:1035`)、偽猫を `TMACHINE` にかける (`tower.py:1348`)。

---

## 7. クリアへの因果的ターニングポイントと登場人物視点の考察 (Stage 4)

```mermaid
flowchart TD
    ACT1["第一幕: Festeron (15:00-17:00)<br>封筒・恋文・コイン・タツノオトシゴ・傘・骨・蝋燭"] --> SHOP["魔法店で手紙朗読 → I-RECRUIT"]
    SHOP --> SKEW["SKEW(): Witchville 変貌 (18:00-06:00)"]
    SKEW --> CAN["蛇缶の上げ底から WISHBRINGER 入手"]
    SKEW --> PATROL["ブーツ隊巡回 & 留置所 → 地下グルーの巣 (ミミズ・ミルク)"]
    ACT1 -->|"恋文未入手だと詰みリスク"| TOWER["塔・拷問室: 恋文で Crisp 追放 → 鍵で解錠 & 王女救出"]
    TOWER --> LAB["実験室: SW2(警報)解除 / 箒・偽猫"]
    PATROL --> FOUNTAIN["公園: ミミズでピラニア誘導 → トークン"]
    FOUNTAIN --> ARCADE["ゲーム機: 5x5 転送で Hilltop (+5点)"]
    SKEW --> LAKE["湖畔: 枝でカモノハシ救出 → 砂から銀の笛"]
    LAKE --> ISLAND["霧の島: 王から魔法使いの帽子 → 灯台ペリカンで魔術語判明"]
    ACT1 -->|"鍵入手 (骨で犬誘導)"| LIB["図書館 → 博物館 (SW2 解除後にケース破壊)"]
    CAN & LAB & LIB --> END["彫刻に Wishbringer を 3 度触れさせる → CHAOS 解放"]
```

### 三層因果律による評価

1. **物理的・工学的必然の層**:
   - **博物館の警報装置 (`SW2`) と展示ケース (`DCASE`)**: 塔の実験室でセキュリティスイッチ `SW2` を切らずにガラスケースを割れば警察が駆けつける (`TORTURE-ENDING`) のは、極めて明快な防犯の物理的因果です。
   - **霧の崖道 (`TLOC`) と落とし穴 (`BRANCH`)**: 崖の迷路の空間構造や、深い穴から枝を使って小動物を引き上げる手順は、日常の物理法則に沿っています。
2. **物語的・神話的・儀式的必然の層**:
   - **7 つの願いと 0-Wish 解**: 魔法の石は「対応する象徴物（傘→雨、蹄鉄→幸運、眼鏡→先見、牛乳→暗闇）」を媒介に奇跡を起こしますが、同時に「言葉（`ALEXIS, HEEL` や魔術語）」「親切の報い（タツノオトシゴや王女の恩返し）」「敵の弱点（蛇缶に驚くトロール）」というおとぎ話の論理で魔法なしでも突破できます。
   - **魔法店内での時間停止**: 境界を越えた異界の店では時の流れが止まるという神話的約束事です。
3. **構造的・システム的不条理の層**:
   - **取り返しのつかないソフトロック**: `WISHBRINGER` をハゲワシやペリカンに渡すと `-10` 点とともに永久消滅 (`REMOVE`) し、クリア不能になります。また第一幕で Miss Voss から `VIOLET-NOTE` を受け取り損ねると、`SKEW()` 時に `REMOVE(VIOLET-NOTE)` されてしまい、0-Wish ルートでの拷問室突破が極端に困難になります。
   - **`I-BOOT-PATROL` の移動判定**: プレイヤーが移動したターンはブーツ隊が追ってこないという仕様は、逃走劇の緊張感を演出しつつも計算的なシステム規則です。

---

## 8. 初見の知的理想行動 vs 必須行動のギャップ & 人間ドラマの再構成 (Stage 5)

### 8.1 初見の知的理想行動 vs クリア必須行動

| 局面 | 初見情報のみでの「最も知的・理想的な行動」 | コード上で実際に要求される行動 | ギャップの本質 |
|---|---|---|---|
| **① 郵便局の配達と帰宅** | 5 時までに魔法店へ配達し、約束通り郵便局へ戻って業務報告する。 | 店内で手紙を読み聞かせると `I-RECRUIT` により強制的に第二幕 (`SKEW`) へ突入し、戻れなくなる。 | **物語の転換点**: 日常業務の完遂が非日常への片道切符になる。 |
| **② 貰った蛇缶の扱い** | 魔法店を出たらすぐ蓋を開けて中身を確認する。 | 未開封のまま取っておき、橋のトロールの前で開ける（または未開封のまま渡す）と一撃で撃退＋3点になる。 | **資源の温存**: 事前の好奇心（開封）が後の切り札を消費してしまう。 |
| **③ 偽猫 (`KITTY`) と彫刻 (`SCULPTURE`)** | 塔の実験室にいる黒猫 `KITTY` こそが捜していた `CHAOS` だと思い、魔法店へ連れ帰る。 | `KITTY` は額に白い斑点がない偽物（`I-FINALE` で見抜かれる）。本物の `CHAOS` は **博物館のケース内に石化された彫刻 (`SCULPTURE`)** であり、`WISHBRINGER` を 3 回触れさせて解呪する。 | **最大のミスリード**: 「生きている黒猫」という先入観を突く構造的トリック。 |
| **④ 善行の遅延回収 (タツノオトシゴ)** | 桟橋で死にかけているタツノオトシゴを見ても、配達に急いでいるので放置する。 | 第一幕で海へ戻して助けておく (`HORSE-SAVED?`) と、第二幕で 3 回逮捕された際の即死ルート (`INTO-BAY`) が逆転生還イベント (`SAVED-BY-HORSES`) に化ける。 | **おとぎ話的因果**: 効率重視の合理的プレイヤーほど見落とし、優しい行動が命を救う。 |
| **⑤ 脅迫状と封印された恋文** | 他人の私信（Miss Voss の紫のメモ）を勝手に読んだりせず、仕事に集中する。 | 恋文を所持したまま塔の拷問室で Crisp に渡すと、彼が動揺してコート（鍵入り）を脱ぎ捨てて逃亡する。 | **人間関係の交錯**: 脇役同士の秘密の恋愛が最大の難関の鍵になる。 |

### 8.2 過去軸と現在軸の人間ドラマ

- **過去軸（姉妹の宿命と失われた町）**:
  魔法店の老女 **Y'Gael** と塔の魔女 **Evil One** はかつての姉妹であり（`I-FINALE` の台詞 *"my sister, the Evil One"*）、強力な魔石 **Wishbringer** を巡って対立していました。Y'Gael は妹の手から石を守るため、自らの若さと家族を代償に Festeron の片隅に身を隠し、石を「黒猫 Chaos」の姿に変えて愛し、さらに偽装したブリキの蛇缶の中に石そのものを隠していました。一方、町の住民たち（郵便局長 Crisp や司書 Miss Voss）は、昼は平穏を装いながらも、それぞれ秘密（二人の隠れた逢瀬、墓掘り人が記憶する「何年も前に埋めたはずの老女」）を抱えて生きていました。
- **現在軸（日常の裏返りと「真の冒険者」への試練）**:
  Evil One は Chaos を誘拐して博物館に石化展示し、脅迫状を郵便局経由で送りつけます。主人公（ただの郵便配達員）がそれを届けたことで封印が解け、Festeron の裏の顔である **Witchville** が一夜限りで露呈します。
  しかし最終局面、博物館で石の前に老女（に化けた Evil One）が現れて石の引き渡しを迫ったとき、主人公が拒んで 3 度石を彫刻に触れさせることで、Evil One の偽装は光の奔流に消え、Chaos は生身の猫へと戻ります。夜明けの魔法店の前で Chaos を抱きしめた Y'Gael は、実は最初から石を報酬にする気はなかった（石の真の魔法は、力ではなく「愛する相棒という名の喜び」にある）と笑い、主人公を **「真の冒険者 (a true Adventurer)」** として送り出します。

---

## 9. この解説の作り方

1. `python tools/analyze_game.py out\wishbringer -o <作業フォルダー>\wishbringer-inventory.md` で全 21 モジュール・975 ルーチン・52 部屋・201 オブジェクト・321 構文・57 割り込み・306 グローバル変数の一覧を取得しました。
2. `misc.py`・`parser.py` を精読し、`GO`・`MAIN-LOOP`・`PERFORM`・`CLOCKER`・`BUZZER-WORD?` / `SESAME?`・`LIT?` の挙動を確認しました。
3. `python tools/analyze_game.py out\wishbringer --show ...` および `Select-String` を用いて、`SKEW`・`magick.py` の 7 願い・`I-BOOT-PATROL`・`DESTINATIONS`・`DO-END`・`I-FINALE`・全 100 点の配点と `-10` 点／`BAD-ENDING` 条件をコード上で検証しました。
