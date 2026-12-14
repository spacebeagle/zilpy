# Sherlock (Python 版) の内部構造・時間制御・因果／人間ドラマ解析

ZilPy が Infocom のミステリーアドベンチャー *Sherlock: The Riddle of the Crown Jewels* (1987) の ZIL ソース (`sherlock/`, エントリ `gamesound.zil`) から生成した Python 版 (`out/sherlock/`) を、静的構造・XZIP パーサー・秒単位スケジューラ・馬車＆ロンドン都市システム・因果的ターニングポイント・人間ドラマの観点から詳細に解説します。

- **ネタバレ注意:** 6 つの宝石の隠し場所・暗号の解法・モリアーティのアジト突入法・全エンディング条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントの作成に用いた解析計画は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）に準拠しています。
- **元の ZIL の位置:** `parser.zil:2091` のように記載します。生成コードの `# zil:` 注記および `out/sherlock/zilmap.json` から対応を引けます。なお、`sherlock/debug.zil` はソースディレクトリに存在せず（`GL-DEBUG? = False`）、`out/sherlock/gamesound.py` には `# INSERT-FILE 'DEBUG': not transcoded` として記録されています。

---

## 1. 全体像 (Stage 1)

### 1.1 規模

`tools/analyze_game.py out\sherlock` による実測値です。

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 26 |
| ルーチン | 990 |
| 部屋 | 92 |
| オブジェクト (部屋以外) | 222 |
| 構文 (`SYNTAX`) | 631 (動詞の語 211 個) |
| 割り込みの `QUEUE` | 0 (`sched.py` による独自アラーム表 `RT-ALARM-SET-ABS` / `RT-ALARM-SET-REL` を使用) |
| グローバル変数・定数 | 494 |
| `VALUE` の合計 | 78 (29 個、うち一部は非拾得オブジェクトの未使用値。実プレイ満点は **100 点**) |
| `TVALUE` の合計 | 0 (0 個) |

ルーチン 990 個の役割別内訳（`tools/analyze_game.py` の自動分類）:

| 役割 | 数 | 代表例 |
|---|---:|---|
| 動詞のアクション (`V-*`) | 236 | `V-WAIT-FOR`、`V-DRIVE`、`V-PASSWORD`、`V-SWORDFISH` |
| オブジェクトのアクション | 198 | `RT-AC-CH-HOLMES`、`RT-AC-TH-DIAL`、`RT-AC-TH-SAPPHIRE` |
| 部屋のアクション | 92 | `RT-AC-RM-LAIR`、`RT-AC-RM-MARYLEBONE-RD` |
| パーサー | 63 | `RT-PARSER`、`RT-SYNTAX-CHECK`、`RT-GET-OBJECT`、`RT-IS-LIT?` |
| 動詞の補助 | 62 | `RT-TOWER-PASSWORD`、`RT-CURE-ELIZA`、`RT-HANDLE-SCRATCH` |
| マクロから作った関数 | 55 | `MC-T?`、`MC-F?`、`MC-VERB?` 系展開補助 |
| 事前アクション (`PRE-*`) | 17 | `PRE-CALL` 等 |
| そのほか (起動・時計・パズル等) | 267 | `GO`、`RT-MAIN-LOOP`、`RT-ALARM-CHK`、`RT-THAMES-TIDE` |

### 1.2 モジュールと読み込みの順

エントリ `gamesound.py` (`gamesound.zil`) は `VERSION('XZIP')`（Z-machine Version 5）および `REDEFINE = True`、`FUNNY-GLOBALS?`、`FREQUENT-WORDS?`、`COMPACT-VOCABULARY?`、`COMPACT-SYNTAXES?` を宣言し、以下の 26 モジュールを読み込みます。

| # | モジュール | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---:|---:|---:|---:|---:|---|
| 1 | `gamesound` | 439 | 1 | 0 | 0 | 0 | エントリ宣言・`DIRECTIONS`・`PROPDEF`・擬似オブジェクト構文 |
| 2 | `constants` | 1,290 | 1 | 0 | 0 | 0 | 定数・各種メッセージ定数・動詞テーブル (`GL-GAME-VERBS` 等) |
| 3 | `macros` | 931 | 53 | 0 | 0 | 0 | `MC-*` マクロ群とプロパティ既定値 (`VALUE` 等) |
| 4 | `syntax` | 2,285 | 0 | 0 | 0 | 630 | 630 個の `SYNTAX` 定義 |
| 5 | `sched` | 530 | 13 | 0 | 0 | 0 | **秒単位時計 (`GL-TIME`) と 30 枠アラーム表 (`GL-A-ROUT` / `GL-A-TIME`)** |
| 6 | `boot` | 838 | 30 | 0 | 0 | 0 | `RT-MAIN-LOOP`・ステータス行更新・スコア更新・可視/到達判定 |
| 7 | `parser` | 2,747 | 63 | 0 | 0 | 0 | XZIP 対応パーサー (`RT-PARSER`・`RT-PERFORM`・`ISAVE`/`UNDO`) |
| 8 | `other_misc` | 1,223 | 59 | 0 | 1 | 0 | `GO`・`V-WAIT-FOR`・`RT-WINDOW`・`RT-RANK-STR` |
| 9 | `sounds` | 140 | 8 | 0 | 0 | 1 | XZIP 効果音制御 (17 種のサウンド ID、`$SOUND` 構文 1 個) |
| 10 | `hints` | 489 | 13 | 0 | 0 | 0 | 内蔵ヒントシステム (`K-HINTS`) |
| 11 | `verbs` | 4,912 | 303 | 0 | 0 | 0 | 標準動詞アクション (`V-WAIT`・`V-TELL`・`V-PASSWORD` 等) |
| 12 | `people` | 1,631 | 24 | 0 | 27 | 0 | 27 人の人物 (ホームズ・首相・アクバル・モリアーティ・女王等) |
| 13 | `generic` | 340 | 13 | 0 | 0 | 0 | `GENERIC` 曖昧さ解消ルーチン群 (`RT-GN-GEM` 等) |
| 14 | `places3` | 2,073 | 73 | 0 | 0 | 0 | 場所・記述関数群 (後半) |
| 15 | `places2` | 920 | 27 | 0 | 0 | 0 | 部屋アクション・条件付き出口 (`RT-EX-*`)・`RT-AC-RM-LAIR` |
| 16 | `places1` | 1,275 | 0 | 92 | 0 | 0 | ロンドン市内 92 部屋の定義 |
| 17 | `things2` | 3,025 | 129 | 0 | 0 | 0 | 物品アクション (`TH-SAPPHIRE`・`TH-CLUMP-OF-MOSS` 等) |
| 18 | `things1` | 1,726 | 6 | 0 | 134 | 0 | 一般物品 134 個の定義 |
| 19 | `cab` | 834 | 17 | 0 | 5 | 0 | **馬車システム** (`TH-HANSOM-CAB` / `TH-GROWLER-CAB`・距離表) |
| 20 | `tower` | 534 | 13 | 0 | 10 | 0 | **ロンドン塔**サブシステム (`TH-GARNET`・`TH-MACE`・跳ね橋/落とし格子) |
| 21 | `scope` | 287 | 4 | 0 | 4 | 0 | **望遠鏡と露天商** (`TH-TELESCOPE`・値切り `V-HAGGLE`) |
| 22 | `eliza` | 270 | 7 | 0 | 4 | 0 | **コヴェント・ガーデンのイライザ**治療イベント (50% 心拍分岐) |
| 23 | `charles` | 1,036 | 27 | 0 | 5 | 0 | **マダム・タッソー館**・番犬・チャールズ 1 世の蝋人形と松明 |
| 24 | `bank` | 1,008 | 16 | 0 | 8 | 0 | **イングランド銀行**・金庫ダイヤル (`R-R-L-R-R`)・ディオゲネスクラブ |
| 25 | `puzzles` | 1,692 | 66 | 0 | 0 | 0 | 主要謎解き (ホームズ覚醒・ウェストミンスター寺院・伝書鳩・満潮・エーテルガス) |
| 26 | `locals` | 881 | 24 | 0 | 24 | 0 | 24 個の `LOCAL-GLOBALS` (扉・川・塔・墓碑等) |

### 1.3 世界マップの地域構成 (92 部屋)

`places1.py` には `SUBTITLE` がないため、地理的接続と出口から 8 地域に整理できます（合計 92 部屋）。

| 地域 | 部屋数 | 主な場所 |
|---|---:|---|
| 1. ベーカー街 221B | 6 | `RM-221B-BAKER-ST`, `RM-ENTRY-HALL`, `RM-PARLOUR`, `RM-VESTIBULE`, `RM-HOLMES-STUDY`, `RM-HOLMES-BEDROOM` |
| 2. 西ロンドン・蝋人形館 | 11 | `RM-MARYLEBONE-RD`, `RM-MADAME-TUSSAUDS`, `RM-CHAMBER-OF-HORRORS`, `RM-OXFORD-ST`, `RM-KENSINGTON-GARDENS` 等 |
| 3. トラファルガー広場・博物館 | 5 | `RM-TRAFALGAR-SQUARE`, `RM-DIOGENES-CLUB`, `RM-GREAT-RUSSELL-ST`, `RM-BRITISH-MUSEUM`, `RM-MANUSCRIPT-ROOM` |
| 4. ウェストミンスター・官庁街 | 15 | `RM-QUEENS-GARDENS`, `RM-BUCKINGHAM-PALACE`, `RM-PARLIAMENT`, `RM-CLOCK-TOWER`, `RM-SCOTLAND-YARD`, `RM-THE-BLACK-MUSEUM` 等 |
| 5. ウェストミンスター寺院 | 17 | `RM-NAVE`, `RM-SOUTH-AISLE`, `RM-NORTH-CLOISTER`, `RM-POETS-CORNER`, `RM-HENRY-VII-CHAPEL`, `RM-NORTH-CHAPEL-AISLE` 等 |
| 6. テムズ川・川岸 | 7 | `RM-THE-EMBANKMENT`, `RM-THAMES-ONE` 〜 `RM-THAMES-FIVE`, `RM-UPPER-THAMES-ST` |
| 7. シティ・銀行・アジト | 18 | `RM-PINCHIN-LANE`, `RM-SHERMANS-HOUSE`, `RM-THREADNEEDLE-ST`, `RM-BANK-OF-ENGLAND`, `RM-BANK-VAULT`, `RM-LONDON-BRIDGE`, `RM-BAR-OF-GOLD`, `RM-LAIR` 等 |
| 8. ロンドン塔 | 13 | `RM-DRAWBRIDGE`, `RM-BYWARD-TOWER`, `RM-OUTER-WARD`, `RM-JEWEL-ROOM`, `RM-DUNGEON`, `RM-BOWYER-TOWER`, `RM-INSIDE-TRAITORS-GATE`, `RM-OUTSIDE-TRAITORS-GATE` 等 |
| **合計** | **92** | `places1.py` 定義数と完全一致 |

---

## 2. XZIP パーサー内部構造の精密解析 (Stage 2)

*Sherlock* の `parser.py` (`parser.zil`) は **XZIP (Version 5)** 世代のパーサーであり、Zork I〜III (v3) や DEADLINE (1982) から大きく進化しています。

### 2.1 XZIP 辞書オフセットとバッファ配置 (`parser.zil:44-66`)

- **辞書エントリ構造**: v5 (9 文字辞書) に対応するため、オフセットが v3 と異なります。
  - `K-P-LEXWORDS = 1` (`GL-P-P-LEX` のバイト 1 が語数、`PUTB(GL-P-P-LEX, 0, 59)` で最大 59 語)
  - `K-P-LEXSTART = 1`、`K-P-LEXELEN = 2` (1 トークン 2 ワード)、`K-P-WORDLEN = 4` バイト
  - `K-P-PSOFF = 6` (品詞バイトへのオフセット。v3 では 4)
  - `K-P-P1OFF = 7` (第 1 品詞値へのオフセット。v3 では 5)
  - `K-P-P1BITS = 3` (第 1 品詞マスク)
- **文構造テーブル `GL-P-ITBL` (`K-P-ITBLLEN = 9`)**:
  - `K-P-VERB=0`, `K-P-VERBN=1`, `K-P-PREP1=2`, `K-P-PREP1N=3`, `K-P-PREP2=4`, `K-P-NC1=6`, `K-P-NC1L=7`, `K-P-NC2=8`, `K-P-NC2L=9`。
- **`SIBREAKS` (`gamesound.zil`)**: `.,"!?` の 5 文字。

### 2.2 `RT-PARSER` の処理パイプラインと固有機構 (`parser.zil:2091`)

1. **ハードウェア `ISAVE()` / `UNDO` 統合 (`parser.zil:2148-2165`)**:
   - 毎ターンの入力直前に `GL-CAN-UNDO = ISAVE()` を実行して直前状態を自動スナップショット保存します。
   - プレイヤーが `undo` を入力すると `V-UNDO()` が復元し、`ISAVE() == 2` 分岐に入って `V-REFRESH()`・効果音ループ再開 (`CHECK-LOOPING`)・`[UNDO completed.]` 出力後に `continue` でプロンプトを再表示します。
2. **馬車乗車中の自動聞き返しプロンプト (`GL-WHERE-TO-PROMPT?` / `GL-WHERE-TO-ORPH?`)**:
   - 馬車 (`TH-HANSOM-CAB` / `TH-GROWLER-CAB`) に乗ると、プロンプト直前に `"Where to, guv'nor?"` を出し、`RT-ORPHAN-VERB(WORD('drive'), SYMBOL('ACT?DRIVE'))` を仕掛けます。これによりプレイヤーは `to trafalgar square` や単に `bank` と行き先だけを入力でき、`RT-ORPHAN-MERGE()` が `DRIVE` 構文に統合します。
3. **`GO <動詞>` の自動除去と `MARX` 特例**:
   - 先頭が `go` で次語が `PS?VERB` なら `go` を無視します (`go examine ...` 対策)。
   - `BUZZ` 語に加えて `WRD == WORD('marx')` を無害語としてスキップするイースターエッグ（Groucho Marx の合言葉 `Swordfish` にちなむ）が入っています。
4. **構文照合 `RT-SYNTAX-CHECK` (`parser.zil:368`) と `RT-GET-OBJECT` (`parser.zil:1287`)**:
   - `VERBS` テーブルを `(255 - VERB)` で引き、`RT-GET-WHAT-I-MEAN` (GWIM) → `RT-ORPHAN` へ進みます。
   - `RT-GET-OBJECT` は 2 パス探索 (`GL-P-SLOCBITS = -1` → `XBITS`) の後、`GENERIC` プロパティ（`RT-GN-GEM` 等）による曖昧さ自動解消、`TH-NOT-HERE-OBJECT` フォールバックを行います。
5. **昼夜連動の明かり判定 `RT-IS-LIT?` (`parser.zil:1824`)**:
   - `FL-LIGHTED` がある部屋や `GL-ALW-LIT?` に加え、**`FL-INDOORS` がない屋外の部屋は `RT-TIME-OF-DAY()` が非ゼロ（日中）なら自動で明るい**と判定されます。夜間は屋外でも暗闇になり、`GL-SEE-VERBS` に含まれる視覚動詞が `RT-PERFORM` 冒頭で弾かれます。
6. **パーサー乗っ取りの有無**:
   - `Select-String` で全ファイルを検索した結果、`READ(` の直接呼び出しは `parser.py:2431` (`RT-PARSER`) と `other_misc.py:260` (`RT-GET-YES-NO?`) のみで、通常パーサーを乗っ取る部屋はありません。

---

## 3. 世界反映・秒単位スケジューラ・固有サブシステム (Stage 3)

### 3.1 `RT-MAIN-LOOP` と `RT-PERFORM` の実行フロー (`boot.zil:524`, `parser.zil:1857`)

```mermaid
flowchart LR
    P["RT-PARSER()<br/>ISAVE() / 馬車Orphan<br/>P-PRSO / P-PRSI / P-CONT"] --> ML["RT-MAIN-LOOP()<br/>① TH-IT 置換<br/>② 複数展開 & MYCROFT? 特例<br/>③ TOUCH/SEE 視界・到達チェック"]
    ML --> PF["RT-PERFORM(A, O, I)<br/>① WINNER-IS-WIGGINS / WHO自動話者<br/>② HIM/HER/THEM/IT 解決<br/>③ 6段階ディスパッチ + M-END<br/>④ FL-LOSE-IDENTITY 消去"]
    PF -- "GL-GAME-VERBS 以外" --> CLK["RT-UPDATE-MOVES()<br/>RT-UPDATE-CLOCK() (+1分)<br/>RT-ALARM-CHK()"]
    PF -- "WAIT / WAIT-FOR" --> JMP["RT-CLOCK-JMP(H,M,S)<br/>RT-ALARM-CHK(2) (Y/N確認)"]
```

- **メタ動詞スキップ (`GL-GAME-VERBS`)**: `V?DESC-LEVEL`, `V?QUIT`, `V?RESTART`, `V?DIAGNOSE`, `V?INVENTORY`, `V?NOTIFY`, `V?SAVE`, `V?RESTORE`, `V?SCRIPT`, `V?VERSION` の 10 個は `RT-UPDATE-MOVES()`・`RT-UPDATE-CLOCK()`・`RT-ALARM-CHK()` をスキップします。
- **会話・代理操作の特例**:
  - `WINNER-IS-WIGGINS` が真なら `RT-PERFORM` 冒頭で `GL-WINNER = CH-WIGGINS` に切り替えます。
  - `V?WHO`, `V?WHAT`, `V?WHERE`, `V?ASK-FOR-1`, `V?ASK-ABOUT-1` 等で話者が省略された場合、`RT-ANYONE-HERE?()` でその場にいる NPC を自動選択します。
  - `RT-MAIN-LOOP` 内で `GL-WINNER == CH-BUTLER` かつ `holmes` / `mycroft` を指す場合は `MYCROFT? = True` となり、別室の人物に対する視界チェックをバイパスします。
- **`RT-PERFORM` の 6 段階ディスパッチ（再入可能）**:
  `OA/OO/OI/ONP` を退避した上で、① `GL-WINNER(K-M-WINNER)` → ② `W-ROOM(K-M-BEG)` → ③ `PREACTIONS[A]` → ④ `W-LOC(K-M-CANT)` → ⑤ `I-LOC/O-LOC(K-M-CONT)` → `PRSI.ACTION` → `PRSO.ACTION` → ⑥ `ACTIONS[A]` → ⑦ `W-LOC(K-M-END)` の順に呼び出します。

### 3.2 秒単位時計と 30 枠アラームエンジン (`sched.zil`)

*Sherlock* は Zork の `CLOCKER` を使わず、`sched.zil` で **「日・時・分・秒」の 4 バイト時刻 (`K-SEC=0, K-MIN=1, K-HRS=2, K-DAY=3`)** を管理します。

- **初期時刻とタイムリミット (`GO`, `other-misc.zil:602`)**:
  - 開始時刻: `RT-CLOCK-SET(5, 0, 0, 18)` → **1887年6月18日（土）午前 5:00:00**（`K-DOW-BASE = 12` により `(18-12)%7 = 6` = Saturday）。
  - デフォルト歩幅: **1 ターン = 1 分** (`RT-CLOCK-DEF-SET(0, 1, 0)`)。
  - 最終期限: `RT-ALARM-SET-ABS(RT-I-OUT-OF-TIME, 9, 0, 0, 20)` → **6月20日（月）午前 9:00:00**（女王の戴冠祝賀パレード開始時刻。制限時間 **52 時間**）。
- **高精度イベント処理 (`RT-ALARM-CHK`, `sched.zil:365`)**:
  - `GL-A-ROUT`（30 ワード）と `GL-A-TIME`（120 バイト）に最大 30 個のアラームを登録可能。
  - `V-WAIT` / `V-WAIT-FOR` は `RT-CLOCK-JMP(H, M, S)` を呼び、一気に目標時刻へ進めた後、`RT-ALARM-CHK(2)` で通過したアラームを **時刻の早い順に 1 つずつ巻き戻し実行**します。イベントが真を返すと `Do you want to continue waiting? Please press Y or N >` と 1 キー入力 (`INPUT(1)`) を求め、`N` を押すとそのイベントの時刻で待機を停止します。
  - ビッグベンの鐘が鳴る際の `RT-I-SWING-BELL` は **2 秒刻み** (`RT-PARM-SET-3(0, 0, 2)`) でアラームを再登録し、振り子が手前 (`K-BELL-TOWARDS`) に来る瞬間を表現しています。
  - 実行中に `RUN-SMELL-ETHERIUM?` が立つとループを中断して `RT-SMELL-ETHERIUM?()` を発火させます。

### 3.3 作品固有の主要サブシステム

1. **馬車交通システム (`cab.py`)**: `TH-CAB-WHISTLE` を 1 回吹くと 4 輪馬車 (`TH-GROWLER-CAB`、無料)、2 回吹くとハンサムキャブ (`TH-HANSOM-CAB`、初回呼出 `+5` 点) が到着します。`GL-CAB-DIST-TBL`（三角距離行列）でロンドン各拠点間の移動時間と運賃を計算します。
2. **XZIP 効果音 (`sounds.py`)**: 17 種の効果音定数（`S-BEEP`〜`S-FARBEN`、馬車の蹄音フェード `RT-S-CAB-ARRIVES`、イライザの心拍 `S-HEART1`/`S-HEART3`、ファンファーレ `S-FANFARE` 等）を持ちます（ZilPy 変換版では `SOUNDS` が無音スタブ化されています）。
3. **イライザ治療イベント (`eliza.py`)**: コヴェント・ガーデンで倒れたイライザ (`CH-ELIZA-DOOLITTLE`) に対し、`TH-STETHOSCOPE` を装着して心音を聴くと 50% の確率で頻脈 (`AUX1=1` → `TH-ORANGE-PILL`) または徐脈 (`AUX1=2` → `TH-YELLOW-PILL`) が決まります。
4. **ロンドン塔パスワード (`puzzles.py` / `tower.py`)**: ディオゲネスクラブの執事 (`CH-BUTLER`) に `TH-RING` を渡すと、マイクロフトがヘンリー 8 世の 6 人の妃からランダムに 1 つ（`Boleyn`, `Cleves`, `Howard`, `Parr`, `Aragon`, `Seymour`）をパスワード `PASSWORD-ID` に設定して教えてくれます。

---

## 4. 因果的ターニングポイントと登場人物視点の考察 (Stage 4)

### 4.1 勝利までの因果依存グラフ

```mermaid
flowchart TD
    S["開始: 6/18 5:00 ベーカー街<br/>(6:30までにホームズを起こさないと<br/>RT-I-PM-QUITS で即敗北)"] --> W["新聞/首相/塔の話でホームズ覚醒 (+5)<br/>首相から第1の詩 (TH-WESTMINSTER-CLUE)"]
    W --> A["ウェストミンスター寺院で拓本<br/>(クレヨン+紙で3つの墓を拓本)<br/>※6/19 18:01閉門閉じ込め注意"]
    A --> G1["サファイア: ビッグベン<br/>(綿球を耳に詰め、正時に連打して取る)"]
    A --> G2["ルビー: トラファルガー広場<br/>(露天商を2回値切り望遠鏡購入→<br/>シャーマンの伝書鳩に取らせる)"]
    A --> G3["エメラルド: 蝋人形館<br/>(マッチ・ランプ不可! 火のついた<br/>パイプのタバコで松明点火→蝋頭を溶かす)"]
    A --> G4["オパール: ロンドン橋の苔<br/>(満潮時 RT-THAMES-TIDE()==0 に<br/>ボートで直接触れる)"]
    G1 & G2 & G3 & G4 --> B["イングランド銀行<br/>(4宝石で警備員買収+鍵拾得→<br/>聴診器で R-R-L-R-R → 600番箱でトパーズ)"]
    B --> M["拡大鏡で宝石の傷を解読<br/>(指輪入手)→マイクロフトから塔の合言葉"]
    M --> T["ロンドン塔<br/>(鎧を着て鎖を引き脱出路確保→<br/>メイスで酒樽の栓を抜きウィギンズに<br/>ガーネットを取らせる)"]
    T --> L["アヘン窟 Bar of Gold<br/>(合言葉 Swordfish → 帽子を被って<br/>エーテルガス瓶を隠し持ち、アクバルに<br/>ガーネットを見せる)"]
    L --> F["モリアーティのアジト (RM-LAIR)<br/>(息を止めてエーテルガス瓶を割る→<br/>ロープでモリアーティとアクバルを縛る→<br/>王冠の宝石回収)"]
    F --> WIN["バッキンガム宮殿の衛兵に<br/>王冠の宝石を提示 → 勝利!"]
```

### 4.2 機械的抽出で確認された重大な死亡・ソフトロック要因

1. **6月18日 6:30 首相離脱 (`RT-I-PM-QUITS`, `puzzles.zil:365`)**:
   - 開始から 90 分以内にホームズを薬物トランスから目覚めさせないと、首相が絶望して帰宅し新聞に漏洩、辞任してゲームオーバー。
2. **イライザの誤診 (`RT-CURE-ELIZA`, `eliza.zil:195`)**:
   - 聴診器で確認せずに薬（オレンジ／黄色）を当てずっぽうで飲ませ、50% の確率で外れるとイライザが死亡。レストレード警部に調書作成で拘束され時間切れ敗北。
3. **サファイア破壊 (`RT-AC-TH-SAPPHIRE`, `things2.zil:1341`)**:
   - 鐘の舌 (`TH-CLAPPER`) に付いたサファイアを叩いたり物を投げたりすると、縦穴に落ちて砕け `REMOVE` される（クリア不能）。
4. **オパール水没 (`RT-AC-TH-CLUMP-OF-MOSS`, `things2.zil:1505`)**:
   - 満潮 (`RT-THAMES-TIDE() == 0`) 以外の時刻にオール (`TH-OAR-2`) で突いたり物を投げたり撃ったりすると、苔が崩れてオパールが川底へ沈み `REMOVE` される（クリア不能）。
5. **ウェストミンスター寺院の閉門 (`RT-I-LOCKED-IN-END-GAME`, `puzzles.zil:1300`)**:
   - 6月19日 18:01 に寺院内にいると閉じ込められ、翌朝まで出られずゲームオーバー。
6. **アヘン窟の所持品没収と帽子トリック (`RT-AC-CH-AKBAR`, `people.zil:1320`)**:
   - ガーネットを見せてアジトに連行される際、アクバルは所持品（コート・ポケット・耳の栓まで）をすべて没収する。ただし **`TH-WATSONS-HAT` を被っている (`FL-WORN`) 場合のみ、宗教的配慮から帽子の中を探らない**。エーテルガス瓶 (`TH-ETHERIUM-AMPOULE`) を帽子に隠して持ち込まないと、目覚めた後のモリアーティに勝てない。
7. **エーテルガスの即死・拘束罠 (`RT-AC-TH-ETHERIUM-AMPOULE`)**:
   - ガス灯（玄関ホール）、暖炉（書斎）、蝋燭（福音伝道者礼拝堂）など火気のある室内で割ると大爆発して入院・ゲームオーバー。
   - `FL-NO-ETHERIUM` 属性のある公共施設（大英博物館・国会議事堂・バッキンガム宮殿・スコットランドヤード・マダム・タッソー館等）で割ると機密漏洩で逮捕・懲役 20 年エンド。
   - 息を止めずに (`TH-BREATH` に `FL-LOCKED` がない状態で) アジトで割ると自分も気絶し、`RT-DOES-MORIARTY-WIN()` で縛られて敗北。
8. **最終期限 (`RT-I-OUT-OF-TIME`, `puzzles.zil:713`)**:
   - 6月20日 9:00 までに王冠の宝石を宮殿へ届けられないと強制終了。

### 4.3 登場人物視点（ダイエジェティック視点）での分類

| 層 | 該当事象 | 物語内の納得感 |
|---|---|---|
| **物理的・工学的必然** | 蝋人形館の火気厳禁番犬、聴診器での心音・金庫ダイヤル聴取、鐘の音の耳栓、満潮による橋下の苔への到達、重装鎧の体重で落とし格子を上げる仕掛け、火気・密室でのエーテル爆発 | 現実の物理・音響・潮汐・医療知識に根ざしており、ワトソン（医師・軍人）の能力と噛み合っている。 |
| **物語的・儀式的必然** | ホームズを事件の話題で薬物から引き戻す導入、詩の謎によるロンドン名所巡り、マイクロフト（ディオゲネスクラブ）の宮廷人脈、ベイカー街遊撃隊（ウィギンズ）の協力、アクバルの帽子への配慮 | コナン・ドイルの原典設定（*四つの署名*、*空き家の冒険* 等）とヴィクトリア朝の風俗が見事に統合されている。 |
| **構造的・システム的不条理** | 露天商を 2 回値切らないと 1 点＋1 シリングが失われ 100 点満点不能になる点、一部の `VALUE` 値（`LG-PORTCULLIS-DOOR` 5 点など）が実コードで加算されない不整合、サファイアを 1 回でなく複数回 `take` させる仕様 | ゲーム設計上のスコア調整やパーサー制約が透けて見える箇所。 |

---

## 5. 初見の知的理想行動 vs 必須行動 ＆ 人間ドラマの再構成 (Stage 5)

### 5.1 初見の知的理想行動 vs クリア必須行動のギャップ

| フェーズ | 初回情報のみの知的・理想行動 | コード上の必須行動 | ギャップの本質 |
|---|---|---|---|
| **冒頭: ホームズ救出** | 医師としてモルヒネ/コカインの瓶を奪い、体を揺すって起こす | 物理的介入は拒否される。新聞・ロンドン塔・首相の話題で知的興奮を与える (`RT-WAKE-UP-HOLMES`) | 原典的キャラクター性（知的好奇心のみが彼を動かす） |
| **蝋人形館の火種** | 暗い恐怖の部屋対策にランタンとマッチを持って館内に入る | マッチとランタンは犬に嗅ぎつけられる。**火のついたパイプのタバコ**のみ素通りでき、館内の松明に点火する | 番犬ロジックの盲点（`TH-TOBACCO` 例外） |
| **コヴェント・ガーデン** | 倒れた娘にすぐ救急薬を飲ませる、あるいは病院へ運ぶ | 聴診器を着けて心音を聴き、速ければオレンジ・遅ければ黄色の錠剤を選ぶ（50% ランダム） | 医師ロールプレイの強制と即死ペナルティ |
| **アヘン窟〜アジト** | ピストルを持って乗り込み、モリアーティと戦う | 銃も所持品もすべて没収される。**帽子にエーテル瓶を隠し**、息を止めて割り、ロープで 2 人を縛る | 「武器の持ち込み」ではなく「所持品検査の死角」を突くパズル |

### 5.2 二つの時間軸でみる人間ドラマ

- **過去軸（事件発生前）**:
  - ヴィクトリア女王の即位 50 周年（1887 年 6 月、作中では Coronation Day 祝賀として描かれる）を控え、モリアーティ教授は英国政府の威信を失墜させるため、インド人共犯者アクバル（『四つの署名』のアグラの財宝を彷彿とさせる宝石の持ち主）と組み、木曜夜にロンドン塔から王冠の宝石を盗み出した。
  - モリアーティは単に盗むだけでなく、自らの知能を誇示しホームズを弄ぶため、6 つの宝石をロンドン中の名所（ビッグベン、ネルソン記念柱、マダム・タッソー館、ロンドン橋、イングランド銀行、ロンドン塔）に隠し、それぞれに次の手がかりとなる極小の傷と詩を残した。
- **現在軸（6月18日〜20日）**:
  - 物語開始時、ホームズは退屈のあまり薬物に沈んでおり、最初に現場へ飛び出して首相と対峙するのはワトソン自身である。
  - 事件の解決を通じてホームズは再び生気を取り戻すが、最終的にモリアーティの罠にかかってアジトで縛られてしまい、**実際にモリアーティとアクバルを無力化して王冠の宝石を女王のもとへ届けるのはワトソン**である。ラストで女王から「感謝を受けるべきはワトソン医師です」とホームズが語る場面は、本作が「ワトソンが主役のシャーロック・ホームズ譚」として設計されていることの美しい帰結となっている。
