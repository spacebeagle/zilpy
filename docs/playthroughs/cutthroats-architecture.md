# Cutthroats (Python 版) の内部構造と因果解析

ZilPy が *Cutthroats* の ZIL ソース (`cutthroats/`) から生成した Python 版 (`out/cutthroats/`) を、静的構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン（時間管理・自律 NPC 移動・水中サバイバル・金属探知機）・クリアを阻む因果的ターニングポイント・初見の理想行動と人間ドラマの観点から詳細に解説します。

- **ネタバレ注意:** 2 つのランダムシナリオ（沈没船 1 / 沈没船 2）の攻略手順、裏切り者（Weasel）の告発条件、不可逆な詰み・即死条件、エンディング分岐まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）にまとめています。
- **元の ZIL の位置:** `parser.zil:147` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/cutthroats/zilmap.json` から対応を引けます。

---

## 1. 全体像 (Stage 1: 静的棚卸し)

### 1.1 規模

`python tools/analyze_game.py out\cutthroats` による機械的集計は以下のとおりです。

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 14 |
| ルーチン | 751 |
| 部屋 | 68（島 29 + 船舶 22 + 海底・沈没船 17） |
| オブジェクト (部屋以外) | 155 |
| 構文 (`SYNTAX`) | 323（動詞の語 144 個） |
| 割り込みの `QUEUE` 登録箇所 | 84（割り込みルーチン `I-*` は 39 個） |
| グローバル変数・定数 (`ZilGlobal.py`) | 312 |
| 満点 (`RATING-MAX`) | 250 点（`VALUE` 合計 55 点 / 3 箇所、`TVALUE` 0 点 + イベント・行動加点） |

ルーチン 751 個の役割別内訳（`tools/analyze_game.py` による自動分類）:

| 役割 | 数 | 例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 176 | `V-BUY`, `V-DIVE`, `V-LATITUDE`, `V-WAIT` |
| 事前アクション (`PRE-*`) | 34 | `PRE-PUT`, `PRE-BUY`, `PRE-TELL`, `PRE-BOARD` |
| オブジェクトのアクション | 128 | `JOHNNY-F`, `ENVELOPE-F`, `SAFE-F`, `GLASS-CASE-F`, `FALLEN-BUNK-F` |
| 部屋のアクション | 49 | `SHANTY-F`, `BANK-F`, `OUTFITTERS-HQ-F`, `WRECK-1-F` |
| 割り込み (`I-*`) | 39 | `I-FIRST-MEETING`, `I-SECOND-MEETING`, `I-THIRD-MEETING`, `I-EQUIP`, `I-BOAT-TRIP`, `I-AIR-SUPPLY` |
| パーサー (`parser`) | 50 | `PARSER`, `NUMBER?`, `SYNTAX-CHECK`, `GET-OBJECT`, `LIT?` |
| メインループ (`main`) | 11 | `GO`, `MAIN-LOOP`, `PERFORM`, `GAME-COMMAND?` |
| 時計 (`clock`) | 6 | `QUEUE`, `INT`, `CLOCKER`, `WATCH-UPDATE` |
| 共通のオブジェクト (`globals`) | 36 | `NOT-HERE-OBJECT-F`, `DETECTOR-NOISE` |
| 動詞の補助 (`verbs`) | 65 | `RATING-UPD`, `JIGS-UP`, `FINISH`, `YES?` |
| マクロ・マクロ生成関数 | 5 | `macros` 内 3 + 自動展開 2 |
| そのほか（移動エンジン・イベント等） | 152 | `IMOVEMENT`, `ESTABLISH-GOAL`, `OCEAN-BOTTOM-FCN`, `ROUGH-JUSTICE` |

### 1.2 モジュールと読み込みの順

メインの `cutthroats.py` が ZIL の `INSERT-FILE` 順に 14 モジュールを読み込みます。

| # | モジュール | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---|---|---|---|---|---|
| 1 | `cutthroats` | 64 | 0 | 0 | 0 | 0 | エントリ・プロパティ既定値 |
| 2 | `macros` | 225 | 5 | 0 | 0 | 0 | マクロ定義 (`TELL`, `ENABLE`, `DISABLE` 等) |
| 3 | `globals` | 1,953 | 75 | 0 | 52 | 0 | 共通オブジェクト・`DETECTOR-NOISE` |
| 4 | `syntax` | 1,288 | 0 | 0 | 0 | 323 | 語彙 (`DIRECTIONS`, `BUZZ`, `SYNONYM`) と `SYNTAX` 323 件 |
| 5 | `clock` | 151 | 6 | 0 | 0 | 0 | `CLOCKER`・`QUEUE`・`WATCH-UPDATE` |
| 6 | `main` | 585 | 11 | 0 | 0 | 0 | `GO`・`MAIN-LOOP`・`PERFORM`・冒頭テキスト |
| 7 | `parser` | 1,728 | 50 | 0 | 0 | 0 | 自然言語パーサー（金額・時刻パース対応） |
| 8 | `verbs` | 4,007 | 275 | 0 | 0 | 0 | 標準動詞・`V-DIVE`・`V-BUY`・`V-LATITUDE` |
| 9 | `goal` | 721 | 17 | 0 | 0 | 0 | 自律 NPC 移動エンジン (`LINE` / `STATION` / `ATTENTION`) |
| 10 | `island` | 2,767 | 83 | 29 | 45 | 0 | ハードスクラブル島の街・店・銀行・桟橋 |
| 11 | `boat` | 1,630 | 53 | 22 | 19 | 0 | *Mary Margaret* (サルベージ船) と *Night Wind* (トロール船) |
| 12 | `wrecks` | 2,155 | 86 | 17 | 25 | 0 | 海底・沈没船 1 (400ft) / 沈没船 2 (150ft) |
| 13 | `people` | 1,975 | 48 | 0 | 12 | 0 | Johnny / Pete / Weasel / McGinty / 店員らの個別反応 |
| 14 | `events` | 1,579 | 42 | 0 | 2 | 0 | 会合・フェリー・出航・生理欲求・水中事故の割り込み群 |

---

## 2. パーサーの精密解析 (`parser.py`, Stage 2)

*Cutthroats* のパーサーは Z-machine v3 ベース（50 ルーチン）ですが、**金額 (`$500`) と時刻 (`9:30`) の数値解釈**、および **質問文の制限** を備えています。

### 2.1 バッファとテーブルのメモリ配置

| テーブル / 定数 | サイズ・値 | 役割 |
|---|---|---|
| `P-INBUF` | 100 バイト (`ITABLE('BYTE', 100)`) | `READ` が書き込む生入力バッファ |
| `P-LEXV` | 120 バイト (`ITABLE('BYTE', 120)`) | 字句テーブル。`GO` で `PUTB(P-LEXV, 0, 59)` と最大 59 語を設定 (`P-LEXWORDS=1`, `P-LEXSTART=1`, `P-LEXELEN=2`) |
| `SIBREAKS` | `'.,"!?'` | 単語区切り文字 |
| `P-ITBL` / `P-OTBL` | 各 10 ワード (`P-ITBLLEN=9`) | 文構造テーブル（`P-VERB=0`, `P-VERBN=1`, `P-PREP1=2`, `P-PREP1N=3`, `P-PREP2=4`, `P-PREP2N=5`, `P-NC1=6`, `P-NC1L=7`, `P-NC2=8`, `P-NC2L=9`） |
| `P-VTBL` | 4 ワード | 動詞単語情報の退避先 |
| `P-PRSO` / `P-PRSI` / `P-BUTS` / `P-MERGE` / `P-OCLAUSE` | 各 50 ワード (`ITABLE('NONE', 50)`) | 目的語候補・除外・作業バッファ (`P-MATCHLEN=0`) |
| `Y-INBUF` / `Y-LEXV` | 12 バイト / 10 バイト | `YES?` (`verbs.zil:310`) 専用の確認入力バッファ |

### 2.2 辞書エントリと品詞判定 (`WT?`)

Z-machine v3 標準のオフセットを使用します（`parser.zil:92-101`）：
- `P-WORDLEN = 4`
- `P-PSOFF = 4`（品詞ビットマスクのバイトオフセット）
- `P-P1OFF = 5`（第 1 品詞の値スロット）
- `P-P1BITS = 3`（下位 2 ビットマスク）

### 2.3 `PARSER` と `NUMBER?` の特徴的パイプライン (`parser.zil:147, 427`)

1. **入力ソース**: `P-CONT` が残っていれば連続文の続きから、`False` なら `READ(P-INBUF, P-LEXV)` で新規入力を読む。
2. **疑問文フィルタ**: 先頭語が `WHY`, `HOW`, `WHEN`, `IS`, `DID`, `ARE` の場合、即座に拒否し `"WHAT IS ..."` や `"WHERE IS ..."` を使うよう案内して `False` を返す (`parser.py:260-262`)。
3. **金額・時刻の解析 (`NUMBER?`, `parser.zil:427`)**:
   - 各文字を走査し、`':'` (ASCII 58) が含まれれば時刻 (`TIM:SUM`) として `SET-HR` / `SET-MIN` を設定し、`SUM = SUM + TIM * 60`（分単位）へ変換する。
   - `'$'` が含まれれば `P-DOLLAR-FLAG = True` とし、`P-AMOUNT = SUM` を格納して `INTNUM` の `SDESC` を `'amount of money'` に書き換える（`BUY` や `WITHDRAW $500`・`GIVE $450 TO SALESMAN` で使用）。
   - それ以外の数値は `P-NUMBER = SUM` として `INTNUM`（`SDESC = 'number'`）に格納する（`JOHNNY, LATITUDE 40` 等で使用）。
4. **目的語解決 (`GET-OBJECT` / `GLOBAL-CHECK` / `GWIM`)**:
   - `GET-OBJECT` は 2 パス探索（`P-SLOCBITS = -1` で全探索 → 曖昧・0 件なら `XBITS` で再試行 → `GLOBAL-CHECK`）。
   - `GLOBAL-CHECK` (`parser.zil:1239`) は部屋の `GLOBAL`・`PSEUDO`（`M-NAME` 呼び出し付き）・`GLOBAL-OBJECTS` を順に走査する。
   - `LIT?` (`parser.zil:1440`) は部屋の `ONBIT`、および `WINNER` と `HERE` 内の `ONBIT` 光源を `DO-SL(..., 1, 1)` で検査する。
5. **通常パーサー外の `READ()` 箇所**:
   - `FINISH` (`verbs.zil:258`): ゲーム終了時の `RESTART` / `RESTORE` / `QUIT` 選択。
   - `YES?` (`verbs.zil:310`): `V-QUIT` 確認用の `Y-INBUF` / `Y-LEXV` 読み込み。

---

## 3. 世界への反映パイプライン・時間管理・自律 NPC (Stage 3)

### 3.1 `MAIN-LOOP` と `PERFORM` の流れ (`main.zil:82, 366`)

Zork I と異なり `MAIN-LOOP-1` は分離されておらず、`MAIN-LOOP` 自体が 1 ターンを実行します。

```mermaid
flowchart TD
    ML["MAIN-LOOP 開始"] --> P["PARSER() で 1 コマンド解析"]
    P -->|失敗| CONT_F["P-CONT = False にして次ターン"]
    P -->|成功| IT["P-PRSO / P-PRSI 内の IT を P-IT-OBJECT に置換"]
    IT --> DISPATCH["歩行 / 目的語0 / 単数・複数ループで PERFORM() 呼出"]
    DISPATCH --> FATAL{"返り値 == M-FATAL (2)?"}
    FATAL -->|Yes| CLR["P-CONT = False"]
    FATAL -->|No| MEND["LOC(WINNER) の ACTION(M-END) 実行"]
    CLR --> CLK_CHK
    MEND --> CLK_CHK{"GAME-COMMAND? または 引数なし TELL?"}
    CLK_CHK -->|Yes| SKIP["CLOCKER() スキップ"]
    CLK_CHK -->|No| WAIT_CHK{"I-WAIT-DURATION > 0?"}
    WAIT_CHK -->|Yes| VWAIT["V-WAIT(I-WAIT-DURATION) で自動待機 + I-WAIT-RTN 実行"]
    WAIT_CHK -->|No| CLK["CLOCKER() 実行"]
    VWAIT --> DET["DETECTOR-NOISE() 金属探知機判定"]
    CLK --> DET
```

- **`PERFORM` の優先順位 (`main.zil:366`)**:
  `NOT-HERE-OBJECT-F` → `WINNER` の `ACTION` → `LOC(WINNER)` の `ACTION(M-BEG)` → `PRE-*` → `PRSI` の `ACTION` → `LOC(PRSO)` の `CONTFCN(M-CONT)` → `PRSO` の `ACTION` → `V-*`。最後に `M-FATAL` でなければ `LOC(WINNER)` の `ACTION(M-END)` を呼ぶ。
- **`CLOCKER()` をスキップするメタ動詞 (`GAME-COMMAND?`, `main.zil:321`)**:
  `BRIEF`, `SUPER-BRIEF`, `VERBOSE`, `SAVE`, `RESTORE`, `RESTART`, `QUIT`, `SCRIPT`, `UNSCRIPT`, `$VERIFY`, `VERSION`, `SCORE`, `TIME`、および間接目的語なしの `TELL`。
- **`AGAIN` の実装**:
  `AGAIN-LEXV` テーブルを持たず、`L-PRSA`, `L-PRSO`, `L-PRSI`, `L-WALK-DIR`, `L-WINNER` に直前コマンドの解析結果を保存し、`V-AGAIN` (`verbs.zil:343`) がそれを直接 `PERFORM` に再投入する。

### 3.2 二重時刻管理と腕時計 (`CLOCKER` / `WATCH-UPDATE`, `clock.zil:68, 102`)

本作の時刻は **8:00 AM (`PRESENT-TIME = 480`)** から始まり、2 つの仕組みで表示されます：
1. **内部絶対時刻 `PRESENT-TIME`**: `CLOCKER` ごとに `+1` 分（1440 で 0 にラップ）。
2. **ステータス行連動 `WATCH-UPDATE`**:
   - プレイヤーが腕時計 (`WATCH`) を所持している場合：`SCORE = WATCH-SCORE`（時 0〜11）、`MOVES = WATCH-MOVES`（分 0〜59）を代入し、Z-machine ステータス行に時刻（例 `8:05`）として表示する。
   - **腕時計を外している場合**: `SCORE = 111`, `MOVES = 99` がセットされる。
   - また `I-UNWOUND` により、20 分後（以降は巻いてから 1500 分後）に時計が止まり `WATCH-WOUND = False` になる。

### 3.3 自律 NPC 移動・視界・注目エンジン (`goal.py`)

`START-MOVEMENT` (`goal.zil:456`) により、5 人（`MCGINTY`, `JOHNNY`, `PETE`, `WEASEL`, `DELIVERY-BOY`）の移動タイマーと、毎ターン動く `I-FOLLOW` / `I-ATTENTION` が起動します。
- **`LINE` / `STATION` 経路探索**: 島・船・海底の各部屋には路線番号 `LINE` と接続駅 `STATION` が設定されており、`ESTABLISH-GOAL(PERSON, GOAL)` が目的部屋へ向かう 1 歩ごとの経路を決定する。
- **`ATTENTION`（注目タイマー）**: プレイヤーが NPC に話しかけたり `GRAB-ATTENTION` を呼ぶと `ATTENTION` に猶予ターンが入り、その間 NPC は移動を一時停止する。`I-ATTENTION` が毎ターン減算し、0 になると移動を再開する。
- **`I-DISGUSTING-WEASEL-KLUDGE` (`events.zil:103`)**: 開始 35 ターン後、Weasel がプレイヤーの通帳 (`PASSBOOK`) を盗んでいなければ、強制的に `SHANTY` へ向かわせて第 1 回会合を成立させる安全弁。

### 3.4 固有サブシステム

1. **金属探知機 (`DETECTOR-NOISE`, `globals.zil:912`)**:
   - 毎ターン `MAIN-LOOP` 末尾で呼ばれる。電源オン (`DETECTOR-ON` & `DETECTOR-POWERED`) かつプレイヤーと同空間にあると、現在部屋の `COUNT-METAL(H) + DESCFCN` と隣接部屋の半分の合計値に応じ、5 段階（`occasionally` / `slowly` / `moderately` / `quickly` / `extremely fast`）でクリック音を鳴らす。
2. **ボイルの法則に基づく SCUBA 空気消費 (`I-AIR-SUPPLY`, `events.zil:1590`)**:
   - 水中（気密室 `WRECK-5` 未浸水時を除く）では毎ターン `AIR-LEFT` が `(DEPTH + 33) / 44`（切り捨て）ずつ減少する。水深 50ft で毎ターン 1、100ft で 3、150ft で 4 消費するため、深場に長居すると急激に酸欠死する。
3. **水濡れ破壊 (`V-DIVE`, `verbs.zil`)**:
   - 潜水時、所持している紙類（`PASSBOOK`, `DIVING-BOOK`, `NOTE`, `BOOK`, `ENVELOPE`）および開いた状態の電池（`BATTERY`, `DRY-CELL`）に即座に `RMUNGBIT` が立ち、使用不能になる。

---

## 4. 因果的ターニングポイントと障壁解析 (Stage 4)

### 4.1 進行ゲートと不可逆ソフトロック一覧

| 段階 | 障壁 / 条件 | コード根拠 | 失敗時の結果・ソフトロック |
|---|---|---|---|
| 開始〜08:55 | 第 1 会合 (`I-FIRST-MEETING`) | `events.zil:112`, `island.zil:1850` | `PASSBOOK` を部屋に置くと Weasel が盗み第 1 会合に来ず詰み。`BLOOD-ALCOHOL > 10`（飲酒）でも交渉決裂。08:59 までに `YES` と言わないと破談 |
| 〜09:45 | 第 2 会合 (`I-SECOND-MEETING`) | `events.zil:289` | 灯台前 (`WINDING-ROAD-1`) で実施。McGinty が `WINDING-ROAD-1/2` にいると Weasel に刺殺 (`JIGS-UP`)。ここで `WRECK-FOUND = RANDOM(2)` が確定（1=金貨→船1 / 2=皿→船2） |
| 09:00〜10:45 | 銀行と第 3 会合 (`I-THIRD-MEETING`) | `island.zil:2222`, `events.zil:391` | 09:00 開店の銀行で $500+ を引き出さずに Point Lookout へ行くと 5 ターン後（または 11:15 過ぎ）に崖から突き落とされ即死。McGinty が `OCEAN-ROAD-3` にいても即死。船種質問（200ft 超か？）を誤ると目的地に潜れない |
| 11:00 前後 | 装備調達 (`I-EQUIP`) | `events.zil:477` | Outfitters 内に **McGinty がいる間に `BUY` / `RENT` すると** `MCGINTY-KNOWS = True` となり、先に船を借りられて永久詰み。McGinty が退店するまで待つ必要あり |
| 出航前 | 座標・支払い・配送 | `events.zil:665, 733` | `AMT-OWED` を店員に完済し、Johnny に正しい緯度・経度（分）を伝えないと出航しない。島の座標 `(20, 25)` を伝えると即死。範囲外は嵐で遭難死 |
| 乗船〜帰還 | 裏切り者 Weasel の証拠 | `people.zil:545`, `wrecks.zil:81` | McGinty 事務所の `ENVELOPE`（`ID-CARD` 入り）から **カードを抜くと `CLUMSILY-HANDLED = True` となり永久に信用されない**。また **陸上で Johnny に見せると `ROUGH-JUSTICE()` が `FINISH()` を呼び出航中止（実質失敗）**。海上 (`AT-SEA = True`) で見せるか、最初から Weasel と McGinty が接触せず `ENVELOPE` が `INVISIBLE` のままでないと、帰還時に喉を切られて敗北 |
| 沈没船 1 (400ft) | 崩壊ベッド・巨大イカ・チェスト | `wrecks.zil:1034, 1442, 1354` | `WRECK-7/8` の倒れた寝台を `IRON-BAR` で支えないと 2 ターンで空気ホースが潰れ窒息死。`WRECK-12` に 2 ターン留まるとイカに殺される。`WRECK-13` の壊れた梯子は `TREASURE-CHEST` に登らないと届かない |
| 沈没船 2 (150ft) | 金庫・ガラスケース・機雷 | `wrecks.zil:1176, 1216, 1809` | 金庫をドリルで開けると `I-CASE-LEAK` が始まり、10 ターンで切手が水没し無価値化。**気密室 `WRECK-5`（浸水前）以外でケースに穴を開けると即水没**。`WRECK-11` の機雷に触れると爆死（`MAGNET` で引き離して電源を切る） |

### 4.2 因果依存グラフ

```mermaid
flowchart TD
    S["08:00 開始 (BEDROOM)\nPASSBOOK 所持必須"] --> M1["~08:55 SHANTY\n第1会合: YES"]
    M1 --> M2["~09:45 WINDING-ROAD-1\n第2会合: WRECK-FOUND (1 or 2) 確定"]
    M2 --> B["09:00~ BANK\nPASSBOOK で $500+ 引出"]
    B --> M3["10:45 POINT-LOOKOUT\n第3会合: 金提示 & 船種選択"]
    M3 -->|WRECK 1: >200ft=YES| S1["SALVAGER (400ft)"]
    M3 -->|WRECK 2: >200ft=NO| S2["TRAWLER (150ft)"]
    S1 --> EQ["OUTFITTERS-HQ\nMcGinty退店待ち -> 支払い & 装備購入"]
    S2 --> EQ
    EQ --> TRIP["14:30 出航 (I-BOAT-TRIP)\n座標指定 + 荷物受取"]
    TRIP --> EV{"ENVELOPE 状態"}
    EV -->|陸上見せる| BAD1["出航中止 FINISH"]
    EV -->|中身抜く| SL["CLUMSILY-HANDLED 詰み"]
    EV -->|海上 AT-SEA で見せる / 未発覚| DIVE["潜水 (DIVE)"]
    DIVE -->|WRECK 1| W1["400ft: 寝台支え -> チェスト移動&結束 -> 浮上"]
    DIVE -->|WRECK 2| W2["150ft: 金庫ドリル -> WRECK-5で排水&パテ -> 浮上"]
    W1 --> WIN["浮上 & Weasel告発済 -> 勝利 (最大250点)"]
    W2 --> WIN
```

### 4.3 登場人物視点（ダイエジェティック視点）による分類

- **物理的・工学的必然**:
  - 水深に応じた空気消費増（ボイルの法則）、気密室 `WRECK-5` を利用したガラスケースの排水、水中での紙類・露出電池の水没破損、機雷への電磁石利用。
- **物語的・犯罪心理的必然**:
  - 密会場所（酒場→灯台→岬）の段階的秘匿、競合相手 McGinty への徹底した警戒、裏切り者 Weasel の担保（船員手帳入りの封筒）を「人前で開封せず」「航海開始後に船長へ突きつける」心理戦。
- **構造的・システム的不条理**:
  - 封筒から船員手帳を一度でも取り出して確認すると `CLUMSILY-HANDLED` フラグが立って取り返しがつかなくなる仕様や、陸上での告発が即座に遠征中止 (`FINISH`) になる点、また `WRECK-FOUND` が第 2 会合までランダム未定である構造。

---

## 5. 初見の知的理想行動 vs 必須行動 ＆ 人間ドラマ (Stage 5)

### 5.1 初見の知的理想行動 vs 必須行動のギャップ

| フェーズ | 初回情報から導かれる知的で理想的な行動 | コード上で要求される必須行動 | ギャップの本質 |
|---|---|---|---|
| 証拠発見時 | McGinty 事務所で封筒を見つけたら、中身を確かめるため開封して船員手帳を取り出し、すぐ Johnny に報告する | 封筒は **絶対に中身を出さず** 隠しておき、**出航後（`AT-SEA = True`）** に Johnny へ見せる | 「現場で即確認・即報告」という現実の合理的行動が、`CLUMSILY-HANDLED` と陸上の `ROUGH-JUSTICE()` による遠征中止を招くゲーム的逆説 |
| 道具店の買い物 | 資金に余裕があるうちに、店にある便利そうな道具（金属探知機・電磁石・ドリル用電池等）をすぐ買い込む | まず McGinty が退店するのを **無言で待機 (`WAIT`)** し、Johnny の商談完了と `AMT-OWED` 支払いを済ませてから購入する | 店員の `I-EQUIP` タイマーと McGinty 監視フラグが連動しており、先走った準備行動が敵への情報漏洩 (`MCGINTY-KNOWS`) に直結する |
| ガラスケース回収 | 危険な沈没船から脱出し、船上の安全な場所でケースを修理する | 10 ターン以内に、あえて沈没船内の **未浸水の気密室 `WRECK-5`** へ持ち込み、穴を開けて排水し、パテで塞ぐ | 陸や船上まで持っていく時間（浮上・移動）では `I-CASE-LEAK` (10 ターン) に間に合わないため、海中構造の逆利用が必須となる |

### 5.2 作品内で行われていた行為と人間ドラマの再構成

- **過去軸（開始前夜）**:
  - かつての船仲間 **Hevlin** が、伝説の沈没船の正確な位置を記した古書を手に入れ、**Johnny Red** に相談しようと酒場 The Shanty を訪れたが Red は不在だった。
  - 酔った Hevlin はプレイヤーの部屋へ押し掛け、書物を預けて「Red を捜しに行く」と飛び出す。
  - その直後、家の外で **何者か 2 人が揉み合い**、Hevlin は刺殺される。1 人が倒れた Hevlin の身を屈めて何か（サンプルの財宝か手がかり）を探り、もう 1 人の男（後に現場へ駆けつけた者）に追われて逃走した。
- **現在軸（ゲーム中の 1 日と翌日）**:
  - **Johnny Red** は Hevlin の遺志とサンプル品を継ぎ、Pete（料理人・過去に鼠肉シチュー事件で悪評があるが忠実）、Weasel（腕利きの 1 人乗りクルーだが金に汚い）を集め、潜水の腕を見込んでプレイヤーを仲間に引き入れる。
  - 一方、競合業者の **McGinty** は遠征を嗅ぎつけ、借金や報酬を餌に **Weasel を買収** し、担保として Weasel の船員手帳（`ID-CARD`）を社用封筒に保管する。
  - プレイヤーは「どの船がどの深さに眠っているか」を特定し、McGinty の妨害と Weasel の寝返りを封じ、海底の危険を乗り越えて財宝を引き揚げることで、Hevlin の無念を晴らす結末へと至る。
