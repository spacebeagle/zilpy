# Starcross (Python 版) の内部構造と因果解析

ZilPy が Starcross の ZIL ソース (`starcross/`) から生成した Python 版 (`out/starcross/`) を、構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン・クリアを阻む因果的ターニングポイント・物語体験の再構成の観点から詳細に解説します。

- **ネタバレ注意:** 仕掛けの解き方、不可逆な詰み条件、エンディング条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）にまとめています。
- **元の ZIL の位置:** `parser.zil:147` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/starcross/zilmap.json` から対応を引けます。

---

## 1. 全体像

### 1.1 規模 (`tools/analyze_game.py` 集計)

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 10 |
| ルーチン | 439 |
| 部屋 | 86 (`dungeon` 85 + `emerg` 1) |
| オブジェクト (部屋以外) | 153 (`dungeon` 150 + `emerg` 3) |
| 構文 (`SYNTAX`) | 203 (動詞の語 101 個) |
| 割り込みの `QUEUE` 登録箇所 | 39 (割り込みルーチン `I-*` 16 個) |
| グローバル変数・定数 | 257 (`state` 129、`const` 75、`scratch` 53) |
| 満点 (`SCORE-MAX`) | 400 点 (`VALUE` 350 点 [14 個 × 25] + 操縦盤起動 25 点 + 勝利 25 点) |

ルーチンを役割で分けると、次のようになります (`tools/analyze_game.py` による自動分類)。

| 役割 | 数 | 例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 118 | `V-TAKE`、`V-WALK`、`V-R`、`V-THETA`、`V-PHI` |
| 事前アクション (`PRE-*`) | 13 | `PRE-TAKE`、`PRE-PUT`、`PRE-ZAP`、`PRE-SZAP` |
| オブジェクトのアクション | 90 | `COMPUTER-FCN`、`SPIDER-FCN`、`BUMP-FCN`、`DISK-FCN` |
| 部屋のアクション | 31 | `BRIDGE-FCN`、`OBSERVATORY-FCN`、`GREEN-THREE-FCN` |
| 割り込み (`I-*`) | 16 | `I-ALARM`、`I-BURN`、`I-TRIP`、`I-VIEW`、`I-MOUSE`、`I-BAD-AIR` |
| パーサー | 42 | `PARSER`、`SYNTAX-CHECK`、`GET-OBJECT`、`NUMBER?` |
| メインループ | 3 | `GO`、`MAIN-LOOP`、`PERFORM` |
| 時計 | 4 | `QUEUE`、`INT`、`CLOCKER`、`WAIT` |
| マクロ・マクロ展開関数 | 4 | `DISABLE`、`PICK-ONE` 等 |
| そのほか (場面の処理・動詞の補助) | 118 | `TENTACLE-APPEARS`、`JATO`、`BOMBS-AWAY`、`WIN-GAME` (場面 79 + 補助 34 + その他 5) |

### 1.2 モジュールと読み込みの順

メインの `starcross.py` が、ZIL の `INSERT-FILE` の順にモジュールを `from ... import *` で読み込みます。最後に `ZG._link()` で遅延宣言されたオブジェクト・テーブル・語彙を解決し、`ZG.GO()` でゲームを開始します。

| # | モジュール (元の ZIL) | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 中身 |
|---|---|---|---|---|---|---|---|
| 1 | `starcross.py` (`starcross.zil`) | 62 | 1 | 0 | 0 | 0 | 入口。`VERSION ZIP`、プロパティ既定値、読み込み順 |
| 2 | `dungeon.py` (`dungeon.zil`) | 2,594 | 0 | 85 | 150 | 0 | 世界: 宇宙船 Starcross・外殻ドック・リング 1〜4・村迷路・円筒内部・バブル |
| 3 | `syntax.py` (`syntax.zil`) | 775 | 0 | 0 | 0 | 203 | 語彙と構文 (`DIRECTIONS`・`BUZZ`・`SYNONYM`・`SYNTAX`) |
| 4 | `macros.py` (`macros.zil`) | 195 | 4 | 0 | 0 | 0 | マクロ (`TELL`・`VERB?`・`PROB` 等) と展開関数 |
| 5 | `clock.py` (`clock.zil`) | 100 | 4 | 0 | 0 | 0 | 時計と割り込み (`QUEUE`・`INT`・`CLOCKER`) |
| 6 | `parser.py` (`parser.zil`) | 1,457 | 42 | 0 | 0 | 0 | SF 系 Interlogic パーサー (ルーチン 42 個) |
| 7 | `main.py` (`main.zil`) | 228 | 3 | 0 | 0 | 0 | `GO`・`MAIN-LOOP`・`PERFORM` |
| 8 | `verbs.py` (`verbs.zil`) | 1,840 | 160 | 0 | 0 | 0 | 動詞の標準動作 (`V-WALK`・`JIGS-UP`・`V-AGAIN` 等) |
| 9 | `actions.py` (`actions.zil`) | 4,542 | 212 | 0 | 0 | 0 | Starcross 固有の場面・パズル・NPC・操縦系統 |
| 10 | `emerg.py` (`emerg.zil`) | 287 | 13 | 1 | 3 | 0 | 環境制御・非常用照明・空気汚染/修復サブシステム (`REPAIR-ROOM`) |

---

## 2. 起動とメインループ (`main.py` / `clock.py`)

### 2.1 起動 (`GO`、`main.zil:27`)

`GO` はゲームの始まりに 1 回だけ次の初期化を行います。

1. `P-LEXV[0] = 59` を設定し、割り込み 2 本を登録・有効化する。
   - `I-NIGHT` (128 ターン周期): 円筒内部の昼夜サイクル。
   - `I-ALARM` (1 ターン): 質量探知機のアラーム鳴動と、未決定なら未知質量 `MASS = MASSES[RANDOM(8)]` の抽選。
2. `LIT = True`、`WINNER = ADVENTURER`、`HERE = SPACESHIP-QUARTERS` に設定し、プレイヤーを `BUNK` (寝台) の中に配置する。
3. `FF-HERE = FORCE-FIELD-2` を初期設定し、`MASSES` (8 個の未知質量 `UM08`〜`UM91`) と `KNOWNS` (7 個の既知天体 `AB40`〜`MARS`) テーブルを構築する。
4. `V-VERSION` とオープニングテキスト（「ケレスを拠点とする深宇宙ブラックホール探査船『スタークロス』の寝台で目覚めた瞬間、質量探知機のアラームが鳴り響く」）を出力し、`V-LOOK` ののち `MAIN-LOOP` に入る。

### 2.2 メインループの構造 (`MAIN-LOOP`、`main.zil:72`)

Zork I と異なり `MAIN-LOOP-1` は分離されておらず、`MAIN-LOOP` 自身が `while True:` ループを持ちます。

1. `P-WON = PARSER()` で 1 コマンドを解析する。失敗 (`False`) なら `P-CONT = False` にしてそのターンを終了する。
2. 目的語数 (`OCNT`, `ICNT`) に応じて、方向移動 (`PRSA == V?WALK`)・目的語 0 個・単数/複数目的語ループのいずれかで `PERFORM(PRSA, PRSO, PRSI)` を呼ぶ。`V == M-FATAL` (`2`) でループを中断する。
3. `PRSA != V?AGAIN` なら `L-PRSA`, `L-PRSO`, `L-PRSI` を保存し、`MOVES` を +1 する。`V == M-FATAL` なら `P-CONT = False` とする。
4. `NOT-AGAIN` が `False`（`V-AGAIN` からの再帰呼び出し中）なら即 `return V` する。それ以外で `P-WON` が真、かつメタ動詞 (`TELL`, `BRIEF`, `SUPER-BRIEF`, `VERBOSE`, `SAVE`, `VERSION`, `QUIT`, `RESTART`, `SCORE`, `SCRIPT`, `UNSCRIPT`, `RESTORE`) でなければ `CLOCKER()` を実行する。

### 2.3 `PERFORM` のディスパッチと `IT` 置換 (`main.zil:142`)

`PERFORM(A, O=False, I=False)` は呼び出し前の `(PRSA, PRSO, PRSI)` をローカル変数 `(OA, OO, OI)` に退避するため再入可能です。
特筆すべき点として、代名詞 `IT` (`P-IT-OBJECT`) の置換は `MAIN-LOOP` ではなく **`PERFORM` の冒頭** で行われ、`IT` 参照時に `P-IT-LOC == HERE` でなければ `"I don't see what you are referring to."` で `M-FATAL` (`2`) を返します。また `PRSO` が設定され `WALK` でないときに `P-IT-OBJECT` と `P-IT-LOC = HERE` が更新されます。

ディスパッチ優先順位は次の 7 段階です。
1. `GETP(WINNER, 'ACTION')` (話しかけられた NPC 側の横取り、例: `COMPUTER-FCN`, `SPIDER-FCN`)
2. `GETP(LOC(WINNER), 'ACTION')(M-BEG)` (現在地の事前横取り、例: `YELLOW-DOCK-EDGE-FCN`, `DRIVE-BUBBLE-ROOM-FCN`)
3. `GET(PREACTIONS, A)` (`PRE-*`)
4. `I` があれば `GETP(I, 'ACTION')` (`PRSI` 側)
5. `O` があり `V?WALK` でなく `LOC(O)` があれば `GETP(LOC(O), 'CONTFCN')`
6. `O` があり `V?WALK` でなければ `GETP(O, 'ACTION')` (`PRSO` 側)
7. `GET(ACTIONS, A)` (標準動詞 `V-*`)

`M-FATAL` でなければ最後に `GETP(LOC(WINNER), 'ACTION')(M-END)` が呼ばれます。

---

## 3. パーサーの詳細処理 (`parser.py`)

Starcross のパーサーは 42 ルーチンからなり、Z-machine v3 互換の `Interlogic SF` 世代の実装です。

### 3.1 バッファとテーブル配置

| テーブル / 定数 | サイズ・値 | 役割 |
|---|---|---|
| `P-INBUF` / `A-INBUF` | 100 バイト (`ITABLE('BYTE', 100)`) | 生入力バッファと `AGAIN` 用退避コピー |
| `P-LEXV` / `A-LEXV` | 120 バイト (`ITABLE('BYTE', 120)`) | 字句テーブル。`P-LEXWORDS=1`, `P-LEXSTART=1`, `P-LEXELEN=2` (1 語 4 バイト) |
| `SIBREAKS` | `'.,"'` | トークン分割文字 |
| `P-ITBL` / `P-OTBL` | 10 ワード (`P-ITBLLEN=9`) | `P-VERB(0)`, `P-VERBN(1)`, `P-PREP1(2)`, `P-PREP1N(3)`, `P-PREP2(4)`, `P-PREP2N(5)`, `P-NC1(6)`, `P-NC1L(7)`, `P-NC2(8)`, `P-NC2L(9)` |
| `P-PSOFF` / `P-P1OFF` / `P-P1BITS` | `4` / `5` / `3` | 辞書エントリ (`P-WORDLEN=4`) の品詞ビットマスクと値スロット (`WT?`) |
| `OOPS` | なし | Starcross には `OOPS` 機構がなく、`AGAIN` は `A-INBUF`/`A-LEXV` と `NOT-AGAIN` (0/1/2) で `V-AGAIN` から `MAIN-LOOP` を再帰呼び出しする (`verbs.zil:283`) |

### 3.2 `PARSER` の特徴と Starcross 固有フック

1. **数値・時刻パース (`NUMBER?`, `parser.zil:407`)**:
   - 0〜1000 の整数（および `HH:MM` 形式の時刻、`SUM > 1000` は不可）を `WORD('intnum')` に変換し、`P-NUMBER` に格納します。航法座標の `R`, `THETA`, `PHI` やフォースフィールドのダイヤル `1..4`、レリーフの `BUMP` 番号指定に使われます。
2. **`NOT-HERE-OBJECT` 不在**:
   - Zork 系にある `NOT-HERE-OBJECT` は存在せず、`GET-OBJECT` (`parser.zil:889`) が `LEN == 0` かつ `GCHECK` 後であれば即座に `"You can't see any ... here."`（暗闇なら `"It's too dark to see."`）を出して `False` を返します。
3. **`BUMP` 専用の `GET-OBJECT` ハック (`parser.zil:951`)**:
   - Red Dock の金属レリーフには 1 番〜10 番の突起（`BUMP` と `BUMP-2` の 2 オブジェクトに分割）があります。パーサーは `((P-NAM == WORD('bump')) and (P-NCN == 2) and P-NUMBER)` を検知すると、`WHICH-PRINT` で聞き返すことなく直接 `BUMP` に解決します（例: `push bump 4`）。
4. **`GLOBAL-CHECK` の部屋検索 (`parser.zil:1008`)**:
   - ローカル/`GLOBAL-OBJECTS` で見つからない場合、`V?LOOK-INSIDE`, `V?SEARCH`, `V?EXAMINE`, `V?FIND`, `V?THROUGH` に限り `DO-SL(ROOMS, 1, 1)` で部屋自体も検索対象にします。
5. **通常パーサー外 `READ()` の検出**:
   - `actions.py` 等にパーサー乗っ取りはなく、`parser.py:273` (`PARSER`) と `verbs.py:323` (`YES?` の確認プロンプト) の 2 箇所のみが `READ()` を呼び出します。

---

## 4. 世界反映・時間・固有サブシステム

### 4.1 割り込みテーブル (`CLOCKER`, `clock.zil:49`)

`C-TABLE` は長さ 180 (`C-TABLELEN = 180`)、`C-INTLEN = 6` のため最大 30 スロットです。`CLOCKER` は `CLOCK-WAIT` が真なら 1 ターンだけスキップし、有効スロットの `C-TICK` をデクリメントして `TICK <= 1` になったものを実行します。全 16 種の割り込みは次のとおりです。

| 割り込み | 登録元と間隔 | 役割 |
|---|---|---|
| `I-ALARM` | `GO` (1), 自己再登録 (1) | 未知質量 `MASS` の抽選とアラーム鳴動。10 ターン目にコンピュータが愚痴り、15 ターン目に自動停止 |
| `I-BURN` | `COMPUTER-FCN` (3) | 航法承認後 15 秒（3 ターン）で軌道変更噴射。シートベルト未着用なら即死 |
| `I-TRIP` | `I-BURN` (3), 自己再登録 (3) | 5 回（15 ターン）で目標到達。`MASS` 以外ならゲームオーバー、一致なら `I-VIEW` 起動 |
| `I-VIEW` | `I-TRIP` (2), 自己再登録 (2) | 5 回（10 ターン）で `TENTACLE-APPEARS` を発火 |
| `I-MOUSE` | `TENTACLE-APPEARS` (1), 自己 (2) | メンテナンスマウスが床の落下物を回収 (`ROB`) し、15% で `GARAGE` の `TRASH-BIN` に投棄 |
| `I-BAD-AIR` | `TENTACLE-APPEARS` (`75+RANDOM(50)`), 自己 (40) | 館内空気の段階的悪化 (`AIR-COUNT` 1→4)。4 到達で宇宙服着用の有無を問わず窒息・停止死 |
| `I-FRESH-AIR` | `RED-SLOT-F` (30), 自己 (20) | 第 2 赤スロット修復後、`POISON-COUNT = 0` にし `AIR-COUNT` を段階回復 |
| `I-POISON-AIR` | `RED-SLOT-F` (20), 自己 (30) | 第 1/第 3 赤スロット誤挿入後、メタン/アンモニアで館内を汚染 (`POISON-COUNT` 4 で死亡) |
| `I-SUFFOCATE` | `BRODY` / `YELLOW-DOCK-EDGE-FCN` (5) | 命綱なしで `OUTER-SPACE` へ放り出された後、5 ターンで酸欠死 |
| `I-SPIDER` | `SPHERE-SHIP-FCN` (1), 自己 (1) | 球形船内の巨大蜘蛛の対話・質問・テーププレイヤー反応 |
| `I-CHIEF-APPEARS` | `VILLAGE-NW-EDGE-FCN` (`3+RANDOM(3)`), 自己 (1) | 村の広場にイタチ族の酋長 (`CHIEF`) が出現 |
| `I-CHIEF` | `I-CHIEF-APPEARS` (2), `GIVE-TO-CHIEF` (2), 自己 (1〜2) | 酋長の待機カウント (`CHWAIT > 10` で怒って敵対化) と迷路 (`MAZE`) 先導 |
| `I-NEST` | `NEST-FCN` (15) | 破壊されたラットアントの巣を 15 ターン後に再建 |
| `I-MELTDOWN` | `SLOT-FCN` (2) | 電源 ON のままコンピュータに `CARD` を挿すと 2 ターン後に発火・焼損 (`MELTED? = True`) |
| `I-HUNTERS` | `METAL-BAND-EXIT` (2), 自己 (2/200) | 円筒内草原のユニコーン狩りイベント描写 (200 ターン周期) |
| `I-NIGHT` | `GO` (128), 自己 (128) | 円筒内部の昼夜切り替え (128 ターン周期) |

### 4.2 コマンドのエンドツーエンド・トレース例

#### 例①: 座標入力と航法設定 (`>computer, r 150`)
1. **`PARSER`**: `computer` を `ACT?TELL` 相当の `WINNER` 切替として解析せず、`,` を `quote` に変換し、`P-CONT` を残して `V?TELL COMPUTER` を返す。
2. **`MAIN-LOOP` / `PERFORM`**: `V-TELL` (`verbs.zil:1222`) が `COMPUTER` に `VICBIT` があることを確認して `ZG.WINNER = ZG.COMPUTER` に切り替え、次のループで `P-CONT` から `r 150` をパースする。
3. **`NUMBER?` / `V-R`**: `150` が `WORD('intnum')` (`P-NUMBER = 150`) になり、`PERFORM` 第 1 段階 `GETP(WINNER, 'ACTION')` で `COMPUTER-FCN` が呼ばれるが `V-R` は通し、第 7 段階 `V-R` (`actions.zil:115`) が `R-VALUE = 150` を設定して `COURSE-SET()` を呼ぶ。

#### 例②: Red Dock レリーフの太陽系パズル (`>push bump 4`)
1. **`PARSER` / `GET-OBJECT`**: `push` が `V?PUSH`、`bump 4` は `P-NAM == 'bump'`, `P-NCN == 2`, `P-NUMBER == 4` の特例により `BUMP` に一意解決される。
2. **`PERFORM` → `BUMP-FCN` (`actions.zil:2158`)**: `P-NUMBER == 4` かつ `BABY-BUMP` が未出現なら `MOVE(BABY-BUMP, HERE)` を実行し、地球に相当する第 4 突起のそばに月（`BABY-BUMP`）が出現する。

#### 例③: Control Bubble での勝利判定 (`>push blue spot`)
1. **`PERFORM` → `EXECUTE-BUTTON-FCN` (`actions.zil:4119`)**: `VIEW-STATUS == 1`・`TARGET != 0`・`COURSE-SHAPE != 0`・`SPEED-VALUE != 0` がすべて揃っていると、`CONTROL-SCORE` (25 点) を加算して `WIN-GAME()` を呼ぶ。
2. **`WIN-GAME` (`actions.zil:4141`)**: `TARGET == 4` (地球) かつ `COURSE-SHAPE in (3, 4)` (楕円または円軌道) なら `+25` 点を加算し、`WON-FLAG = True` として地球への帰還エンディングを出力し、`FINISH()` で終了する。

---

## 5. 因果的ターニングポイント・障壁解析と登場人物視点

### 5.1 因果依存グラフ (開始〜勝利)

```mermaid
flowchart TD
    S["Bridge: BUTTON押下 → CHART入手<br/>(R, THETA, PHI 入力 & 確認)"] -->|"I-BURN / TENTACLE-APPEARS<br/>(要シートベルト着用)"| DOCK["RED-DOCK 接舷 (+25)"]
    DOCK -->|"第4突起→小突起押下"| BLK["BLACK-KEY (+25)"]
    DOCK -->|"RED-LOCK 経由"| INT["Artifact 内部探索"]
    INT -->|"SPHERE-SHIP: TAPE-PLAYER→SPIDER"| YEL["YELLOW-KEY (+25)"]
    INT -->|"YELLOW-DOCK-EDGE: 宇宙服+命綱"| PNK["PINK-KEY (+25)"]
    INT -->|"OBSERVATORY: SMOKED-GLASS/BLACK-KEY で投影機覗く"| CLR["CLEAR-KEY (+25)"]
    INT -->|"NEST-CAGE: SIZE>5 で巣を破壊"| RED["RED-KEY (+25)"]
    INT -->|"WEAPONS-DECK: 銃身内を調べる"| SLV["SILVER-KEY (+25)"]
    INT -->|"GARAGE: TRASH-BIN 反復探索"| GRN["GREEN-KEY (+25)"]
    INT -->|"FF-ROOM: ダイヤル2〜4設定 & ZAP"| BLU["BLUE-KEY (+25)"]
    INT -->|"REPAIR-ROOM の CARD を<br/>電源OFFの環境コンピュータへ挿入→ON"| GLD["GOLD-KEY (+25)<br/>& ENUNCIATOR点灯"]
    INT -->|"VILLAGE: 宇宙服を酋長に渡し指差す"| BRN["BROWN-KEY (+25)"]
    BRN -->|"酋長を追って迷路→GREEN-THREE→緑宇宙船<br/>骸骨に1回触れる (帰還は転送ディスク)"| VIO["VIOLET-KEY (+25)"]
    RED -->|"REPAIR-ROOM 第2赤スロット<br/>(酸素 O2 修復)"| AIR["空気汚染 I-BAD-AIR 解除"]
    SLV -->|"樹上→Drive Bubble 入口解錠"| WHT["WHITE-KEY (+25)<br/>WHITE-SLOT 挿入"]
    WHT -->|"無重力軸移動 (JATO / BOMBS-AWAY)"| CTL["CONTROL-BUBBLE-ENTRANCE<br/>GOLD-KEY で解錠 (+25)"]
    CLR & BRN & PNK & GRN & BLU & VIO & GLD & AIR --> CTL
    CTL -->|"6色ロッド挿入・地球軌道設定・実行"| WIN["WIN-GAME (+25+25)<br/>計 400/400 点クリア"]
```

### 5.2 不可逆なソフトロック・即死ポイント一覧

| 箇所 / ルーチン | 条件・トリガー | 結果と復旧可否 |
|---|---|---|
| `I-BURN` / `TENTACLE-APPEARS` | シートベルト未着用で噴射・接舷を迎える | 即死（`DEATHS` +1、4 回死亡で完全終了） |
| `BUMP-FCN` (`actions.zil:2158`) | Red Dock で第 4 突起以外を先に押す、または小突起出現前に他を押す | レリーフが平滑化し `BLACK-KEY` 永久喪失（`SMOKED-GLASS` で代用は可能だが 25 点欠損） |
| `ZAP-GUN-FCN` (`actions.zil:3183`) | 銃身内の `SILVER-KEY` を抜かずに発射する | `SILVER-KEY` が暴発で `REMOVE` され **永久クリア不能** |
| `SLOT-FCN` / `I-MELTDOWN` (`emerg.zil:115`) | `ENV-COMPUTER` 電源 ON のまま `CARD` を挿す | 2 ターン後に `CARD` 焼失＆コンピュータ故障で **永久クリア不能** |
| `RED-SLOT-F` (`emerg.zil:149`) | `RED-KEY` を第 1（メタン）または第 3（アンモニア）赤スロットに挿す | `RED-KEY` 消費＋`I-POISON-AIR` 起動で **館内毒ガス化・クリア不能** |
| `I-BAD-AIR` (`emerg.zil:214`) | `AIR-COUNT > 3` まで放置（約 195〜245 ターン後） | 宇宙服を着ていても死亡、復活しても `POISON-COUNT > 3` なら即終了 |
| `FF-FCN` (`actions.zil:1611`) | ダイヤル `1` のままフォースフィールドを `ZAP` する | 内部の `BLUE-KEY` ごと消滅し **永久クリア不能** |
| `DISK-FCN` (`actions.zil:1507`) | 赤ディスクの上に青ディスクを置く（または逆） | 両ディスクが爆発消滅し、緑宇宙船からの脱出手段が断たれる |
| `NEST-FCN` (`actions.zil:3023`) | ラットアントの巣を `ZAP` する | 巣ごと `RED-KEY` が消滅し **永久クリア不能** |
| `SKELETON-FCN` / `GREEN-THREE-FCN` | 緑宇宙船で骸骨に 2 回触れる／`VIOLET-KEY` 出現後に `GREEN-THREE` へ戻る | イタチ族に襲われ即死（迷路経由の帰還は不可） |
| `I-CHIEF` / `MAZE-FCN` | 村で 10 ターン以上放置して酋長を怒らせる／迷路内でアイテムを落とす | 酋長が去り迷路進入不可／落とした物を小イタチが持ち逃げ (75% で消滅) |
| `BLACK-SLOT-FCN` (`actions.zil:3450`) | Drive Bubble 内の黒スロットに `BLACK-KEY` を挿す | 非常停止装置が作動しバッドエンド (`FINISH`) |
| `JIGS-UP` (`verbs.zil:315`) | 4 回目の死亡 (`DEATHS == 4`) または各死亡の `-10` 点 | 4 回目で完全終了。1 回でも死ぬと `-10` 点により 400 点満点不能 |

### 5.3 登場人物視点（ダイエジェティック視点）の分類

1. **物理的・工学的必然**:
   - 回転円筒の遠心力と無重力軸（`YELLOW-DOCK-EDGE` の命綱、軸付近での反作用推進 `JATO` / `BOMBS-AWAY`）、レーザー投影機（`SLIDE-PROJECTOR`）への減光フィルター（`SMOKED-GLASS` / `BLACK-KEY`）、高圧メインフレームへの通電中活線挿抜による焼損（`I-MELTDOWN`）。
2. **物語的・文化的・科学的必然**:
   - Red Dock の太陽系レリーフ（内惑星 4 番目＝地球の衛星「月」の突起）、Repair Room の原子結合図（メタン $\text{CH}_4$・酸素 $\text{O}_2$・アンモニア $\text{NH}_3$）、異星人同士の文化差（孤独な知性体 Spider への地球文化テープの贈与、寒がるイタチ酋長との宇宙服交換）。
3. **構造的・システム的不条理**:
   - 12 本のクリスタルロッドは「どのスロットにも挿せるが、間違ったスロットに挿すと無警告で消滅する（`WRONG-KEY`）」ため、やり直しが効かない場面が多い。また `ZAP-CNT = 3` の回数制限と `GREEN-THREE-FCN` の一方通行トラップは、初見では転送ディスクの温存を強いるゲーム的制約として立ちはだかる。

---

## 6. 初見の知的理想行動 vs 必須行動のギャップ & 物語・人間ドラマの再構成

### 6.1 初見の知的理想行動 vs クリア必須行動のギャップ表

| フェーズ | 初見情報のみの最も知的で理想的な行動 | コード上で実際に要求される必須行動 | ギャップの本質 |
|---|---|---|---|
| **1. 遭遇・接舷** | 探知機の反応へ即座に向かい、宇宙服を着て船外活動に備える | `CHART` の `(R, THETA, PHI)` を計算機へ手動入力・確認し、シートベルトを着けて待機（触手による強制接舷まで何もできない） | 宇宙船 I/O 欠如という設定を逆手に取った「計器読み取り＋待機」の強要 |
| **2. 環境修理** | 異星人の環境制御装置を解析して酸素を供給する | `REPAIR-ROOM` で `CARD` を拾い、`COMPUTER-ROOM` の電源を **一度切って** 挿し直し、原子図から「2 番目 ($\text{O}_2$)」を見抜く | 活線挿抜禁止の工学的常識＋化学知識のテスト |
| **3. 緑宇宙船潜入** | 酋長と友好を結び、歩いて迷路を往復して聖地を探索する | 宇宙服を譲って迷路を案内させ、**あらかじめ転送ディスクを片方外に残した状態で** 潜入し、遺骨から `VIOLET-KEY` を取った後はディスクで脱出する | 聖地冒涜による即死帰還封鎖 (`GREEN-THREE-FCN`) という一方向トラップ |
| **4. 軸移動・操縦** | 光線銃で危険物を排除しつつ、操縦室へ歩いて向かう | 銃身内の `SILVER-KEY` を抜いて弾数 (3 発) を温存し、無重力軸では不要品を投げて反作用 (`BOMBS-AWAY`) で移動する | 武器と推進剤の二重用途、かつ 4 区間移動に対して銃弾 3 発という資源不足 |

### 6.2 物語世界と人間ドラマの再構成

- **過去軸（ゲームの前提となる歴史）**:
  - 巨大なオニール型回転円筒宇宙船「スタークロス（Artifact）」は、高度な星間文明が「新たな知性種族の資格を試す」ために太陽系近傍へ送り込んだ試験場である。
  - 船内にはかつて乗組員・実験対象として収容された多様な異星種族（孤独な蜘蛛型知性体、イタチ族、かつての遭難者である緑宇宙船の宇宙飛行士、そして `YELLOW-DOCK-EDGE` で焼き焦げた異星人）の痕跡が残されている。
  - 4 回死亡時のメッセージ（`"Four failures. They would not be pleased. Such promising candidates, too."`）やエンディングのホログラム（`"Congratulations, you who have passed our test."`）が示す通り、謎の観測者たち（"They"）は候補者の失敗と成功を静かに監視している。
- **現在軸（プレイ中のドラマ）**:
  - 主人公はケレス拠点の貧しいブラックホール探査師であり、修理費すら払えない切羽詰まった状況から一攫千金を狙って未知質量へ向かう。
  - しかし探査対象は小惑星ではなく、回転する巨大人工物だった。空気の枯渇（`I-BAD-AIR`）というタイムリミットの中、主人公は船内の自動清掃機（`MOUSE`）や異星人たちと関わりながら、科学・観察・機転によって 12 本のクリスタルロッドを集め、最終的に地球への帰還軌道を設定することで「人類が星々へ飛び立つ資格」を証明する。
