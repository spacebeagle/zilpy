# Infidel (Python 版) の内部構造と因果解析

ZilPy が Infocom *Infidel* の ZIL ソース (`infidel/`) から生成した Python 版 (`out/infidel/`) を、構成要素の棚卸し（Stage 1）、パーサー内部構造（Stage 2）、世界反映パイプラインと固有サブシステム（Stage 3）、因果的ターニングポイントと登場人物視点（Stage 4）、初見の知的理想行動とのギャップおよび人間ドラマの再構成（Stage 5）の観点から詳細に解説します。

- **ネタバレ注意:** 仕掛けの解き方、不可逆な詰み条件、エンディングの真相まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）に基づいています。
- **元の ZIL の位置:** `parser.zil:128` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/infidel/zilmap.json` から対応を引けます。

---

## 1. 全体像（Stage 1: 静的構成要素の棚卸し）

### 1.1 規模

`python tools/analyze_game.py out\infidel` による機械的棚卸しの結果は以下のとおりです。

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 17 |
| ルーチン | 445 |
| 部屋 | 77 |
| オブジェクト (部屋以外) | 169 |
| 構文 (`SYNTAX`) | 297 (動詞の語 132 個) |
| 割り込みの `QUEUE` 登録箇所 | 11 (割り込みルーチン 8 種) |
| グローバル変数・定数 | 255 |
| `VALUE` の合計 | 65 (10 個：通常 9 個で 85 点、`CRUMBLED-BOOK` が -20 点) |
| `TVALUE` の合計 | 0 (0 個) |
| 満点 (`SCORE-MAX`) | 400 点 |

ルーチン 445 個の役割別内訳は次のとおりです。

| 役割 | 数 | 例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 167 | `V-TAKE`、`V-DIG`、`V-COMPARE` |
| オブジェクトのアクション | 101 | `BEAM-FCN`、`SCARAB-CHECK-FCN`、`WEAR-RING-FCN` |
| そのほか (動詞の補助) | 41 | `ITAKE`、`GOTO`、`BREAK-SEAL` |
| そのほか (パーサー) | 38 | `PARSER`、`SYNTAX-CHECK`、`GET-OBJECT` |
| そのほか | 33 | `DESERT-TO-TABLE`、`STATUE-OPPOSITE?`、`ENDING` |
| 事前アクション (`PRE-*`) | 22 | `PRE-TAKE`、`PRE-BURN`、`PRE-POUR-ON` |
| 部屋のアクション | 16 | `DESERT-EXIT-FCN`、`BURN-THE-BARGE`、`CLOSE-DEM-DOOAHS` |
| 割り込み (`I-*`) | 8 | `I-PARACHUTE`、`I-GINANDTONIC`、`I-TORCH`、`I-RESET-STATUES` |
| そのほか (共通のオブジェクト) | 6 | `NOT-HERE-OBJECT-F`、`HIERO-FCN` |
| そのほか (時計) | 4 | `DEMON`、`QUEUE`、`INT`、`CLOCKER` |
| そのほか (メインループ) | 4 | `GO`、`MAIN-LOOP`、`PERFORM`、`D-APPLY` |
| そのほか (マクロ) | 3 | `ZPROB`、`PICK-ONE`、`ABS` |
| マクロから作った関数 | 2 | `PROB`、`DISABLE` |

### 1.2 モジュールと読み込みの順

メインの `infidel.py` (`infidel.zil`) が `from ... import *` 順で 17 モジュールを読み込み、最後に `ZG._link()` を経て `ZG.GO()` を呼び出します。

| # | モジュール (`*.py`) | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---:|---:|---:|---:|---:|---|
| 1 | `infidel` | 70 | 0 | 0 | 0 | 0 | 入口・`PROPDEF` (`SIZE` 5, `CAPACITY` 0, `VALUE` 0) |
| 2 | `macros` | 220 | 5 | 0 | 0 | 0 | マクロ・`PROB`/`ZPROB`/`PICK-ONE`/`DISABLE`/`ABS` |
| 3 | `globals` | 1,014 | 26 | 0 | 41 | 0 | 共通オブジェクト (`GLOBAL-OBJECTS`/`LOCAL-GLOBALS`)・象形文字 (`HIERO-FCN`) |
| 4 | `syntax` | 1,079 | 0 | 0 | 0 | 297 | `DIRECTIONS`・`BUZZ`・`SYNONYM`・`SYNTAX` 297 個 |
| 5 | `clock` | 101 | 4 | 0 | 0 | 0 | `C-TABLE` (長さ 180) と `CLOCKER` |
| 6 | `main` | 321 | 4 | 0 | 0 | 0 | `GO`・`MAIN-LOOP`・`PERFORM`・`D-APPLY` |
| 7 | `parser` | 1,404 | 38 | 0 | 0 | 0 | ZIP (v3) パーサー (`PARSER`, `SYNTAX-CHECK`, `GET-OBJECT`, `LIT?`) |
| 8 | `crufty` | 22 | 1 | 0 | 0 | 0 | `THIS-IT?` (`crufty.zil:3`) |
| 9 | `verbs` | 3,201 | 231 | 0 | 0 | 0 | 標準動詞 (`V-*`/`PRE-*`/`JIGS-UP`/`V-DIG` 等) |
| 10 | `interrupts` | 278 | 11 | 0 | 0 | 0 | 渇き・飢え・松明・マッチ・毒・パラシュート・像リセット |
| 11 | `ra` | 402 | 12 | 2 | 9 | 0 | ラーの間 (`CHAMBER-OF-RA`)・祭壇・松明・油壺・4 階段 |
| 12 | `ante` | 1,474 | 39 | 11 | 38 | 0 | 控えの間・漆喰通路・石板・宝物庫天秤・玄室・石棺・エンディング |
| 13 | `diamond` | 440 | 8 | 9 | 14 | 0 | 円形の間 (`LANDING-ZERO`)・巨大像・4 女神の部屋 |
| 14 | `barge` | 626 | 13 | 14 | 7 | 0 | 太陽の船 (`BARGE`)・マストの梁 (`BEAM`)・くさび (`SHIM`)・巻物 |
| 15 | `cube` | 403 | 4 | 9 | 10 | 0 | 立方体迷路 (`Cube`)・9 連レンガパネル (`PUNCH-PANEL`) |
| 16 | `camp` | 2,247 | 43 | 23 | 40 | 0 | ベースキャンプ・ナイル川・砂漠 3×3・無限砂漠 (`ENDLESS-DESERT`)・黒箱 |
| 17 | `temple` | 363 | 6 | 9 | 10 | 0 | 地下神殿・骸骨と毒針の指輪・金銀の聖杯 |

---

## 2. パーサーの詳細処理（Stage 2: `parser.py` / `crufty.py`）

*Infidel* のパーサーは Z-machine Version 3 (ZIP) 標準構成を継承しつつ、Zork I と比較して **退避バッファ (`OOPS-INBUF` / `AGAIN-LEXV`) を持たない簡素化** と、**`GENERIC` プロパティによる曖昧さ解消フック** が特徴となっています。

### 2.1 バッファとテーブルのメモリ配置

| テーブル / 変数 | サイズ・構造 | 役割 |
|---|---|---|
| `P-INBUF` | `ITABLE('BYTE', 100)` (`parser.zil:44`) | `READ` が書き込む生入力バッファ（100 バイト） |
| `P-LEXV` | `ITABLE('BYTE', 120)` (`parser.zil:41`) | 字句解析結果テーブル。先頭バイト 0 に最大語数 `59` を設定 (`GO` 内 `PUTB(ZG.P_LEXV, 0, 59)`)、バイト 1 (`P-LEXWORDS`) に検出語数、オフセット 1 (`P-LEXSTART`) から 1 語 2 ワード (`P-LEXELEN=2`) 構成 |
| `SIBREAKS` | `'.,"'` (`parser.zil:15`) | 語区切り文字（ピリオド・カンマ・二重引用符） |
| `P-ITBL` / `P-OTBL` | `TABLE(0, ..., 0)` 長さ 10 (`P-ITBLLEN=9`) | 現文スロットと聞き返し (`ORPHAN`) 用退避スロット。`0:P-VERB`, `1:P-VERBN`, `2:P-PREP1`, `3:P-PREP1N`, `4:P-PREP2`, `5:P-PREP2N`, `6:P-NC1`, `7:P-NC1L`, `8:P-NC2`, `9:P-NC2L` |
| `P-VTBL` | `TABLE(0, 0, 0, 0)` (`parser.zil:97`) | `ORPHAN` 時の動詞テキスト印字用作業テーブル |
| `P-PRSO` / `P-PRSI` / `P-BUTS` / `P-MERGE` / `P-OCLAUSE` | `ITABLE('NONE', 50)` (`parser.zil:1272-1276`) | 解決済み直接目的語列・間接目的語列・`BUT` 除外列・`ORPHAN` 統合列（インデックス 0 が `P-MATCHLEN`） |

### 2.2 辞書エントリと品詞判定 (`WT?`, `parser.zil:289`)

ZIP (v3) 6 文字辞書エントリに対するオフセット定数は以下のとおりです。

- `P-WORDLEN = 4`、品詞ビットフラグ位置 `P-PSOFF = 4`、値スロット先頭 `P-P1OFF = 5`、第 1 品詞マスク `P-P1BITS = 3` (`parser.zil:80-89`)。
- `WT?(PTR, BIT, B1=5)` は `GETB(PTR, P-PSOFF)` と `BIT` を `BTST` で照合し、`B1 <= 4` の場合は `(TYP & P-P1BITS) == B1` なら `P-P1OFF` (5)、不一致なら `P-P1OFF + 1` (6) から品詞値を読み出します。

### 2.3 `PARSER` のパイプラインと固有機構

```mermaid
flowchart TD
    A["入力ソース判定: P-CONT 継続 / 新規 READ(P-INBUF, P-LEXV)"] --> B["字句走査ループ (then / . / quote 分割, 方向ショートカット)"]
    B --> C{"名詞句切り出し CLAUSE / NUMBER?"}
    C -->|"P-OFLAG (聞き返し中)"| D["ORPHAN-MERGE (形容詞/名詞統合)"]
    C -->|"通常"| E["SYNTAX-CHECK (VERBS[255-VERB] 照合)"]
    D --> E
    E -->|"目的語不足 (DRIVE1/DRIVE2)"| F["GWIM 自動補完 / 失敗時 ORPHAN 聞き返し"]
    E -->|"構文一致"| G["SNARF-OBJECTS -> SNARFEM -> GET-OBJECT"]
    G -->|"複数候補 + VERB 条件"| H["GENERIC プロパティ呼び出し (DIASMBIGUATE-FCN 等)"]
    H --> I["TAKE-CHECK (ITAKE-CHECK) -> MANY-CHECK"]
    G -->|"単一解決"| I
```

1. **メタ語 `AGAIN` の独自実装**: Zork I 等と異なり `OOPS` や `AGAIN-LEXV` による字句再生を行いません。代わりに `MAIN-LOOP` が直前コマンドの `(PRSA, PRSO, PRSI)` を `L-PRSA` / `L-PRSO` / `L-PRSI` (`main.zil:208-212`) に保存し、`V-AGAIN` (`verbs.zil:305`) が直接 `PERFORM(L-PRSA, L-PRSO, L-PRSI)` を再実行します。
2. **`GENERIC` フック (`GET-OBJECT`, `parser.zil:828`)**: `EXAMINE`, `TAKE`, `LAMP-ON`, `BURN`, `DROP`, `FIND` のいずれかで複数候補が見つかった場合、先頭候補の `GENERIC` プロパティを呼び出して自動解決します。*Infidel* ではマッチ関連オブジェクト群（`MATCHES`, `MANY-MATCHES`, `SINGLE-MATCH`, `ONE-MATCH`, `EMPTY-MATCHES`）が `DIASMBIGUATE-FCN` (`camp.zil:2300`) を持ち、プレイヤーがマッチを「`match`」と呼んだ際に所持状況と残数 (`MATCH-COUNT`) に応じて適切なオブジェクトへ単一化します。
3. **暗闇判定 `LIT?` (`parser.zil:1123`)**: 部屋 `RM` 自体に `ONBIT` があるか、または `P-GWIMBIT = ONBIT` として `DO-SL(WINNER, 1, 1)` と `DO-SL(RM, 1, 1)` で光源オブジェクトを探索し、`P-TABLE` の `P-MATCHLEN > 0` で明暗を判定します。
4. **パーサー外の `READ(` 呼び出し**: `Select-String` で全モジュールを検索した結果、パーサー外で `READ(` を直接呼ぶのは死亡時・終了時の確認プロンプト `YES?` (`verbs.zil:277`) のみであり、Zork I の `LOUD-ROOM-FCN` のような特殊入力乗っ取り部屋は存在しません。

---

## 3. 世界反映パイプラインと固有サブシステム（Stage 3）

### 3.1 `MAIN-LOOP` → `PERFORM` → `CLOCKER` の流れ

1. **`MAIN-LOOP` (`main.zil:56`)**:
   - `PARSER()` 成功後、目的語数 (`OCNT`, `ICNT`) に応じて `PERFORM` を呼び出します。`ALL` 展開時は `DONTTAKE` 属性や `PLASTER`/`PLASTER1` を自動除外します。
   - 動詞が `TELL`, `BRIEF`, `SUPER-BRIEF`, `VERBOSE`, `SAVE`, `VERSION`, `QUIT`, `RESTART`, `SCORE`, `SCRIPT`, `UNSCRIPT`, `RESTORE` のいずれかであれば `CLOCKER()` をスキップします (`main.py:212-215`)。
2. **`PERFORM` (`main.zil:269`)**:
   - `(PRSA, PRSO, PRSI)` をローカル変数 `(OA, OO, OI)` に退避し、実行後に復元するため再入可能です（`V-DRINK-FROM` → `V-DRINK` → `V-EAT` や `PRE-BURN` → `V-LAMP-ON` などで多用されます）。
   - ディスパッチ順は `NOT-HERE-OBJECT-F` → `WINNER` (`ACTION`) → `LOC(WINNER)` (`M-BEG`) → `PREACTIONS` → `PRSI` (`ACTION`) → `LOC(PRSO)` (`CONTFCN`) → `PRSO` (`ACTION`) → `ACTIONS` (`V-*`) です。`M-FATAL` (2) でなければ最後に `LOC(WINNER)` の `M-END` が呼ばれます。
3. **`CLOCKER` (`clock.zil:49`)**:
   - `C-TABLE` を `C-INTLEN=6` 単位で走査し、`TICK == -1` のデーモンは毎ターン、`TICK > 0` のタイマーはカウントダウンして `TICK == 1` になったターンに発火します。

### 3.2 割り込み一覧（8 種・`QUEUE` 11 箇所）

| 割り込み | 初期/登録 `TICK` | 登録元 | 役割 |
|---|---|---|---|
| `I-GINANDTONIC` | `-1` (デーモン) | `GO`, `RE-ENABLE-FCN` | 屋外・砂漠での脱水死判定 (`THIRST > 400` で死亡)。ピラミッド進入時に無効化、脱出時に再有効化 |
| `I-PARACHUTE` | `-1` (デーモン) | `GO` | 1〜7 ターン目に飛行機が飛来し、7 ターン目に `CRATE`（黒箱入り）を投下して自己無効化 |
| `I-GROWL` | `-1` (デーモン) | `GO` | 空腹タイマー (`HUNGER > 70` 警告、`> 100` 衰弱、`> 140` 餓死)。`FOOD` を食べると無効化 |
| `I-TORCH` | `-1` (デーモン) | `V-LAMP-ON` | 松明の燃焼管理。油なし (`not OILED-TORCH`) なら 1 ターンで消滅。油ありなら 175 ターンで消灯 |
| `I-MATCH-OUT` | `3` (タイマー) | `V-LAMP-ON`, `PRE-BURN` | 点火したマッチを 3 ターン後に消火（所持中なら火傷して落下） |
| `I-PYRAMID-DRINK` | `-1` (デーモン) | `V-EAT` | ピラミッド内で `FOOD` を食べると起動する急速脱水 (`PYR-THIRST == 25` で熱中症死) |
| `I-RESET-STATUES` | `1` (タイマー) | `DO-THE-OFFSET` | 4 女神像をすべて回した次ターンに順序 (`NEITH -> SELKIS -> ISIS -> NEPHTHYS`) を検証。誤っていれば全像をロック復帰 |
| `I-RING-KILL` | `-1` (デーモン) | `WEAR-RING-FCN`, `TOUCH-NEEDLE-FCN` | 毒針の指輪を嵌めるか針に触れると起動、`RING-COUNTER > 7` で即死 |

### 3.3 作品固有の主要サブシステム

1. **砂漠の仮想グリッドと航法ボックス (`ENDLESS-DESERT` / `BLACK-BOX`, `camp.zil:1698-2316`)**:
   - キャンプ東側の 3×3 グリッド (`EX1`〜`EX9`) の外側に出ると `GET-LOST-FCN` により `ENDLESS-DESERT`（単一部屋＋座標 `DESERT-LOC`）へ送られます。
   - `DESERT-EXIT-FCN` (`M-BEG`) は移動ごとに `DESERT-LOC` を ±50（南北）・±1（東西）で更新し、`REENTRY-TBL` に一致すればキャンプ/砂漠グリッドへ復帰させます。
   - 20 歩迷うと `ROB-HIM-BLIND` が発動して**所持品がすべて永久消滅**します。`CRATE` 内の `BLACK-BOX` の `BUTTON` を押すと現在地の緯度・経度（`EX8` は北緯 24°11'3"・東経 32°12'43"）が表示され、同梱マップと照合できます。
2. **砂の穴掘り乱数 (`RANDOMIZE-HOLES` / `V-DIG`, `interrupts.zil:243`, `verbs.zil:1805`)**:
   - ゲーム開始時、`RANDOM-ROOM-LTBL` の 14 部屋に初期深さ `CAPACITY = RANDOM(2)` (1 または 2) を設定します。正解の `EX8` のみこの表に含まれず `CAPACITY = 0` から始まり、6 回掘るとピラミッド頂上が露出します。不正解の場所で `CAPACITY > 5` まで掘ると砂穴が崩落して即死します。
3. **重量カウンターバランス機構 (`diamond.zil:386-409`, `ante.zil:532-700`)**:
   - **円形の間 (`LANDING-ZERO`)**: 4 つの廊下 (`A-PRIME`〜`E-PRIME`) の石扉は、対角の廊下とシーソーで連動しています。`STATUE-OPPOSITE?` は対角廊下の総重量 `WEIGHT(T-CHK) > 300` を要求します。`HUGE-STATUE` の初期重量は `281 + HEAD(20) = 301` ですが、最初に押すと `HEAD` が折れて落下し `281` になるため、像本体と折れた頭の両方を対角廊下へ運ぶ必要があります。
   - **宝物庫の天秤 (`SCARAB-TABLE`)**: 中央の皿 (`MID-DISC`) に載った `SCARAB` (`SIZE: 8`) を持ち上げるには、左右の皿 (`LEFT-DISC`, `RIGHT-DISC`) の両方に**ちょうど重さ 8** の物体を載せる必要があります。`GOLD-CUP` (`SIZE: 8`) と、`SILVER-CUP` (`SIZE: 5`) ＋ `WATER` (`SIZE: 3`) が厳密に 8 となる設計です。
4. **象形文字によるダイエジェティック・ヒント (`HIERO-FCN`, `globals.zil:577`)**:
   - ゲーム内のマニュアルやナレーションではなく、壁や遺物に刻まれた ASCII アートの象形文字（`FIXED-FONT-ON`）が、ピラミッドの開け方（`STONE-KEY` の模様）、梁の設置場所、キューブ迷路の番号 (`1..9` の点と線)、4 女神像の回転順 (`ORDER-LTBL`) を暗示します。

### 3.4 具体的コマンドのエンドツーエンド・トレース

#### トレース①: `dig sand with shovel`（`EX8` でのピラミッド発掘）
1. **`PARSER`**: `DIG` + `SAND` + `WITH SHOVEL` → `SYNTAX` 照合 (`PRSA=V?DIG`, `PRSO=SAND`, `PRSI=SHOVEL`)。`SHOVEL` は `TOOLBIT` かつ所持 (`HELD`) で解決。
2. **`MAIN-LOOP` → `PERFORM`**: `PRSO=SAND`, `PRSI=SHOVEL` で `PRE-DIG` → `V-DIG` (`verbs.zil:1805`) へ到達。
3. **世界状態更新**: `ZG.THIRST += 4`、`EX8` の `CAPACITY` をインクリメント。`COUNTER == 6` に達した瞬間、`ROCK-LOCK` の `INVISIBLE` を解除し、`PYRAMID` を `EX8` に移動、`SCORE += 25`。
4. **`M-END` → `CLOCKER`**: `I-GINANDTONIC` と `I-GROWL` が進行し、`MOVES += 1`。

#### トレース②: `open book with spatula`（`DEAD-BOOK` の安全な開封）
1. **`PARSER`**: `OPEN` + `BOOK` + `WITH SPATULA` → `PRSA=V?OPEN`, `PRSO=DEAD-BOOK`, `PRSI=SPATULA`。
2. **`PERFORM`**: `DEAD-BOOK-FCN` (`ante.zil:1340`) が `PRSI == SPATULA` を検出して `FSET(DEAD-BOOK, OPENBIT)`。
   - もし `SPATULA` なしで `open book` を実行すると、`DEAD-BOOK` が `REMOVE` され、代わりに `VALUE: -20` の `CRUMBLED-BOOK` に置き換わり、ページも読めなくなる不可逆ソフトロックに陥ります。

---

## 4. 因果的ターニングポイントと登場人物視点（Stage 4）

### 4.1 進行ゲートと不可逆ソフトロック一覧

```mermaid
flowchart TD
    S["Camp: P2/TENT (開始)"] -->|"パドロック破壊 (+5) -> TRUNK 開封"| K["STONE-KEY + MAP + 道具一式"]
    S -->|"7ターン目: I-PARACHUTE"| B["CRATE -> BLACK-BOX (座標確認)"]
    K -->|"EX8 で 6回掘る (+25) + STONE-KEY 挿入 (+20)"| P["Pyramd 開放 -> Chamber of Ra (+25)"]
    B --> P
    P -->|"ROPE を ALTAR に結び NORTH-STAIRS へ"| C["Circular Room (+30)"]
    C -->|"HUGE-STATUE(281) + HEAD(20) > 300 を対角廊下へ"| G["4 女神の部屋 (各+25=100) + 4 宝石"]
    P -->|"SOUTH-STAIRS -> Barge へ"| M["SHIM 外し -> BEAM 取得 (15)"]
    G -->|"4 宝石を ANNEX の 4 穴へ -> SLAB 開放"| D["DEAD-BOOK (10) + SPATULA"]
    M -->|"BEAM を ANNEX-DOOR に挟む"| G
    M -->|"BEAM を WEST-END-OF-PASSAGE の穴に架ける -> 漆喰除去 (+25)"| T["Barge 先の Temple -> GOLD-CUP(15) + SILVER-CUP(15)"]
    T -->|"SCARAB-TABLE に GOLD-CUP(8) & SILVER-CUP+WATER(5+3)"| SC["SCARAB (10) 取得"]
    M -->|"CUBE: レンガ 1->3->5 (+25) -> 漆喰除去 (+10) -> BEAM で柱支え + 封印破壊 (+40)"| BC["Burial Chamber"]
    D -->|"PAGE 読解 (順序) + SCARAB(小枠) + DEAD-BOOK(大枠)"| ST["4 女神像回転: NEITH->SELKIS->ISIS->NEPHTHYS (+35)"]
    SC --> ST
    ST -->|"SARCOPH-COVER を開く"| END["ENDING: 石棺の財宝と崩壊死"]
```

コード検証により判明した**重大な不可逆ソフトロック・即死ポイント**は以下のとおりです。

| 局面 | 原因となる行動 | コード上の結果 | 深刻度 |
|---|---|---|---|
| **キャンプ〜砂漠** | `ENDLESS-DESERT` を 20 歩彷徨う (`DESERT-HACK == 20`) | `ROB-HIM-BLIND()` で所持品全消滅 | 致命的ソフトロック |
| **ナイル川** | 所持品を川 (`NILE-RIBBAH`) に入れる／渡ろうとする | `GET-WET-FCN` で流されて消滅／ワニ (`CROC-STR`) で即死 | 不可逆紛失 / 即死 |
| **水筒 (`CANTEEN`)** | 水筒に砂を詰める／水を飲み切る (`WATER-LEFT == 0`) | 砂が混ざる・ピラミッド内で `I-PYRAMID-DRINK` により熱中症死、または天秤用の `WATER` (`SIZE: 3`) を失う | 致命的ソフトロック |
| **松明・油** | 油を塗らずに松明を点ける／油を別の場所に捨てる | 1 ターンで焼失 (`KILL-TORCH`)／以降暗闇で探索不能 | 致命的ソフトロック |
| **ラーの間** | ロープを結ばずに階段を降りる・結ぶ先を誤る | `PLUNGE-STR` で転落即死。また下りた後に戻れない構成 | 即死 |
| **太陽の船** | 点火したマッチや松明を船内で落とす (`M-END`) | `BURN-THE-BARGE` で船ごと焼死 | 即死 |
| **控えの間 / Annex** | `BEAM` を扉・天井に挟まずに開扉・封印破壊する | 圧死 (`JIGS-UP`)。また開扉後に `BEAM` を抜くと `DROP-THE-BLOCKS` / `CLOSE-THE-ANNEX` で通路が永久封鎖 | 即死 / 永久封鎖 |
| **控えの間 (`DEAD-BOOK`)** | `SPATULA` を使わずに `DEAD-BOOK` を開く | ページが崩れて `CRUMBLED-BOOK` (-20 点) になり順序ヒント読解不能 | 満点不能（詰み） |
| **宝物庫天秤** | 左右の皿が重さ 8 以外で `SCARAB` を取る | `SCARAB-DEATH-STR` により天井落下で即死 | 即死 |
| **地下神殿** | 骸骨の指輪 (`RING`) を嵌める・毒針 (`NEEDLE`) に触れる/舐める | `I-RING-KILL` で 8 ターン後に毒死／舐めると即死 | 遅延即死 / 即死 |
| **キューブ迷路** | `PUNCH-PANEL` から 1→3→5 以外の順でレンガを抜く | `WRONG-BRICK = True`（戻せば再試行可能だが気づきにくい） | 罠 |

### 4.2 登場人物視点（ダイエジェティック視点）での 3 層評価

1. **物理的・工学的必然**:
   - **質量バランスとつっかえ棒**: 対角線上の石扉を開くためのカウンターウェイト (`HUGE-STATUE + HEAD > 300`)、天秤の等質量 (`8 == 8`)、崩壊を防ぐ `BEAM` のつっかえ棒、深淵を渡る橋渡しなど、古代エジプトの石造建築における重力・摩擦・浮力・質量保存の法則が極めて一貫して設計されています。
   - **火と油と水**: 乾いた松明はすぐ燃え尽き、油を染み込ませることで長時間燃焼し、木製の太陽の船に裸火を落とせば引火して全焼する、という物理的納得感があります。
2. **物語的・神話的・儀式的必然**:
   - **墓荒らしへの防衛機構**: 4 女神（Neith, Selkis, Isis, Nephthys）の守護順序を解読し、スカラベと死者の書を石棺の正しい窪みに捧げることで初めて封印が解かれる構造は、古代の埋葬儀礼と整合しています。
   - **先人の骸**: 地下神殿の骸骨が毒針の指輪を嵌めて死んでいる光景は、過去の盗掘者も同じ罠に嵌まったことを示す環境ストーリーテリングです。
3. **構造的・システム的不条理**:
   - **「400 点満点＝死」という構造**: 本作のスコア 400 点は「財宝を無事に持ち帰った報酬」ではなく、墓の奥底へ進み棺を開けるまでの工程点であり、400 点に到達して石棺を開けた瞬間に生還不能の崩落が起きます。これはゲーム的な「勝利」と物語的な「破滅」を意図的に衝突させたメタ構造です。
   - **重さ 3 の水 (`WATER`)**: 天秤の `SILVER-CUP` (5) にちょうど `WATER` (3) を足して 8 にする仕掛けは、プレイヤーがピラミッド内で渇きに耐え、水を残していることを要求するタイトな資源管理（実質的なソフトロック要因）となっています。

---

## 5. 初見の知的理想行動 vs 必須行動のギャップ & 人間ドラマの再構成（Stage 5）

### 5.1 初期情報と知的理想行動のギャップ

ゲーム開始時（Turn 0〜1）にプレイヤーが知る事実は `START-STR` (`main.zil`)、所持品（なし）、および `TENT2` の別れの手紙 `NOTE`・同梱マップのみです。主人公は雇っていたガイドや作業員たちに置き去りにされた考古学者（あるいはトレジャーハンター）であり、食料・水・道具をかき集めて単独で失われたピラミッドを探し当てる状況に置かれます。

| フェーズ | 初見情報のみの知的・理想行動 | コード上のクリア必須行動 | ギャップの本質 |
|---|---|---|---|
| **1. 砂漠探索** | キャンプ東の砂漠を歩き回り、怪しい場所を片っ端から掘る | 7 ターン目に投下される `CRATE` 内の `BLACK-BOX` で座標を確認し、マップと照合して `EX8` のみを 6 回掘る | `ENDLESS-DESERT` は 20 歩で所持品全消滅、誤った穴掘りは 5 回超で崩落即死。精密測量と探索の対立 |
| **2. 水と食料の管理** | 喉が渇いたらキャンプやピラミッド内でこまめに水筒から水を飲む | ピラミッド突入後は `WATER` (`SIZE: 3`) を**最低 1 回分（10 単位以上）残し**、`SILVER-CUP` の重りとして温存する | 食料 (`FOOD`) をピラミッド内で食べると `I-PYRAMID-DRINK` が起動し水消費を強制される罠。飲水本能とパズル資源の衝突 |
| **3. 太陽の船と梁** | 宝物探しを優先し、船の大きなマスト（`BEAM`）は重そうなので放置する | `SHIM` を抜いて `BEAM` を引き上げ、その後ほぼすべての扉・穴・天井の攻略に持ち歩く | `BEAM` 自体が 15 点の宝であると同時に万能の工学的ツール。重さ 10 の巨大角材を常に携行するゲーム的必須性 |
| **4. 封印の解除** | 扉が開いたら重い梁を回収して先へ進む | `ANNEX-DOOR` や `NORTH-ANTE-DOOR` を支えている間は `BEAM` を絶対に抜かない（抜くと即時崩壊・永久封鎖） | 物理法則としては自然だが、再利用可能なツールを現地に置き去りにするタイミングの見極めがシビア |
| **5. 最後の石棺** | 石棺を開けて財宝を手に入れ、ロープを伝って生還する | 石棺を開けた瞬間 (`SARCOPH-COVER-FCN`) に `ENDING()` が発動し、生還ルートはコード上存在しない | **脱出不可能**。ハッピーエンドを期待するプレイヤー心理と、強欲の代償を描く悲劇的結末のギャップ |

### 5.2 作品内で行われていた行為と人間ドラマの再構成

*Infidel* の物語は「謎解きファンタジー」ではなく、**主人公の傲慢さと裏切りが招いた自業自得の心理劇**として 2 つの時間軸で構成されています。

1. **過去軸（ゲーム開始前に行われていた行為）**:
   - 主人公は「教授（the Professor）」の地図や Craige（相棒／出資者）の協力、そして現地作業員たちの労働力を利用して発掘を進めていました。
   - しかし主人公は発見の功績と財宝を独り占めしようと画策し、作業員たちを虐げ、Craige を出し抜き、信頼できるガイドも雇いませんでした（`ENDING` 内の述懐）。
   - その結果、ゲーム開始直前（主人公がキャンプの簡易ベッド `COT` で眠っている間）に、愛想を尽かした全員がキャンプを放棄して去りました。`TENT2` に残された `NOTE`（別れの手紙）と、トランクに掛けられた鍵、そして空を飛んで「最後の支援物資（`CRATE`）」だけを皮肉にも落として去っていく飛行機（`I-PARACHUTE`）がその証拠です。
   - また、地下神殿に横たわる `SKELETON` は、かつて同じように単独でピラミッドに挑み、財宝（毒針の指輪）に目が眩んで命を落とした先駆者の末路を映し出しています。

2. **現在軸（ゲーム進行中に起きるドラマ）**:
   - 主人公は置き去りにされた怒りと見栄（「あの馬鹿どもがいなくても見つけてみせる」— `STONE-KEY-FCN` の `"And without any help from those idiots."`）を原動力に、たった一人で砂漠を越え、数々の古代の罠を知恵と力業で突破していきます。
   - 毒指輪の幻覚（`I-RING-KILL` で Craige が壁際に立っているように見える）は、主人公の潜在的な罪悪感と孤立を示唆します。
   - そしてついに 4 女神の封印を解き、黄金と宝石に輝く石棺（`SARCOPH`）を開けた瞬間、主人公は夢が叶った喜びに震えます。しかし直後、玄室が崩壊し始め、生き埋めになることが確定します。外に誰もいないため、助けを呼ぶことも掘り出してもらうこともできません。主人公は莫大な財宝を抱えたまま、「せめて作業員を大切に扱っていれば、Craige に分け前を約束していれば」と後悔しながら、かつての地下神殿の骸骨と同じ運命（いつか誰かに骨と名声だけを発見される結末）を受け入れて幕を閉じます。

---

## 6. 本ドキュメントの検証記録

- 規模（17 モジュール、445 ルーチン、77 部屋、169 オブジェクト、297 構文、8 割り込みルーチン / 11 `QUEUE`、255 グローバル変数・定数）は `tools/analyze_game.py` の出力と完全一致。
- 満点 400 点の内訳（オブジェクト `VALUE` 85 点 ＋ イベント・部屋到達点 315 点）は `SCORE` 更新箇所と `--show` で全件照合済み。
- パーサー・`MAIN-LOOP`・`PERFORM`・`CLOCKER`・全パズルおよび即死/ソフトロック条件は `out/infidel/*.py` の実コードと ZIL 行番号から直接確認済み。
