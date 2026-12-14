# Seastalker (Python 版) の内部構造と因果解析

ZilPy が Seastalker の ZIL ソース (`seastalker/`) から生成した Python 版 (`out/seastalker/`) を、構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン・潜水艦航行/戦闘サブシステム・クリアを阻む因果的ターニングポイント・初見の知的理想行動と人間ドラマの観点から詳細に解説します。

- **ネタバレ注意:** 仕掛けの解き方、裏切り者の正体、毒殺トラップ、不可逆な詰み条件、エンディング条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）にまとめています。
- **元の ZIL の位置:** `parser.zil:154` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/seastalker/zilmap.json` から対応を引けます。

---

## 1. 全体像 (Stage 1)

### 1.1 規模

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 15 |
| ルーチン | 719 |
| 部屋 | 30 |
| オブジェクト (部屋以外) | 224 |
| 構文 (`SYNTAX`) | 330 (動詞の語 117 個) |
| 割り込みの `QUEUE` 登録箇所 | 83 (割り込みルーチン `I-*` は 33 個) |
| グローバル変数・定数 (`ZilGlobal.py`) | 323 (`state` 170 / `const` 99 / `scratch` 54) |
| `VALUE` の合計 (拾う・入る点) | 98 (24 個) |
| `TVALUE` の合計 (置く点) | 0 (0 個) |
| 満点 (`SCORE-MAX`) | 100 点 |

ルーチン 719 個を役割で分けると次のとおりです (`tools/analyze_game.py` による自動分類)。

| 役割 | 数 | 例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 159 | `V-TAKE`、`V-WALK`、`V-ARREST`、`V-DIVE` |
| 事前アクション (`PRE-*`) | 45 | `PRE-TAKE`、`PRE-PUT`、`PRE-AIM` |
| オブジェクトのアクション | 150 | `REACTOR-F`、`VIDEOPHONE-F`、`ACCESS-PLATE-F` |
| 部屋のアクション | 26 | `SUB-F`、`CRAWL-SPACE-F`、`AIRLOCK-F` |
| 割り込み (`I-*`) | 33 | `I-DOME-AIR`、`I-THORPE-APPEARS`、`I-POISON-JAB` |
| そのほか (場面処理・戦闘・補助等) | 162 | `SUB-EXIT-F`、`MUNG-TARGET`、`SHARON-EXPLAINS` |
| そのほか (動詞の補助) | 60 | `ITAKE`、`GOTO`、`SCORE-UPD` |
| そのほか (パーサー) | 44 | `PARSER`、`SYNTAX-CHECK`、`GET-OBJECT` |
| そのほか (共通のオブジェクト) | 16 | `NOT-HERE-OBJECT-F`、`WATER-F` |
| そのほか (メインループ) | 15 | `GO`、`MAIN-LOOP-1`、`PERFORM`、`D-APPLY` |
| そのほか (マクロ) | 4 | `PROB-1`、`PROB-2` |
| そのほか (時計) | 3 | `QUEUE`、`INT`、`CLOCKER` |
| マクロから作った関数 | 2 | マクロ展開補助 |

### 1.2 モジュールと読み込みの順

メインの `seastalker.py` が、ZIL の `INSERT-FILE` の順に 15 モジュールを `from ... import *` で読み込み、最後に `ZG._link()` と `ZG.GO()` を呼び出します。

| # | モジュール | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---:|---:|---:|---:|---:|---|
| 1 | `seastalker` | 57 | 0 | 0 | 0 | 0 | 入口、`DIRECTIONS` 12 方向定義、`SIZE`/`CAPACITY` プロパティ定義 |
| 2 | `macros` | 246 | 6 | 0 | 0 | 0 | マクロ補助 (`TELL`・`DOBJ?`・`IOBJ?`・`PROB`) |
| 3 | `syntax` | 1362 | 5 | 0 | 0 | 330 | 語彙 (`BUZZ`・`SYNONYM`) と `SYNTAX` 330 個 |
| 4 | `main` | 542 | 16 | 0 | 1 | 0 | `GO`、`INTRO`、`MAIN-LOOP-1`、`PERFORM`、`D-APPLY` |
| 5 | `sub` | 3309 | 88 | 2 | 42 | 0 | 潜水艦 SCIMITAR、機関室、ソナー、Frobton Bay 航行 |
| 6 | `battle` | 795 | 24 | 0 | 4 | 0 | Thorpe との潜水艦戦、武器マウント・照準・発射 |
| 7 | `things` | 468 | 15 | 0 | 14 | 0 | `NOT-HERE-OBJECT-F`、共通アイテム・人物設定 |
| 8 | `dome` | 2138 | 69 | 16 | 47 | 0 | 海底基地 Aquadome 16 部屋、空気供給系、脱出ポッド |
| 9 | `people` | 2704 | 45 | 0 | 22 | 0 | 主人公名の動的入力 (`READ-NAME`)、NPC 8 名の応答ロジック |
| 10 | `places` | 1373 | 48 | 12 | 28 | 0 | 研究所・テストタンク周辺 12 部屋、Computestor、ブレーカー |
| 11 | `global_` | 1765 | 54 | 0 | 66 | 0 | `GLOBAL-OBJECTS` / `LOCAL-GLOBALS` 群 (テレビ電話など) |
| 12 | `clock` | 102 | 3 | 0 | 0 | 0 | 時計と割り込み (`QUEUE`、`INT`、`CLOCKER`) |
| 13 | `parser` | 1594 | 46 | 0 | 0 | 0 | 自然言語パーサー (`PARSER`、`SYNTAX-CHECK`、`GET-OBJECT`) |
| 14 | `verbs` | 3802 | 263 | 0 | 0 | 0 | 標準動詞、スコア (`SCORE-UPD`)、終了 (`FINISH`)、人称活用 |
| 15 | `events` | 1048 | 37 | 0 | 0 | 0 | 自律イベント・会話進行・Greenup 脱走劇・Snark 襲撃 |

### 1.3 部屋 30 室の構成

| 地域 | 部屋数 | 部屋一覧 |
|---|---:|---|
| 研究所 (`places.py`) | 9 | `NORTH-WALL`, `EAST-WALL`, `HALLWAY`, `LAB-STORAGE`, `OFFICE`, `LIMBO`, `SOUTH-WALL`, `WEST-WALL`, `CENTER-OF-LAB` |
| テストタンク周辺 (`places.py`) | 3 | `NORTH-TANK-AREA`, `WEST-TANK-AREA`, `SOUTH-TANK-AREA` |
| 潜水艦 (`sub.py`) | 2 | `SUB` (SCIMITAR), `CRAWL-SPACE` |
| Aquadome (`dome.py`) | 16 | `AIRLOCK`, `AIRLOCK-WALL`, `FOOT-OF-RAMP`, `OUTSIDE-DORM`, `WOMENS-QUARTERS`, `MENS-QUARTERS`, `OUTSIDE-WORKSHOP`, `WORKSHOP`, `DOME-LAB`, `OUTSIDE-COMM-BLDG`, `COMM-BLDG`, `GALLEY`, `OUTSIDE-ADMIN-BLDG`, `BLY-OFFICE`, `DOME-STORAGE`, `CENTER-OF-DOME` |
| **合計** | **30** | |

### 1.4 満点 100 点の内訳と `VALUE` 98 点の整合

`SCORE-MAX` は `100` (`verbs.zil:2660`) です。一方、`VALUE` を持つオブジェクトは 24 個あり合計は **98 点**、さらに戦闘勝利時の `MUNG-TARGET` (`battle.zil:358`) が `SCORE-UPD(5)` で **+5 点** を与えるため、単純合算は `103` 点になります。しかし、実際の最大到達点は **ちょうど 100 点** です。

- **シャロンによるブレーカー破壊の相殺**: `I-SHARON` (`events.zil:122`) でシャロンがテレビ電話のブレーカーを落とした場合、`SCORE-UPD(-3)` で **-3 点** され、その後 `CIRCUIT-BREAKER-F` (`places.zil:482`) で復旧すると `SCORE-OBJ(CIRCUIT-BREAKER)` で **+3 点** されます（純増減 0）。ブレーカーを落とされる前に通話・離脱を済ませた場合は、どちらも発生しません（`98 - 3 + 5 = 100` 点）。
- **Greenup の二重加算**: 証拠を揃えて `ARREST GREENUP` すると `V-ARREST` (`verbs.zil:867`) で `GREENUP` の **5 点**、その後ドッキングタンクの電源を切って拘束 (`GREENUP-CUFF`, `events.zil:685`) すると `GLOBAL-GREENUP` の **5 点** が入り、計 10 点になります。

---

## 2. パーサー内部構造の精密解析 (`parser.py`, Stage 2)

本作は Infocom の入門向け ("junior-level") 作品として位置づけられており、Z-machine Version 3 (`parser.zil`) を基盤としつつも、**プレイヤー名の動的登録 (`READ-NAME` / `NAME?`)、段階的プロンプト簡略化 (`I-PROMPT-1` / `I-PROMPT-2`)、副詞 (`P-ADVERB`) の保存、および明暗判定 `LIT?` の省略 (`LIT = True` 固定)** といった独自設計が導入されています。

### 2.1 バッファとテーブルのメモリ配置

| テーブル / 変数 | サイズ・定数 (`parser.zil`) | 役割 |
|---|---|---|
| `P-INBUF` | `ITABLE('BYTE', 100)` | `READ` が生入力を書き込むバッファ（`OOPS-INBUF` は存在しない） |
| `P-LEXV` | `ITABLE('BYTE', 120)` | 字句解析済みトークン列。`P-LEXWORDS = 1` (語数)、`P-LEXSTART = 1`、`P-LEXELEN = 2` (1 語 = 2 ワード = 4 バイト)、`SIBREAKS = '.,"!?'` |
| 辞書エントリ長・オフセット | `P-WORDLEN = 4`, `P-PSOFF = 4`, `P-P1OFF = 5`, `P-P1BITS = 3` | Z-machine v3 標準の 6 文字辞書配置。`WT?` (`parser.zil:358`) が `PSOFF` の品詞ビットと `P1OFF`/`P1OFF+1` の値を読み出す |
| `P-ITBL` / `P-OTBL` | `TABLE` (長さ 10, `P-ITBLLEN = 9`) | スロット: `P-VERB=0`, `P-VERBN=1`, `P-PREP1=2`, `P-PREP1N=3`, `P-PREP2=4`, `P-PREP2N=5`, `P-NC1=6`, `P-NC1L=7`, `P-NC2=8`, `P-NC2L=9` |
| `P-VTBL` | `TABLE(0, 0, 0, 0)` | 動詞辞書アドレスと `P-INBUF` 上の文字長・開始位置を保持 |
| `P-PRSO` / `P-PRSI` / `P-BUTS` | `P-MATCHLEN = 0` | 解決された直接目的語列・間接目的語列・除外リスト |
| `P-ADVERB` | `scratch` 変数 | `CAREFULLY`, `CLOSELY` (→`carefully` に正規化), `QUIETLY`, `PRIVATELY`, `SLOWLY`, `QUICKLY`, `BRIEFLY` を保持 |

### 2.2 `PARSER` の処理パイプラインと独自拡張

`PARSER` (`parser.zil:154`, `parser.py:213`) の処理は次の順序で進みます。

1. **入力ソースの選択とプロンプト制御**:
   - `P-CONT` が真なら前ターンの連続入力の残り (`THEN` / `.` / `"` の後続) を解析する。
   - 偽なら `P-PROMPT` に応じてプロンプトを出す。初期値 `P-PROMPT = 2` では `"Okay, <FIRST-NAME>, what do you want to do now?"` を出力し、Turn 1 の `I-PROMPT-1` で `1` (`"What next?"`) へ、Turn 10 の `I-PROMPT-2` で `False` (無表示) へ移行する (`parser.zil:140-152`)。
2. **字句走査と動的名前認識 (`NAME?`)**:
   - 辞書にない語 (`WRD == 0`) に対して、`NUMBER?` (`parser.zil:445`) に続けて `NAME?` (`people.zil:101`) を呼び出す。`NAME?` は冒頭の `INTRO` で入力された `FIRST-NAME` / `LAST-NAME` テーブルと照合し、プレイヤーが自分自身の名前を入力しても理解できるようになっている。
   - `ACT?TELL` または `ACT?ASK` の直後の `TO` は `"` (`quote`) に読み替えられ、NPC への命令モード (`QUOTE-FLAG`) に入る。
3. **聞き返し統合 (`ORPHAN-MERGE`) と形容詞のみ名詞句**:
   - `P-OFLAG` が真なら `ORPHAN-MERGE` (`parser.zil:478`) が `P-OTBL` と補完入力を統合する。
   - `GET-OBJECT` (`parser.zil:962`) では名詞がなく形容詞のみ (`(not P-NAM) and P-ADJ`) でも対象が 1 つに絞れれば `I-ASSUME` (`"(I assume the ...)"`) を出力して自動補完する。
4. **構文照合・目的語解決・環境判定**:
   - `SYNTAX-CHECK` (`parser.zil:600`) が `VERBS` テーブルを走査し、`DRIVE1` / `DRIVE2` と `GWIM` で欠落目的語を補完、できなければ `ORPHAN` で聞き返す。
   - `SNARF-OBJECTS` → `SNARFEM` → `GET-OBJECT` が `P-SLOCBITS = -1` (全範囲) → `XBITS` (構文指定範囲) → `GLOBAL-CHECK` (`GLOBAL` プロパティ → `PSEUDO` → `GLOBAL-OBJECTS` → `ROOMS`) の順に探索する。
   - 本作には暗闇の概念がなく、`GO` で `ZG.LIT = True` に固定されるため `LIT?` ルーチンは存在しない。

### 2.3 通常パーサーをバイパスする `READ()` 呼び出し

`Select-String -Path out\seastalker\*.py -Pattern "READ\("` で確認すると、通常パーサー外で `READ()` を呼ぶのは以下の 3 箇所です。

- `people.py:47` (`READ-NAME`, `people.zil:22`): ゲーム開始時の `INTRO` でプレイヤーのファーストネームとラストネーム（各最大 19 文字）を直接読み取る。`RESTART` / `$VERIFY` / `RELEASE` / `RESTORE` だけは先頭語で判定して実行できる。
- `verbs.py:216` (`YES?`, `verbs.zil:164`): NPC の問いかけ等に対する Yes/No 応答を `YES-INBUF` / `YES-LEXV` に直接読み取る。
- `verbs.py:3755` (`FINISH`, `verbs.zil:2695`): ゲーム終了後の `RESTORE` / `RESTART` / `QUIT` 選択ループ。

---

## 3. 世界反映パイプラインと固有サブシステム (Stage 3)

### 3.1 `MAIN-LOOP-1` → `PERFORM` → `CLOCKER`

```mermaid
flowchart TD
    ML["MAIN-LOOP-1 (main.zil:112)"] --> QCTX["会話文脈 QCONTEXT-ROOM != HERE なら QCONTEXT=False"]
    QCTX --> PAR["PARSER() 実行"]
    PAR -->|False| END0["ターン終了 (時計進まず)"]
    PAR -->|True| DISP{"PRSA == V?WALK?"}
    DISP -->|Yes| PF1["PERFORM(V?WALK, PRSO)"]
    DISP -->|No| LOOP["P-PRSO / P-PRSI の各オブジェクトについてループ"]
    LOOP --> PF2["PERFORM(PRSA, OBJ1, OBJ2)"]
    PF2 --> D1["1. NOT-HERE-OBJECT-F"]
    D1 --> D2["2. WINNER の ACTION (Actor)"]
    D2 --> D3["3. LOC(WINNER) の ACTION (M-BEG)"]
    D3 --> D4["4. PRE-* (Preaction)"]
    D4 --> D5["5. PRSI の ACTION"]
    D5 --> D6["6. LOC(PRSO) の CONTFCN"]
    D6 --> D7["7. PRSO の ACTION"]
    D7 --> D8["8. V-* (Actions)"]
    D8 --> MEND["M-FATAL でなく非メタ動詞なら LOC(WINNER) の M-END"]
    MEND --> CLK{"GAME-VERB?() が偽?"}
    CLK -->|Yes| CLOCKER["CLOCKER() 実行: 割り込み処理 + MOVES加算"]
```

- `PERFORM` (`main.zil:289`) は呼び出し冒頭で `(PRSA, PRSO, PRSI)` をローカル変数 `(OA, OO, OI)` に退避し、終了時に復元するため**再入可能**です。
- `GAME-VERB?()` が真となるメタ動詞（`BRIEF`, `VERBOSE`, `SUPER-BRIEF`, `SAVE`, `RESTORE`, `RESTART`, `QUIT`, `SCORE`, `SCRIPT`, `UNSCRIPT`, `VERSION`, `$VERIFY`, `TELL` 等）は `M-END` と `CLOCKER()` をスキップします。
- `CLOCKER` (`clock.zil:82`) は `C-TABLE` (長さ 222、1 エントリ 6 ワード) を走査し、`C-ENABLED? != 0` のエントリについて `C-TICK` が `-1` (毎ターン実行デーモン) または `1` に達した割り込みを発火させます。`CLOCK-WAIT` が真のときは 1 回だけスキップされます（待機系コマンド内の二重加算防止）。

### 3.2 固有サブシステム①：2D 海洋航行・深度管理・自動操縦 (`sub.py`)

SCIMITAR 号 (`SUB`) は 2 次元グリッド座標 `(SUB-LON, SUB-LAT)` と深度 `SUB-DEPTH` (1 単位 = 5 メートル、`SEA-DEPTH = 30` = 150m、`AIRLOCK-DEPTH = 29` = 145m) を持ちます。
- **Frobton Bay (`BAY-TERRAIN`)**: 初期位置 `(2, 9)` から東の防波堤 (`SEA-WALL`) の開口部 (`X == 6` のマス) を抜けると `OPEN-SEA-CODE` が返り外洋 (`SUB-IN-OPEN-SEA = True`) へ出ます。途中で貨物船 (`FREIGHTER`) が航行しており、同座標かつ深度 `< 3` (15m 未満) だと衝突して即ゲームオーバーになります。また `(29, 26)` には岩礁 (`SPIRE-LON`, `SPIRE-LAT`) があります。
- **機関室クロールスペース (`CRAWL-SPACE-F`)**: `VOLTAGE-REGULATOR` は初期状態で `MUNGBIT` (故障) になっており、修理せずに外洋を高速航行すると `CIRCUIT-TEMP` が毎ターン `THROTTLE-SETTING` 分だけ上昇しオーバーヒート警告が出ます。さらに `CRAWL-SPACE` 内で `CAREFULLY` 副詞を付けずに行動すると、**20% の確率**でエンジン軸受を蹴り外して即任務中止、あるいは **20% の確率**で右腕を切って (`GASH` 出現 / `ARM` に `MUNGBIT`) 修理不能になります。
- **外洋と自動操縦 (`AUTO-PILOT-F`)**: 外洋へ出た後は `AUTO-PILOT` をオンにすることで `AQUADOME-DISTANCE = 60` マス先の Aquadome へ自動航行します。

### 3.3 固有サブシステム②：海底戦闘と方位判定 (`battle.py`)

Aquadome で `FINE-GRID` (高精度ソナー) を入手し、アーム (`CLAW`) に兵器 (`BAZOOKA` をスロット 0、`DART` をスロット 1) を装着して再び南東 (`SUB-LON >= 17`, `SUB-LAT <= -17`, `SUB-DEPTH == 29`) へ潜航すると、`I-THORPE-APPEARS` (`battle.zil:447`) が発火し、Jerome Thorpe の Sea Cat (`THORPE-SUB`) と巨大怪獣 `SNARK` に遭遇します。
- 戦闘開始直後は Sharon が Thorpe をレンチで殴って気絶させており、9 ターン後に `I-THORPE-AWAKES` (`battle.zil:624`) で Thorpe が覚醒し `SUB-IN-BATTLE = True` になります。
- Thorpe は毎ターン `I-UPDATE-THORPE` (`battle.zil:106`) で移動・旋回し、`THORPE-SHOOT?` (`STARBOARD-OF-THORPE?` かつ `FORWARD-OF-THORPE?`) が真になるとロケット砲でプレイヤーを即死させます。
- プレイヤー側が `BAZOOKA` で `THORPE-SUB` を撃つには、`STARBOARD-OF-THORPE?`（`THORPE-HLAT * (X - THORPE-LON) - THORPE-HLON * (Y - THORPE-LAT) >= 0`、すなわち Sea Cat の右舷側・Snark の裏側から回り込む位置）へ移動して `AIM BAZOOKA AT THORPE-SUB` → `SHOOT THORPE-SUB` を実行する必要があります。

---

## 4. 因果的ターニングポイントと登場人物視点の考察 (Stage 4)

### 4.1 因果依存グラフ

```mermaid
flowchart TD
    S0["開始: 研究所 (ALARM鳴動)"] --> VP["テレビ電話 ON & 調整 -> Bly の SOS"]
    VP --> SUBPREP["SCIMITAR 準備: CATALYST-CAPSULE 装着 -> 閉鎖 -> REACTOR ON -> TANK 満水 -> GATE OPEN -> ENGINE ON"]
    SUBPREP --> BAY["Frobton Bay 航行 (FREIGHTER 回避 / 必要なら CAREFULLY で VOLTAGE-REGULATOR 修理)"]
    BAY --> SEA["外洋: AUTO-PILOT ON -> Aquadome (IN-DOME-CODE)"]
    SEA --> AIR["DOME 空気枯渇危機 (I-DOME-AIR: 11ターン後発症, 17ターンで全員窒息)"]
    AIR --> FIXAIR["BLY-DESK 下の SPECIAL-TOOL で ACCESS-PLATE 開放 -> ELECTROLYTE-RELAY 修理"]
    FIXAIR --> WEAPON1["MAGAZINE 記事を Horvak に見せる -> DART 作成 & マウント"]
    FIXAIR --> WEAPON2["DOME-STORAGE の BAZOOKA 入手 & マウント"]
    FIXAIR --> POD["ESCAPE-POD-UNIT 設置 -> Greenup が SYRINGE に砒素を仕込む (I-POISON-JAB 罠)"]
    POD --> PROOF["SYRINGE を Horvak に分析させる -> GREENUP-GUILT = True"]
    PROOF --> ARREST["ARREST GREENUP -> BLY-OFFICE で AIRLOCK-ELECTRICITY OFF -> 逮捕完了"]
    WEAPON1 --> GRID["Tip が FINE-GRID 設置 (READY-FOR-SNARK?)"]
    WEAPON2 --> GRID
    GRID --> FINAL["SE 座標 (LON>=17, LAT<=-17, DEPTH=29) -> Thorpe & Snark 遭遇"]
    FINAL --> WIN["Thorpe 右舷へ回り込み AIM & SHOOT BAZOOKA AT THORPE-SUB -> クリア"]
```

### 4.2 不可逆な詰み・即死条件とダイエジェティック視点

| ターニングポイント | コード根拠 | プレイヤー視点（ダイエジェティック分類） |
|---|---|---|
| **1. `CRAWL-SPACE` での `CAREFULLY` 必須** | `sub.zil:595` (`PROB 20` で即任務中止 / 腕負傷) | **物理的・工学的必然**: 稼働中の狭い機関室で乱暴に動けば機械や鋭利な金属で負傷する、という工学常識の表現。 |
| **2. Aquadome 空気供給システム破壊 (`I-DOME-AIR`)** | `dome.zil:494` (`DOME-AIR-BAD?` が 17 に達すると非装着者窒息。ただし Horvak が自動修理する救済分岐あり) | **物理的・工学的必然＋物語的配慮**: 特殊ボルトに専用工具 (`SPECIAL-TOOL` または `UNIVERSAL-TOOL`) を要する設計は現実的。 |
| **3. 脱出ポッドの砒素注射器 (`I-POISON-JAB`)** | `events.zil:698` (`SUB-F` で 9 ターン予約。`SYRINGE` に `MUNGBIT` があると着座後に毒殺即死) | **物語的必然**: 裏切り者がパイロット席の体温センサーに砒素を仕込む暗殺工作。ただし設置後 `examine unit` しないと気づきにくい。 |
| **4. Snark への攻撃（偽の解決策）** | `battle.zil:345` (`SNARK-TRANKED = True` にすると `THORPE-SHOOT?` の遮蔽条件が消滅) | **物語的・戦術的必然**: 巨大生物 Snark 自身が Sea Cat のロケット砲に対する「盾」になっており、無力化すると即座に撃沈されるという戦術的ジレンマ。 |
| **5. `I-SNARK-ATTACKS` 時間切れ** | `main.zil:93` (`250 + RANDOM(250)` ターン後に Snark が再襲来、3 ターンで Aquadome 破壊) | **時間制約**: 最小 250 ターンという余裕はあるが、Aquadome での調査を無限に引き延ばすと時間切れになる。 |

---

## 5. 初見の知的理想行動 vs 必須行動 ＆ 人間ドラマの再構成 (Stage 5)

### 5.1 初見の知的理想行動 vs クリア必須行動のギャップ

| フェーズ | ① 初見情報のみから導かれる知的・理想的行動 | ② コード上でクリアに要求される必須行動 | ③ ギャップの本質 |
|---|---|---|---|
| **研究所での異常対応** | シャロンに連絡してテレビ電話の異常や研究所の警備を確認し、すぐ潜水艦へ乗り込む。 | 急ぐ場合でも、シャロンが `HALLWAY` でブレーカーを落とす (`I-SHARON`) 前後を確認し、落ちた場合は `CIRCUIT-BREAKER` を閉じてから通話・出発する。 | **時間トリガー**: シャロンが `I-SHARON-TO-HALLWAY` (6 ターン) で移動して妨害工作を行うため、初見では「なぜ突然回線が切れたのか」を `COMPUTESTOR` で調べる手順が挟まる。 |
| **機関室の修理** | オーバーヒートを防ぐため、機関室に入ってすぐ `fix voltage regulator` と入力する。 | 必ず `fix voltage regulator carefully` のように `CAREFULLY` を付ける（または修理せず低速で抜ける）。 | **パーサー仕様（副詞判定）**: `P-ADVERB == WORD('carefully')` を明示しないと 20% の確率で即ゲームオーバーまたは腕負傷になる。 |
| **Snark との対決** | 怪獣 Snark を無力化するために、Horvak に作らせた麻酔銃 (`DART`) や `BAZOOKA` を Snark に撃つ。 | Snark には絶対に撃たず、Thorpe の Sea Cat の右舷へ回り込んで `BAZOOKA` を `THORPE-SUB` に撃つ。 | **物語的逆説**: 「怪獣を倒す／眠らせる」という表向きの目的をそのまま実行すると盾を失って敗北する。 |
| **裏切り者逮捕** | 怪しい人物を問い詰めて自白させ、その場で拘束する。 | `SYRINGE` を Horvak に分析させて `GREENUP-GUILT` を立て、`ARREST GREENUP` 後に `BLY-OFFICE` で `AIRLOCK-ELECTRICITY` を切る。 | **イベント連鎖**: 証拠フラグ (`GREENUP-GUILT`) なしでは逮捕できず、逮捕後もドッキングタンク電源を切る 2 段階手順が必須。 |

### 5.2 作品内で行われていた行為と人間ドラマの再構成

- **過去軸（ゲーム開始前に行われていた行為）**:
  - 海洋生物学者 **Jerome Thorpe** は、Aquadome 周辺の貴重な鉱物資源 (`ORE-NODULES`) を独占するため、合成巨大生物 **Snark** を創り出し、ソナー信号で誘導して Aquadome を襲撃させる計画を立てた (`SHARON-EXPLAINS`, `battle.zil:530`)。
  - 研究所の助手 **Sharon Kemp** は Thorpe の婚約者・協力者を装いながら、実際には彼の野望を阻止しようと内部から妨害工作を行っていた。ゲーム開始直前に SCIMITAR から `CATALYST-CAPSULE` を抜き取り、さらに研究所のブレーカーを落としたのも、主人公を危険な出航から遅らせる（あるいは計画を狂わせる）ための彼女なりの策だった。
  - 一方、Aquadome 内部ではダイバーの **Bill Greenup** が Thorpe に買収され、Aquadome のソナー装置に `BLACK-BOX`（Snark 誘引装置）を仕掛け、空気供給系のリレー (`ELECTROLYTE-RELAY`) を緩め、さらに主人公が到着した後は脱出ポッド装置 (`ESCAPE-POD-UNIT`) の下に体温センサーと砒素入り注射器 (`SYRINGE`) を仕込んで主人公の暗殺を図った。

- **現在軸（ゲーム進行中にリアルタイムで起きるドラマ）**:
  - 主人公と相棒 **Tip Randall** は、Zoe Bly 司令官からの SOS を受けて SCIMITAR で出航し、Aquadome での窒息危機と暗殺未遂を乗り越えて Greenup の裏切りを暴き、ドッキングタンクに閉じ込めて逮捕する。
  - 最終決戦では、人質（兼・内通者のふりをしていた）Sharon が自らレンチで Thorpe を殴り倒してソナーフォンの主導権を奪い、Snark の誘導原理（右舷側のソナー発信器に反応すること）を主人公へ伝達する。Thorpe が目を覚ましてロケット攻撃を仕掛けてくる中、主人公は Snark を盾にしつつ Sea Cat の動力ポッドをバズーカで撃破し、Aquadome と海底の平和を守り抜く。
