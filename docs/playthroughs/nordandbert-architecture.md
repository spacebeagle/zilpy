# Nord and Bert Couldn't Make Head or Tail of It (Python 版) の内部構造と因果解析

ZilPy が *Nord and Bert Couldn't Make Head or Tail of It* の ZIL ソース (`nordandbert/`、エントリー `j3.zil`) から生成した Python 版 (`out/nordandbert/`) を、構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン・クリアを阻む因果的ターニングポイントの観点から詳細に解説します。

- **ネタバレ注意:** 全 8 章の仕掛けの解き方、不可逆な詰み条件、エンディング条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）にまとめています。
- **元の ZIL の位置:** `parser.zil:506` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/nordandbert/zilmap.json` から対応を引けます。

---

## 1. 全体像 (Stage 1: 静的構成要素の棚卸し)

### 1.1 規模

*Nord and Bert* は Z-machine **Version 4 (EZIP)** を採用し、全 8 章（7 つの独立した短編章 + 最終章 `EIGHT`）から構成される言語遊戯（スプーナリズム、同音異義語、慣用句）アドベンチャーです。従来の `VALUE`/`TVALUE` による宝物得点ではなく、各章オブジェクトが持つ `SCENE-SCORE` / `MAX-SCORE` を `UPDATE-SCORE` で 1 点ずつ加算する構造をとります。

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 15 |
| ルーチン | 747 |
| 部屋 | 41 |
| オブジェクト (部屋以外) | 245 |
| 構文 (`SYNTAX`) | 503 (動詞の語 163 個) |
| 割り込みの `QUEUE` 呼び出し | 50 |
| グローバル変数・定数 | 276 |
| `VALUE` / `TVALUE` 合計 | 0 / 0（全章 `MAX-SCORE` 合計 140 点） |

ルーチンを役割で分けると、次のようになります (`tools/analyze_game.py` による自動分類)。

| 役割 | 数 | 例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 227 | `V-NO-VERB`、`V-BUY`、`V-REVOLVE` |
| オブジェクトのアクション | 216 | `PEARL-F`、`START-OBJ-F`、`DUCK-F`、`LAUREL-F` |
| そのほか | 91 | `GO`、`TRANS-PRINT`、`NO-SUCH`、`UPDATE-SCORE` |
| そのほか (動詞の補助) | 49 | `ACCESSIBLE?`、`META-LOC`、`JIGS-UP` |
| そのほか (共通のオブジェクト) | 49 | `DONT-F`、`PREGNANT`、`MORE-SCORE` |
| そのほか (パーサー) | 46 | `PARSER`、`DOLDRUMS-WORD?`、`SYNTAX-CHECK` |
| 部屋のアクション | 38 | `SHORE-F`、`ATTIC-F`、`KITCHEN-F` |
| 割り込み (`I-*`) | 19 | `I-END-SCENE`、`I-FROST`、`I-MATCH`、`I-CLOCK` |
| 事前アクション (`PRE-*`) | 12 | `PRE-TOUCH`、`PRE-TAKE`、`PRE-PUT` |

### 1.2 モジュールと読み込みの順

メインの `j3.py` が `from ... import *` で 15 モジュールを読み込みます。

| # | モジュール (元の ZIL) | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 中身 |
|---|---|---|---|---|---|---|---|
| 1 | `j3.py` (`j3.zil`) | 64 | 0 | 0 | 0 | 0 | 入口・定数 (`NEW-VOC? = True`)・読み込み順 |
| 2 | `tells.py` (`tells.zil`) | 1,163 | 38 | 1 | 0 | 0 | `GO`、`MAIN-LOOP`、`PERFORM`、`CLOCKER`、`WARNING` 部屋 |
| 3 | `parser.py` (`parser.zil`) | 2,078 | 46 | 0 | 0 | 0 | EZIP パーサー (`amfv` ベース + 慣用句/語句拡張) |
| 4 | `syntax.py` (`syntax.zil`) | 1,960 | 0 | 0 | 0 | 503 | 語彙 (`DIRECTIONS`, `BUZZ`, `SYNONYM`) と 503 構文 |
| 5 | `verbs.py` (`verbs.zil`) | 4,069 | 290 | 0 | 0 | 0 | 標準動詞と `V-NO-VERB`、`V-BUY`、`V-REVOLVE` |
| 6 | `globals.py` (`globals.zil`) | 2,198 | 75 | 1 | 31 | 0 | ハブ `STARTING-ROOM`、章遷移 `START-OBJ-F`、ランク判定 `RANKS-F` |
| 7 | `invis.py` (`invis.zil`) | 347 | 10 | 0 | 0 | 0 | 内蔵 InvisiClues (`V-HINT`、`*-HINTS` 8 章分) |
| 8 | `hazing.py` (`hazing.zil`) | 1,678 | 44 | 6 | 27 | 0 | 第 1 章 *Shake a Tower* (`HAZING`, 満点 26) |
| 9 | `dueling.py` (`dueling.zil`) | 801 | 25 | 6 | 21 | 0 | 第 2 章 *The Manor of Speaking* (`DUELING`, 満点 7) |
| 10 | `aisle.py` (`aisle.zil`) | 1,426 | 37 | 7 | 31 | 0 | 第 3 章 *The Shopping Bizarre* (`AISLE`, 満点 22) |
| 11 | `north.py` (`north.zil`) | 903 | 29 | 5 | 18 | 0 | 第 4 章 *Jack of All Traits* (`JOAT`, 満点 11) |
| 12 | `farm.py` (`farm.zil`) | 1,474 | 46 | 7 | 38 | 0 | 第 5 章 *Buy the Farm* (`FARM`, 満点 19) |
| 13 | `restaurant.py` (`restaurant.zil`) | 1,372 | 55 | 3 | 39 | 0 | 第 6 章 *Eat Your Words* (`RESTAURANT`, 満点 31) |
| 14 | `comedy.py` (`comedy.zil`) | 925 | 27 | 2 | 21 | 0 | 第 7 章 *Playing the Part* (`COMEDY`, 満点 10) |
| 15 | `eight.py` (`eight.zil`) | 852 | 25 | 3 | 19 | 0 | 最終章 *Meet the Mayor* (`EIGHT`, 満点 14) |

---

## 2. パーサー内部処理の精密解析 (`parser.py`、Stage 2)

`parser.py` は冒頭コメントにある通り *A Mind Forever Voyaging* (`amfv`) の EZIP パーサーをベースにしつつ、*Nord and Bert* 固有の**「動詞なし名詞句入力」「否定文 (`don't` / `can't`)」「語順・単語単位の監視 (`DOLDRUMS-WORD?`)」**を実現するための拡張が組み込まれています。

### 2.1 EZIP バッファ・テーブル・辞書オフセット

| テーブル / 定数 | 構造・値 | 役割 |
|---|---|---|
| `P-INBUF` / `RESERVE-INBUF` / `OOPS-INBUF` | `ITABLE('BYTE', 60)` | 生入力文字列バッファと予約・`OOPS` 用退避バッファ |
| `P-LEXV` / `AGAIN-LEXV` / `RESERVE-LEXV` | `ITABLE('BYTE', 120)` | 字句解析結果（`P-LEXWORDS = 1`, `P-LEXSTART = 1`, `P-LEXELEN = 2`, `P-WORDLEN = 4`） |
| `SIBREAKS` | `'.,"'` | 区切り文字 |
| `P-PSOFF` / `P-P1OFF` / `P-P1BITS` | `6` / `7` / `3` | EZIP (9 文字辞書) の品詞バイト位置と値スロット位置 |
| `P-ITBL` / `P-OTBL` | `TABLE` (長さ 10: `0..9`) | `P-VERB(0)`, `P-VERBN(1)`, `P-PREP1(2)`, `P-PREP1N(3)`, `P-PREP2(4)`, `P-NC1(6)`, `P-NC1L(7)`, `P-NC2(8)`, `P-NC2L(9)` |
| `P-PRSO` / `P-PRSI` / `P-BUTS` / `P-MERGE` / `P-OCLAUSE` | `ITABLE('NONE', 50)` | 解決済み目的語リスト（`P-MATCHLEN = 0`） |
| `DOLDRUMS-TABLE` / `DOLDRUMS-WORD-N` | `TABLE` (30 要素) / `0` | `DOLDRUMS` 部屋で既出単語を記録するテーブル |

### 2.2 `PARSER` の特殊フックと慣用句フラグ

`PARSER` (`parser.zil:210` 付近、`parser.py:243`) は標準の `OOPS` / `AGAIN` / `CLAUSE` / `SYNTAX-CHECK` / `SNARF-OBJECTS` / `MANY-CHECK` / `TAKE-CHECK` に加え、以下の独自処理を行います。

1. **`DOLDRUMS-WORD?` による語彙重複監視 (`parser.zil:506`, `parser.py:535`)**:
   現在地 `HERE == DOLDRUMS` のとき、字句ループ内で各単語 `WRD` に対して `DOLDRUMS-WORD?(WRD)` を呼び出します。すでに `DOLDRUMS-TABLE` に記録された単語を再入力すると即座に `"The chasm yawns again. I've heard the word '...' before."` と返してパースを中断します。異なる単語を 30 語 (`DOLDRUMS_WORD_N == 29`) 入力すると強制的に `ID-ROOM` へ戻されます。
2. **`DONT_FLAG` / `ORPHAN_DONT` (`parser.zil:20`, `parser.py:489, 517`)**:
   動詞がまだ見つかっていない状態で `don't` / `dont` を検出すると `DONT = True` を立て、最終的に `ZG.DONT_FLAG` に反映します。聞き返し (`SYNTAX-CHECK`) 中に `DONT_FLAG` が立っていた場合は `ZG.ORPHAN_DONT = True` に引き継がれます。
3. **慣用句識別用フラグ群 (`parser.py:17-31, 439-477`)**:
   - `AND_FLAG`: `,` ではなく単語 `and` が使われたか（例: `cut off your nose and spite your face`）。
   - `PICKED_FLAG`: `picked` が使われたか（`Peter Piper picked a peck of pickled peppers`）。
   - `CANT_FLAG`: `can't` / `cant` が使われたか（`can't teach an old dog new tricks` 等）。
   - `IN_FRONT_FLAG`: `in front` / `down in front` が使われたか。
4. **`MR.` の結合処理 (`parser.py:424`)**:
   直前の語が `mr` で次が `period` (`.`) の場合、文区切りにせず `CHANGE-LEXV` で `mr` に結合します。
5. **動詞なし入力 (`ACT?NOVERB`)**:
   `SYNTAX-CHECK` (`parser.py:1091`) で `P-VERB == 0` の場合は自動的に `ACT?NOVERB` (`V?NO-VERB`) を割り当てます。これが本作の「名詞句だけをタイプして言葉遊びの変換を起こす」中核インターフェースです。
6. **`GET-OBJECT` 内の特例 (`parser.py:1663, 1734`)**:
   - `STONE` と `GRINDSTONE` が曖昧になった場合、自動的に `STONE` を優先します。
   - `SPONGE_FLAG`: `comedy` 章で `sponge`（Bob とスポンジの二重意味）が曖昧になった際の解決用フラグ。
7. **通常パーサー外での `READ(` 呼び出し**:
   `verbs.py:157` (`YES?`) と `verbs.py:179` (`FINISH`) のみが `READ(ZG.P_INBUF, ZG.P_LEXV)` を直接呼び出し、ゲーム中の部屋アクション等でのパーサー乗っ取りはありません（代わりに `ORPHAN-FLAG` と `V-NO-VERB` で 2 ターン会話を処理します）。

---

## 3. 世界反映パイプラインと固有サブシステム (Stage 3)

### 3.1 `MAIN-LOOP-1` → `PERFORM` → `CLOCKER` の全体像

```mermaid
flowchart TD
    IN["プレイヤー入力"] --> P["PARSER()"]
    P -->|False| END0["P-CONT = False / ターン終了"]
    P -->|True| IT["IT を P-IT-OBJECT に置換"]
    IT --> PREG{"HAZING / AISLE で<br/>ALL 以外の複数目的語?"}
    PREG -->|Yes| PW["PREGNANT() で拒否<br/>CLOCK-WAIT = True"]
    PREG -->|No| PERF["PERFORM(PRSA, PRSO, PRSI)"]
    PERF --> MEND["CLOCKER-VERB? かつ 非TELL<br/>→ HERE(M-END)"]
    MEND --> CLK{"WAIT かつ DONT_FLAG?"}
    CLK -->|Yes| SKIP["CLOCKER() スキップ"]
    CLK -->|No| CL["CLOCKER-VERB? なら CLOCKER()"]
```

- **`PREGNANT()` による複数目的語制限 (`tells.py:296`, `globals.zil:2128`)**:
  `HAZING` と `AISLE` の 2 章では同音異義語・スプーナリズムにより名詞の解釈が多義的すぎるため、`ALL` / `EVERYTHING` 以外の複数目的語指定（`take A and B` 等）を `MAIN-LOOP-1` 段階で遮断します。
- **`PERFORM` のディスパッチ優先順位 (`tells.zil:545`, `tells.py:555`)**:
  1. `NOT-HERE-OBJECT` 判定 (`NOT-HERE-OBJECT-F`: `her eyes` → `EYES` 等の動的救済も含む)
  2. `WINNER` の `ACTION`（`PROTAG-JACKHAMMER-F` や各 NPC）
  3. **`DONT_FLAG` 判定 (`DONT-F`, `globals.zil:2146`)**: `"don't cry over spilt milk"` と `"don't buy a pig in a poke"` 以外の `don't ...` をここで捕捉して無効化（`don't wait` は `"Time doesn't pass..."` を出力し、`MAIN-LOOP-1` 側で `CLOCKER()` もスキップ）
  4. `LOC(PROTAGONIST)` の `M-BEG`
  5. `PREACTIONS` (`PRE-*`)
  6. `PRSI` の `ACTION` (`NOW_PRSI = True`)
  7. `PRSO` の `ACTION` (`NOW_PRSI_KLUDGE()` で `NOW_PRSI = False` に戻してから呼ぶ)
  8. `ACTIONS` (`V-*`)

### 3.2 固有サブシステム①：変換エンジン (`TRANS-PRINT` / `V-NO-VERB`)

本作の多くのオブジェクトは **2 つの姿（`OLDBIT` の有無）** を持ちます（例：`house` ⇔ `head louse`、`gritty pearl` ⇔ `pretty girl`、`pan of keys` ⇔ `can of peas`、`brat` ⇔ `bratwurst`、`ants` ⇔ `aunts`）。

1. プレイヤーが動詞なしで `PRETTY GIRL` 等と入力すると、`V?NO-VERB` で `PEARL-F` が呼ばれます。
2. `NO-SUCH` (`globals.zil:1874`) が `gritty girl` や `pretty pearl` のような誤った組み合わせを弾きます。
3. `TRANS-PRINT(OBJ, OLD_WORD)` (`globals.zil:1956`) が `OLDBIT` を反転し、`OLD-TO-NEW` または `NEW-TO-OLD` テキストを出力し、初回変換（`not TRANSFORMED`）なら `UPDATE-SCORE()` を呼んで `TRANSFORMED` を立てます。
4. その後 `V-NO-VERB` (`verbs.zil:1609`) に制御が戻り、`TRANS_PRINTED == True` ならそのまま終了します。変換でなく `ORPHAN-FLAG` が立っている場合（`CELLAR`, `NEEDLE`, `SMOCK`, `SHOULDER`, `LOUIS-CHAIR` 等）は対応する動詞へ自動転送され、それ以外は `V-EXAMINE` へフォールバックします。

### 3.3 固有サブシステム②：8 章構造と `RANKBIT` ゲート

- ハブ `STARTING-ROOM` ("Beginning") から `START-OBJ-F` (`globals.zil:966`) 経由で 7 つの章へ任意の順に移動できます。
- 章内の進行には 2 種類の終了条件があります：
  - **ストーリー達成による早期終了あり（5 章）**: `HAZING`（Shining Door 解錠）、`DUELING`（`revolve attic`）、`AISLE`（`buy`）、`JOAT`（人魚救出）、`RESTAURANT`（`gore ox`）。目標達成時に `QUEUE(I-END-SCENE, 1)` が登録され、満点未満でも `MORE-SCORE` により `RANKBIT` が付与されます。
  - **満点到達のみが終了トリガー（2 章）**: `FARM` (19/19) と `COMEDY` (10/10)。`UPDATE-SCORE` で `SCENE-SCORE == MAX-SCORE` になったときのみ `QUEUE(I-END-SCENE, 1)` が発火します。
- `STARTING-ROOM` で `meet mayor` を実行すると、`RANK-TABLE` の 7 章すべてに `RANKBIT` が立っているかを `TO-MAYOR?` (`globals.zil:1248`) が検査します。未取得章のランク名を答える `RANKS-F` に正解することでも `RANKBIT` を得る設計（既プレイ者向けの章スキップ機構）になっています。

---

## 4. 因果的ターニングポイントと登場人物視点 (Stage 4)

### 4.1 死亡・不可逆ソフトロックの抽出

`JIGS_UP`、`REMOVE`、`I-END-SCENE`、`WON_GAME` の全検索により確認された危険箇所は以下のとおりです。

| 章 | 箇所・ルーチン | 現象 | 種別 | 因果分類 |
|---|---|---|---|---|
| 共通 | `ME-F` (`globals.py:1445`) | `kill me` / `mung me` で即死 (`Done.`) | 即死 | 構造的・システム的不条理 |
| `HAZING` | `HOUSE-F` (`hazing.py:332`) | 雲の上で `lead house` のままにする／戻すと雲を突き抜けて落下死 | 即死 | 物理的必然（質量）＋言葉遊び |
| `HAZING` | `I-CLIENT` (`hazing.py:1303, 1309, 1326`) | 巨人／Client に一定ターン（4〜7 ターン）猶予内に解決しないと圧死・縫い付け死 | 即死 | 物語的・神話的必然 |
| `HAZING` | `BLUSHING-CROW-F` (`hazing.py:1502`) | カラス関連で `Pow!` 即死 | 即死 | 言葉遊び的必然 |
| `JOAT` | `I-FROST` (`north.py:544, 557`) | `SLEEVES` 未着用で 5 ターン経過すると凍死。着用中でも 5 ターンで雪崩死 | 即死 | 物理的・工学的必然 |
| `RESTAURANT` | `I-PAN` (`restaurant.py:1220`) | フライパンに飛び込んだ後、6 ターン以内に `jump into fire` しないと焼死 | 即死 | 物理的・工学的必然 |
| `RESTAURANT` | `I-DEVICES` (`restaurant.py:1336`) | 火から出た後、5 ターン以内にコックの元から対処しないとミンチ死 | 即死 | 物語的必然 |
| `COMEDY` | `I-MATCH` (`comedy.py:151`) | `light match` 後 **4 ターン**で `MATCH` が燃え尽きて `REMOVE(MATCH)` される。靴に入れる前に燃え尽きると **10/10 点到達不能（永久ソフトロック）** | **永久詰み** | 物理的必然（燃焼）×満点必須仕様 |

### 4.2 クリアまでの因果依存グラフ

```mermaid
flowchart TD
    HUB["STARTING-ROOM (Beginning)"] --> C1["HAZING (26点 / 早期終了可)"]
    HUB --> C2["DUELING (7点 / 早期終了可)"]
    HUB --> C3["AISLE (22点 / 早期終了可)"]
    HUB --> C4["JOAT (11点 / 早期終了可)"]
    HUB --> C5["FARM (19/19点 必須)"]
    HUB --> C6["RESTAURANT (31点 / 早期終了可)"]
    HUB --> C7["COMEDY (10/10点 必須 / MATCH詰み注意)"]
    C1 & C2 & C3 & C4 & C5 & C6 & C7 -->|"7章すべて RANKBIT"| MAYOR["EIGHT: Meet the Mayor (14点)"]
    MAYOR -->|"Duck→Mayor, Horn, Linen, Blessing"| SIGN["give decree to mayor (WON_GAME = True)"]
    SIGN -->|"sit on laurels"| WIN["Key to the City / FINISH()"]
```

---

## 5. 初見の知的理想行動 vs 必須行動 ＆ 人間ドラマ (Stage 5)

### 5.1 初見の知的理想行動とのギャップ

| フェーズ | 初見の知的理想行動 | コード上要求される必須行動 | ギャップの本質 |
|---|---|---|---|
| **名詞の操作** | 「家を調べる」「真珠を取る」など通常の動詞＋名詞コマンドを試す | `head louse`、`pretty girl`、`red fox`、`mousse`、`pie`、`lame duck` など**動詞なしで新名称を宣言**し `V-NO-VERB` → `TRANS-PRINT` を発火させる | 現実の物理操作ではなく「名指しによる現実改変」という本作固有の文法規約 |
| **肯定・否定の選択** | 善行として「ミルクをこぼして悲しむ」「豚を買う」「待つ」を行う | `don't cry over spilt milk`、`don't buy a pig in a poke` など **`don't` を前置した慣用句**を入力する（通常コマンドは `DONT-F` が弾くが 2 つの慣用句のみ通過） | 慣用句の文字通りの字句照合というシステム仕様 |
| **章のクリア条件** | 全パズルを解いて満点を目指す（または最短で脱出する） | `FARM`(19点) と `COMEDY`(10点) は**全項目達成が必須**だが、他の 5 章は中核イベント達成で `I-END-SCENE` が発火し `RANKBIT` を得られる | 章ごとの終了トリガー設計の非対称性 |
| **最終章の勝利** | 市長に条例 (`DECREE`) に署名させたらクリアと思う | 署名させて `WON_GAME = True` になった後、さらに **`rest on my laurels`（月桂樹に座る）** を実行して初めて `FINISH()` に到達する | 最後の最後まで「慣用句を実行する」というテーマ的一貫性 |

### 5.2 作品内で行われていた行為と人間ドラマの再構成

- **過去軸（開始前の Punster の異変）**:
  `GO` (`tells.zil:86`) の UPI 通信記事が語る通り、小さな町 Punster を襲った「言語の疫病」により、日常の動作が使い古された慣用句や言葉遊びに縛られ、農家は畑を耕せず（McCleary 農場）、スーパーの客はパニックで逃げ出し、有力者の娘は森で失踪した。一方、市長 Jimmy "Fat Baby" Kazooli は自身の汚職（`SKELETON` in the closet、`DIRTY LINEN`）と政治的停滞（`LAME DUCK`）から浴槽に引きこもり、行政が麻痺していた。
- **現在軸（主人公の介入）**:
  主人公は市民行動委員会（Citizens' Action Committee）の依頼を受け、7 つの現場で言語のねじれを逆手に取って事態を収拾し（娘を救い、農場を再建し、人魚を温め、料理人の暴走を止め、親戚との不条理なコメディを乗り切り）、その経験値（7 つの称号 `RANKBIT`）を携えて市長のもとへ乗り込む。市長の秘密と汚名を「言葉通りに」始末してやることで、ついに言葉遊びを禁止する条例に署名させ、町に平穏を取り戻す。
