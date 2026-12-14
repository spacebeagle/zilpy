# Hollywood Hijinx (Python 版) の内部構造と因果解析

ZilPy が *Hollywood Hijinx*（開発コード `ANTHILL`）の ZIL ソース (`hollywoodhijinx/`) から生成した Python 版 (`out/hollywoodhijinx/`) を、構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン・固有サブシステム・クリアを阻む因果的ターニングポイントと人間ドラマの観点から詳細に解説します。

- **ネタバレ注意:** 全 10 種の「お宝」の入手手順、各種ソフトロック・即死条件、真のクライマックスとエンディング条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントはプロジェクトルートの `GameArchitecture.md`（Stages 1–5）および `infocomGame.md` に準拠して作成しています。
- **元の ZIL の位置:** `parser.zil:143` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/hollywoodhijinx/zilmap.json` から対応を引けます。

---

## 1. 全体像 (Stage 1: 静的構成要素の棚卸し)

### 1.1 規模

数値はすべて `tools/analyze_game.py out/hollywoodhijinx` の実測出力に基づきます。

| 項目 | 数 | 補足 |
|---|---|---|
| モジュール (ZIL ファイル) | 15 | `hijinx.py` 〜 `points.py` |
| ルーチン | 617 | 動詞 162・オブジェクト 128・部屋 30・割り込み 22・事前 8・パーサー 75・動詞補助 49・共通オブジェクト 12・マクロ関数 5・その他 126 |
| 部屋 | 67 | 仮想迷路 `HEDGE-MAZE` を含む実部屋 67 室 |
| オブジェクト (部屋以外) | 177 | 「お宝」10 個を含む |
| 構文 (`SYNTAX`) | 362 | 動詞の語 131 個 |
| 割り込みの `QUEUE` 呼び出し | 37 | 割り込みルーチン (`I-*`) 22 個 |
| グローバル変数・定数 | 261 | `state` / `const` / `scratch` の総数 |
| 満点 (`SCORE-MAX`) | 150 点 | お宝 10 個 × 10 点 (`VALUE=10`) + イベント加点 50 点 |

### 1.2 モジュールと読み込みの順

メインの `hijinx.py` が ZIL の読み込み順に各モジュールを `from ... import *` で読み込み、最後に `ZG._link()` → `ZG.GO()` を呼び出します。

| # | モジュール | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---:|---:|---:|---:|---:|---|
| 1 | `hijinx` | 89 | 1 | 0 | 0 | 0 | 入口・`BIT-SYNONYM`・`PROPDEF` (`SIZE` 5, `CAPACITY` 0) |
| 2 | `misc` | 1,086 | 32 | 0 | 1 | 0 | `GO`・`MAIN-LOOP`・`PERFORM`・`CLOCKER`・`QUEUE` |
| 3 | `parser` | 2,906 | 76 | 0 | 1 | 0 | 拡張パーサー（電話番号/時刻解析、複数代名詞、`GENERIC` 解決） |
| 4 | `globals` | 522 | 22 | 0 | 21 | 0 | `GLOBAL-OBJECTS`・`LOCAL-GLOBALS` 共通オブジェクト群 |
| 5 | `syntax` | 1,578 | 1 | 0 | 0 | 362 | `DIRECTIONS`・`BUZZ`（10 曲の曲名を含む）・`SYNTAX` 362 個 |
| 6 | `verbs` | 3,335 | 217 | 0 | 0 | 0 | 標準動詞・`ITAKE` / `BOKS-BIG-ONE`・`V-PLAY`・`JIGS-UP`・`FINISH` |
| 7 | `parlor` | 1,079 | 33 | 8 | 16 | 0 | 映写室・スクリーニング室・パーラー（ピアノ傾斜ギミック）・床下 |
| 8 | `first_floor` | 2,132 | 66 | 11 | 46 | 0 | 1 階全般・地下室コンピュータ・壁金庫・ろうそく 3 体・煙突と屋根 |
| 9 | `second_floor` | 929 | 25 | 7 | 12 | 0 | 2 階全般・電話 (`V-PHONE`)・窓の袋 (`SACK`)・`I-SANDS-OF-TIME` |
| 10 | `bshelter` | 1,194 | 36 | 10 | 18 | 0 | 洞窟・水中通路 (`I-BREATH`)・防空壕シーソーと金庫 |
| 11 | `outside` | 1,257 | 42 | 19 | 22 | 0 | 屋敷周辺・バック像・大砲・崖とビーチ階段（スキー）・`I-SUNRISE` |
| 12 | `elevator` | 1,219 | 34 | 5 | 25 | 0 | 動くクローゼット昇降機・屋根裏・小道具庫（最終決戦） |
| 13 | `hedgemaze` | 1,208 | 32 | 7 | 15 | 0 | ゲームルーム（東京模型と原子力チワワ）・生垣迷路 (`HEDGE-MAZE`) |
| 14 | `map` | 318 | 0 | 0 | 0 | 0 | 生垣迷路の ASCII 地図コメント・背景解説 |
| 15 | `points` | 46 | 0 | 0 | 0 | 0 | 満点 150 点の内訳一覧コメント |

> [!NOTE]
> **生成コードについて分かったこと:** `out/hollywoodhijinx/hijinx.py` には ZIL コンパイル時ディレクティブ由来の `LINK(INSERT_FILE(...))` (13–27 行) や `BIT_SYNONYM(...)` (52 行)、また `parser.py:1756` などに `GLOBAL(...)` が未定義シンボルのまま残っています。本解析では生成コードを変更せず、AST・生成コード・ZIL 行対応を直接参照して検証しています。

### 1.3 150 点の内訳（コード検証済み）

`SCORE-MAX` は `150` 点（`verbs.py` / `ZilGlobal.py`）。すべて以下の加算箇所 (`ZG.SCORE = ...`) から成り、重複や取り逃し補填はありません。

| 種別 | 対象 / 条件 | 点数 | コード根拠 |
|---|---|---:|---|
| お宝 (10 個) | `PENGUIN`, `RUBBER-STAMP`, `CORPSE-LINE`, `GRATER`, `MASK`, `TOUPEE`, `FINCH`, `RING`, `PARKING-METER`, `FIRE-HYDRANT` | 各 10 点 (計 100 点) | `BOKS-BIG-ONE` (`verbs.py:2692-2697`) |
| イベント① | 映写機＋スライド映写機の焦点を合わせスクリーンにメッセージ投影 | 10 点 | `PROJECTION-SCREEN-F` (`parlor.py:312`) |
| イベント② | スキーを履いてビーチ階段 (`TOP-LANDING`) を滑り降りる | 10 点 | `SKI-DOWN-STAIRS` (`outside.py:1093`) |
| イベント③ | 10 個目のお宝入手後、`PEG-0` をクローゼットの穴に差し込む | 10 点 | `CLOSET-HOLE-PSEUDO` (`elevator.py:29`) |
| イベント④ | ハーマンを 3 回殴り倒した状態で丸ノコ (`SAW`) を止める | 20 点 | `SAW-F` (`elevator.py:1167`) |
| **合計** | | **150 点** | `SCORE-MAX = 150` |

---

## 2. パーサー内部処理の精密解析 (`parser.py`、Stage 2)

*Hollywood Hijinx* のパーサーは 76 個のルーチン（`analyze_game.py` 自動分類で 75 + `NOT-HERE-OBJECT-F` 等）で構成され、Z-machine v3 互換のメモリ配置を取りつつ、電話番号・時刻・複数人称代名詞・曲名直読みなどの拡張を備えています。

### 2.1 バッファとテーブルのメモリ配置

| テーブル / 定数 | サイズ / 値 | 役割と根拠 (`parser.py` / `ZilGlobal.py`) |
|---|---|---|
| `P-INBUF` | 100 バイト (`ITABLE('BYTE', 100)`) | 生入力文字列バッファ（Zork I の 120 バイトより小型） |
| `OOPS-INBUF` | 60 バイト (`ITABLE('BYTE', 60)`) | `OOPS` 修正用の退避バッファ |
| `P-LEXV` / `AGAIN-LEXV` / `RESERVE-LEXV` | 各 120 バイト | 字句テーブル。`P-LEXWORDS=1`, `P-LEXSTART=1`, `P-LEXELEN=2` (4 バイト/語) |
| `SIBREAKS` | `'.,"!?'` | 文・節・句読点の区切り文字 |
| 辞書オフセット | `P-WORDLEN=4`, `P-PSOFF=4`, `P-P1OFF=5`, `P-P1BITS=3` | Z-machine v3 標準（6 文字辞書、バイト 4 が品詞ビットマスク、バイト 5–6 が値スロット） |
| 文構造テーブル (`P-ITBL` / `P-OTBL`) | 長さ 10 (`P-ITBLLEN=9`) | `P-VERB(0)`, `P-VERBN(1)`, `P-PREP1(2)`, `P-PREP1N(3)`, `P-PREP2(4)`, `P-NC1(6)`, `P-NC1L(7)`, `P-NC2(8)`, `P-NC2L(9)` |
| 目的語テーブル | 長さ 50 (`ITABLE('NONE', 50)`) | `P-PRSO`, `P-PRSI`, `P-BUTS`, `P-MERGE`, `P-OCL1`, `P-OCL2` |
| 代名詞拡張 | 4 種 | `P-IT-OBJECT` に加え `P-HER-OBJECT`, `P-HIM-OBJECT`, `P-THEM-OBJECT` を保持 |

### 2.2 `PARSER` のパイプラインと固有拡張 (`parser.zil:143`, `parser.py:275-515`)

1. **入力ソース優先順位**: `RESERVE-PTR`（`AGAIN` 後の残余文）→ `P-CONT`（`THEN` / ピリオド区切りの連続コマンド）→ `READ(P-INBUF, P-LEXV)`（新規入力）。
2. **`OOPS` / `AGAIN`(`G`)**: `OOPS-TABLE` (`O-PTR`, `O-START`, `O-LENGTH`, `O-END`) により未知語のみをインプレース置換して再解析。
3. **電話番号・時刻パーサー (`NUMBER?`、`parser.zil:991`, `parser.py:995`)**:
   - ハイフン `-` (ASCII 45) または 7 桁連続数値 (`CNT == 7`) を検出すると、前半 3 桁を `P-EXCHANGE`、後半 4 桁を `P-NUMBER` に格納して単語を `'intnum'` に書き換えます（`call 576-3190` に対応）。
   - コロン `:` (ASCII 58) を検出すると時刻として解釈し、1〜7 時を午後（+12 時間）に自動変換します。
4. **構文照合と補完 (`SYNTAX-CHECK`, `GWIM`, `ORPHAN`)**:
   - `VERBS` テーブル (`255 - VERB`) から長さ `P-SYNLEN = 8` の構文エントリを走査し、一致しない場合は 1 語補完 `GWIM` → 失敗時に聞き返し `ORPHAN`（`P-OFLAG = True`）へ進みます。
5. **目的語解決 (`GET-OBJECT`、`parser.zil:1762`, `parser.py:1909`)**:
   - `P-SLOCBITS = -1`（全スコープ）と `XBITS`（構文指定スコープ）の 2 パス探索を行い、曖昧性 (`LEN > 1`) が残った場合は対象オブジェクトの `GENERIC` プロパティを呼び出して自動解決を試み、解決できなければ `WHICH-PRINT` + `ORPHAN` に回します。
6. **自動所持チェック (`ITAKE-CHECK`、`parser.zil:2135`, `parser.py:2300`)**:
   - `SHAVE` / `STAKE` 検査に加え、**「バケツがペグに掛かっている (`ULTIMATELY-IN?(OBJ, BUCKET) and BUCKET-PEG`) 場合は自動取得を拒否する」** 固有ガードが入っています。
7. **暗闇判定の水中プール継承 (`LIT?`、`parser.zil:2269`, `parser.py:2441`)**:
   - 通常は `ONBIT` 部屋または `DO-SL` による光源探索で判定しますが、`ON-POOL-1` は `LIT?(BOAT-DOCK)`、`ON-POOL-2` は `LIT?(LEDGE)` を再帰呼び出しして岸辺の明かりを共有します。

### 2.3 通常パーサーをバイパスする `READ()` 呼び出し箇所

`Select-String -Path out\hollywoodhijinx\*.py -Pattern "READ\("` による全検索の結果、通常パーサー以外の `READ()` は次の 2 箇所のみであり、**Zork I の `LOUD-ROOM` のような「パズル用のパーサー乗っ取り部屋」は存在しません**。

- `verbs.py:939` (`FINISH`): 死亡／終了時の `RESTART / RESTORE / QUIT` 入力待ち。
- `verbs.py:3289` (`YES?`): 終了確認などの Y/N 入力待ち (`YES-INBUF`, `YES-LEXV`)。

一方、ピアノ演奏の `V-PLAY` (`verbs.zil:1673`, `verbs.py:1786`) は `BUZZ` 語に登録された 10 曲の曲名（`'yester'`, `'greens'`, `'camelo'`, `'stardu'`, `'misty'`, `'people'`, `'feelin'`, `'tomorr'`, `'tonigh'`, `'oklaho'`）を `P-LEXV` (`P-SENTENCE + P-LEXELEN`) から直接読み取って `SONG-NUMBER` と照合する仕組みを採用しています。

---

## 3. 世界反映パイプラインと固有サブシステム (Stage 3)

### 3.1 `MAIN-LOOP` → `PERFORM` → `CLOCKER` の全体像

```mermaid
flowchart TD
    IN["入力 / P-CONT / RESERVE-PTR"] --> PAR["PARSER()"]
    PAR -->|P-WON = False| CLR["P-CONT = False (時計停止)"]
    PAR -->|P-WON = True| IT["IT を P-IT-OBJECT に置換"]
    IT --> LOOP["単数/複数/方向移動の展開"]
    LOOP --> PERF["PERFORM(PRSA, PRSO, PRSI)"]
    PERF --> DISP["NOT-HERE -> WINNER -> LOC(M-BEG) -> PRE-* -> CONTFCN(PRSI) -> PRSI -> CONTFCN(PRSO) -> PRSO -> V-*"]
    DISP -->|M-FATAL != 2 & not GAME-VERB?| MEND["HERE.ACTION(M-END)"]
    DISP -->|M-FATAL == 2| ABORT["P-CONT = False (連続コマンド中断)"]
    MEND --> CLKCHECK{"GAME-VERB?() == False"}
    ABORT --> CLKCHECK
    CLKCHECK -->|True| CLK["CLOCKER() 実行・MOVES += 1"]
    CLKCHECK -->|False| SKIP["時計スキップ"]
```

- **時計をスキップするメタ動詞 (`GAME-VERB?`、`misc.zil:583`, `misc.py:651`)**: `BRIEF`, `SCORE`, `VERBOSE`, `QUIT`, `RESTART`, `RESTORE`, `SAVE`, `SCRIPT`, `SUPER-BRIEF`, `TELL`, `UNSCRIPT`, `VERSION`, `TIME` の 13 種。
- **`CLOCKER()` (`misc.zil:766`, `misc.py:862`)**: `C-TABLE`（長さ 52、1 エントリ 4 ワード）を走査し、毎ターン実行のデーモン (`TICK == -1`) とカウントダウン型タイマー (`TICK > 0`) を発火させた後、`ZG.MOVES += 1` を行います。`QUEUE()` が `CLOCK-HAND` より後ろのスロットに登録された場合は `-(TICK + 3)` で遅延補正されます。

### 3.2 代表コマンドのエンドツーエンド・トレース

1. **電話による秘密の吐き出し (`call 576-3190`)**:
   - `PARSER` 内の `NUMBER?` が `576-3190` を `P-EXCHANGE = 576`, `P-NUMBER = 3190`, 語彙 `intnum` に変換 → `SYNTAX CALL OBJECT = V-PHONE` に一致。
   - `V-PHONE` (`second_floor.py:642-646`) が `CARDS-RIGHT-BIT`（7 枚のパンチカードを `COMPUTER` に入力済み）を確認 → `PHONE-DEAD-BIT` を立て、`MOVE(TOUPEE, HOPPER)` を実行 → 留守電メッセージ出力 → `CLOCKER` が `MOVES` を進める。
2. **10 個目のお宝取得 (`take ring` 等)**:
   - `MAIN-LOOP` → `PERFORM(V?TAKE, RING)` → `V-TAKE` → `ITAKE` → `BOKS-BIG-ONE(RING)` (`verbs.py:2692`)。
   - `VALUE` (10) を `SCORE` に加算し `VALUE=0` にクリア、`TREASURES-FOUND` を `10` にインクリメント → `MOVE(PEG-0, HERE)`, `MOVE(NOTE, HERE)` を実行し、ペグとメモが出現。
3. **最終決戦の停止 (`turn off saw`)**:
   - `SYNTAX TURN OFF OBJECT = V-LAMP-OFF` → `SAW-F` (`elevator.py:1165`) が `HERMAN-DOWN == True` を検証 → `SCORE += 20` (計 150 点) → ヒルデガルド伯母の告白テキスト出力 → `FINISH()` でゲームクリア。

### 3.3 本作固有の 4 大サブシステム

1. **時間軸と強制タイムアップ (`I-SANDS-OF-TIME` & `I-SUNRISE`)**:
   - ゲーム開始時は午後 9:00 (`MOVES = 0`、`MINUTES = MOVES + 1260`)。
   - `I-SUNRISE` (`bshelter.py:1169`): `MOVES == 547` (6:07 AM) で夜明け、`MOVES == 557` (6:17 AM) で窓のある全室に `ONBIT` を付与。
   - `I-SANDS-OF-TIME` (`second_floor.py:808`): `MOVES == 599` (残り 2 時間) → `659` (残り 1 時間) → `689` (残り 30 分) → `719` (9:00 AM タイムアップ、強制 `FINISH()`)。
2. **単一部屋仮想生垣迷路 (`HEDGE-MAZE` + `HM-TABLE` + `HEDGE-OBJECTS-TABLE`)**:
   - 700 セル（実質 36×20 マップ、`HM-TABLE` 長さ 700）の 2 次元格子を 1 つの部屋 `HEDGE-MAZE` で表現。移動は `N(-1), S(+1), E(+20), W(-20)` のビットフラグ `HM-BITS` に従い、交差点 (`HM-TABLE[nr] != 0`) まで自動直進 (`HEDGE-WALK`)。入り口は `HM-ROOM = 439`、中心部 (`HEART-OF-MAZE`) への南出口は `HM-ROOM = 388`。
3. **ミニチュア東京戦術パズル (`TOKYO` + 5 色ボタン)**:
   - `DOG-LOC` (`1..10`)、`HIT-POINTS`、`DOG-BREATH` (`3`)、`BURN-DOME` (`3`)、`TANKS-LEFT` (`2`)、`PLANES-LEFT` (`2`)、`ROCKET-LIFE` (`4`) によるターン制ミニゲーム。緑（前進）・黒（踏み潰し）・白（叩き落とし）・青（指輪を掴む）・赤（原子力火炎ブレス）の 5 ボタンで操作。
4. **3 階建て＋屋根裏の重り連動クローゼット昇降機 (`CLOSET` / `CLOSET-TOP` / `SHAFT-BOTTOM`)**:
   - `PEG-1` (地下), `PEG-2` (1 階フォイヤー), `PEG-3` (2 階廊下) の 3 本のペグと、穴の空いたバケツの滴下タイマー `I-DRIP` (`AMOUNT-OF-WATER` 26→0) を組み合わせ、クローゼットが 1 階にある状態で 2 階から `CLOSET-TOP`（屋根の上）に乗り、遅延作動で `ATTIC` へ上昇する。

---

## 4. 因果的ターニングポイントと障壁解析 (Stage 4)

### 4.1 必須進行グラフ

```mermaid
flowchart TD
    START["South Junction (開始)"] --> BUCK["バック像を W -> E -> N 回転"]
    BUCK --> HOUSE["屋敷内へ (1階・地下・2階)"]
    HOUSE --> PROJ["映写室 (+10) -> ピアノ曲名特定"]
    PROJ --> PIANO["ピアノ北押し -> 南柱除去 -> 南2回押しで傾斜"]
    PIANO --> METER["1. Parking Meter"]
    HOUSE --> CHIM["暖炉レンガ抜き -> Indigo Card & 煙突頂上"]
    CHIM --> PENG["2. Penguin"]
    HOUSE --> CAND["3本のロウソク指の数 -> 壁金庫 R3-L7-R5"]
    CAND --> GRATER["3. Grater (+ Green Card)"]
    HOUSE --> COMP["7色のカード収集 -> コンピュータ -> 電話 576-3190"]
    COMP --> TOUPEE["4. Toupee"]
    HOUSE --> SACK["2階東廊下: 袋を掴んでから窓を開ける"]
    SACK --> FINCH["5. Finch"]
    HOUSE --> TOKYO["ゲームルーム: 東京模型 (緑/黒/白/青/赤)"]
    TOKYO --> RING["6. Ring"]
    HOUSE --> MAZE["生垣迷路 (388南) + シャベル"]
    MAZE --> STAMP["7. Rubber Stamp"]
    HOUSE --> BUCKET["水入りバケツを3番ペグに掛け Closet-Top で屋根裏へ"]
    BUCKET --> HYDRANT["8. Fire Hydrant"]
    HOUSE --> CLIFF["大砲点火 (+10スキー) & 崖ハッチ開放"]
    CLIFF --> MASK["9. Mask"]
    CLIFF --> SHELTER["ロウ塗りマッチで水中通路 -> 防空壕シーソー -> 金庫 L4-R5-L7"]
    SHELTER --> CORPSE["10. Corpse Line"]
    CORPSE --> PEG0["10個目取得で Peg-0 & Note 出現"]
    PEG0 --> VAULT["クローゼットの穴に Peg-0 (+10) -> Prop Vault"]
    VAULT --> CLIMAX["ハーマンを小道具で3回殴る -> 丸ノコ停止 (+20) -> 勝利!"]
```

### 4.2 取り返しのつかないソフトロック＆即死トラップ一覧

| 現象 / 箇所 | 種別 | コード上の条件と結果 | 回避策 |
|---|---|---|---|
| **赤ボタンの無駄撃ち** (`hedgemaze.py:373`) | 静かなソフトロック | `DOG-BREATH` は初期値 **3**、プラスチックドームを溶かすのにも **3 回** (`BURN-DOME: 3→0`) 必要。`DOG-LOC == 10` 以外で 1 回でも赤ボタンを押すと `RING` が永久取得不能 | 飛行機は白ボタン、ロケット/トラックは黒ボタンで倒し、赤ボタンは `DOG-LOC == 10` まで温存する |
| **パーラーの逆方向傾斜** (`parlor.py:684`) | 静かなソフトロック | `TO-FIRST-SECRET-ROOM` は `TIPPED == CRAWL-SPACE-SOUTH` のみ許可。`ROUND-POST` を抜いて北へ傾けると床が固定され `PARKING-METER` が永久取得不能 | 必ず先にピアノを **北** へ押し、南ニッチの `SQUARE-POST` を抜いてから **南** へ 2 回押す |
| **窓の袋を掴まずに開窓** (`second_floor.py:196`) | 静かなソフトロック | `HAND-ON-SACK-BIT` なしで `SACK-WINDOW` を開けると袋がパティオへ落下し `BREAK-FINCH` で `FINCH` の `VALUE = 0`。10 個達成が永久不能 | 必ず先に `take sack` してから `open window` |
| **A Corpse Line を映写** (`parlor.py:126`) | 即死 (`JIGS-UP`) | `CORPSE-LINE` を映写機に入れて再生すると恐怖で心臓発作 (`parlor.py:185`) | 絶対に映写機に `CORPSE-LINE` を入れない |
| **ハッチ閉鎖のままシーソー射出** (`bshelter.py:1155`) | 即死 (`JIGS-UP`) | `CLIFF` 側で `HATCH` を開けずにロープを焼き切ると天井の鋼鉄ハッチに激突死 | 先に `CLIFF` で `open hatch` してから防空壕へ行く |
| **昇降機不在の縦穴進入 / 地下待ち** (`elevator.py:428, 836`) | 即死 (`JIGS-UP`) | クローゼットがない階から縦穴に入ると墜落死。`SHAFT-BOTTOM` にいる時に `PEG-1` で降下させると圧死 | 移動前に階を確認する |
| **ダウン状態のハーマンを追撃** (`elevator.py:1092`) | バッドエンド (`FINISH`) | `HERMAN-HITS == 3` で `HERMAN-DOWN = True` になった後、さらに攻撃するとハーマン殺害と同時に伯母も丸ノコで死亡 | 3 回殴ったら即 `turn off saw` |
| **9:00 AM タイムアップ** (`second_floor.py:808`) | 敗北エンド (`FINISH`) | 10 個すべてを居間に揃えても、`PEG-0` で小道具庫へ行かなければ「メモの指示に従わなかった」として遺産相続失敗 | `MOVES == 719` までに `PEG-0` を穴へ入れる |

### 4.3 登場人物視点（ダイエジェティック視点）の 3 層分類

- **物理的・工学的必然**: パーラー床のシーソー傾斜、バケツの水漏れによる重り遅延リフト、マッチ頭のロウ防水、防空壕のシーソー射出（ハッチ未開放での衝突）。いずれも物理因果が明確。
- **物語的・儀式的必然**: 映画プロップの仕掛けを解くことで遺産の継承者としての機転を試すという伯母と叔父の遺言設定。
- **構造的・システム的不条理**: 赤ボタンの回数制限（3 回）が明示されず 1 回の誤用で詰む点、また「どの順番でもよい 10 個目のお宝」を取った瞬間に必ずその裏から `PEG-0` とメモが出現するメタ的演出。

---

## 5. 初見の知的理想行動 vs 必須行動 ＆ 人間ドラマの再構成 (Stage 5)

### 5.1 初見の知的理想行動 vs 必須行動のギャップ

ゲーム開始時、プレイヤーは弁護士から「一晩で 10 個の『お宝』を見つけて朝 9 時に居間へ持ってくること」と告げられます。しかし、この説明を真に受けて行動すると以下のギャップに直面します。

| フェーズ | 初見情報から導かれる知的・理想的な行動 | コード上でクリアに要求される必須行動 | ギャップの本質 |
|---|---|---|---|
| **遺産条件の解釈** | 10 個のお宝を集めて居間に並べ、朝 9 時まで居間で弁護士を待つ | 10 個目取得時に出現する `PEG-0` をクローゼットの穴に差し込み、地下の小道具庫へ降りる | **ミスリード（物語的仕掛け）**: 弁護士の言葉自体が伯母の狂言の一部であり、9 時まで待つと無条件で失敗する (`I-SANDS-OF-TIME`) |
| **東京模型の防衛** | 危険なロケットや戦闘機を原子力チワワの強力な火炎ブレス（赤ボタン）で焼き払う | 火炎ブレスは 1 回も使わず、白・黒ボタンだけで敵を排除し、赤ボタン 3 回をすべてドーム溶融に使う | **厳密資源制約**: 内部カウンタ `DOG-BREATH == 3` の事前告知がないため、合理的判断がソフトロックを招く |
| **窓に挟まった袋** | まず閉まっている窓を開けて、挟まっている袋を取り出す | 先に `take sack` で片手を添えてから `open window` する | **物理的即応**: 先に窓を開けると重力で落下し中身が砕ける（取り返しがつかない） |

### 5.2 2 つの時間軸で再構成する人間ドラマ

1. **過去軸（開始前の背景）**:
   - B 級ホラー映画の帝王だった叔父バディ（Uncle Buddy）は、自身の怪作『A Corpse Line』の試写中に試写室で心臓発作を起こして急死。
   - 残された伯母ヒルデガルド（Aunt Hildegarde）はスタジオを売却して巨万の富を築いた後、一族の遺産とスタジオを託すに足る「機転と勇気」を持つ後継者を見極めるため、**自らの死を偽装**し、屋敷全体に映画の小道具を応用した壮大なトレジャーハントを仕掛けました。
2. **現在軸（ゲーム中の裏ドラマ）**:
   - プレイヤーが屋敷を探索している間、伯母ヒルデガルドは屋敷内からその進捗を密かに見守っていました（`SAW-F` での伯母の証言）。
   - しかし、遺産を横取りしようと企む幼馴染のいとこハーマン（Cousin Herman）が屋敷に忍び込み、伯母を殴って気絶させ、地下の小道具庫（`PROP-VAULT`）の大型丸ノコのベルトコンベアに縛り付けます。
   - プレイヤーが 10 個のお宝を揃えて伯母のメモ（「おめでとうパンプキン！ 下に降りておいで」）に従い秘密のシュートを滑り落ちた瞬間、プレイヤーは「偽装された遺産テスト」から「現実の殺人未遂現場」へと放り込まれ、叔父の映画用小道具を武器にハーマンを打ち倒して伯母を救出することで、真の後継者として認められます。
