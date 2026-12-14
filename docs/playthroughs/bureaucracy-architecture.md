# BUREAUCRACY (Python 版) の内部構造・EZIP パーサー・因果障壁・人間ドラマ解析

ZilPy が Infocom の風刺コメディ・アドベンチャー *Bureaucracy*（1987 年、Douglas Adams 原案・Infocom 開発）の ZIL ソース (`bureaucracy/`) から生成した Python 版 (`out/bureaucracy/`) を、静的構成要素・EZIP (Version 4) パーサーと 1 キー入力 UI（申請書・Boysenberry・DVH2 ハッキング）・血圧／空腹／ランダム迷惑 NPC サブシステム・クリアを阻む因果的ターニングポイント・初見の知的理想行動と現実の官僚制／悪意あるハッカーのドラマの観点から詳細に解説します。

- **ネタバレ注意:** 冒頭のソフトウェアライセンス申請書から街・銀行・空港・XXJet 墜落・ザラガサの部族・対数迷路・DVH2 メインフレーム破壊・エンディングまで全貌を記載しています。
- **解析手順の再現性:** 本ドキュメントの作成に用いた解析計画は、プロジェクトルートの `GameArchitecture.md`（Stage 1〜5）および `infocomGame.md` に準拠しています。
- **元の ZIL の位置:** `parser.zil:159` のように記載します。生成コードの `# zil:` 注記および `out/bureaucracy/zilmap.json` から対応を引けます。

---

## 1. 全体像

### 1.1 規模

`tools/analyze_game.py out/bureaucracy` の静的棚卸しによる実数は次のとおりです。

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 27 |
| ルーチン | 1,230 |
| 部屋 | 50（自宅・街・タクシー 19 ＋ 銀行 1 ＋ 空港 11 ＋ マクナブ要塞 4 ＋ XXJet 機内・空中 6 ＋ ザラガサ 4 ＋ 迷路・秘密基地 5） |
| オブジェクト (部屋以外) | 205（部屋と合わせて計 255 個） |
| 構文 (`SYNTAX`) | 642（動詞の語 209 個） |
| 割り込みのルーチン (`I-*` 等) | 51（`QUEUE` 呼び出し 34 箇所） |
| グローバル変数・定数 | 373 |
| 最大スコア (`MAX-GAME-SCORE`) | 21 点（`VALUE` / `TVALUE` プロパティは使わず、`UPDATE-SCORE` によるイベント加点制） |

ルーチンを役割別に分類すると次のとおりです。

| 役割 | 数 | 例 |
|---|---|---|
| そのほか | 567 | `MAIN-LOOP`、`CHECK-MAZE`、`UPDATE-BP`、`FILL-FORM`、`COMPUTER-LOOP`、`TELLER-F` |
| 動詞のアクション (`V-*`) | 218 | `V-SCORE`、`V-QUIT`、`V-READ`、`V-WALK`、`V-ASK-ABOUT`、`V-STINGLAI` |
| オブジェクトのアクション | 184 | `COMPUTER-F`、`JACK-F`、`CHUTE-F`、`ODD-GATE-F`、`END-MAIL-F`、`CHECK-F` |
| そのほか (パーサー) | 75 | `PARSER`、`PERFORM`、`SYNTAX-CHECK`、`GET-OBJECT`、`FAKE-VERB/NOUN`、`STUFF-WORD` |
| そのほか (動詞の補助) | 70 | `GOTO`、`UPDATE-SCORE`、`SAY-SCORE-UPDATE`、`CHECK-MUNG`、`ASK-FOR-STINGLAI` |
| 割り込み (`I-*`) | 51 | `I-BLOOD-PRESSURE`、`I-HUNGER`、`I-NERD`、`I-DOORBELL`、`I-DMAN`、`I-SPY`、`I-PLANE-ARRIVES`、`I-COMPUTER-DIES` |
| 部屋のアクション | 45 | `FROOM-F`、`BANK-F`、`MAZE-ROOM-F`、`LANDING-STRIP-F`、`IN-TOWER-F` |
| 事前アクション (`PRE-*`) | 16 | `PRE-TAKE`、`PRE-DROP`、`PRE-PUT`、`PRE-GIVE`、`PRE-TRADE-FOR` |
| そのほか (時計) | 4 | `CLOCKER`、`QUEUE`、`DEQUEUE` |

### 1.2 モジュールと読み込みの順 (`b.py`)

`b.py` は `VERSION('EZIP')`・`FUNNY_GLOBALS_p()`・`FREQUENT_WORDS_p()` を宣言し、以下の順で 26 モジュールを読み込みます（本体 `b.py` を含め全 27 モジュール）。

| # | モジュール | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---|---|---|---|---|---|
| 1 | `b` | 106 | 0 | 0 | 0 | 0 | エントリポイント (`b.zil`)。`VERSION('EZIP')`、読み込み順、最後尾で `ZG._link(); ZG.GO()` |
| 2 | `random_globals` | 99 | 0 | 0 | 0 | 0 | ゲーム全体の状態フラグ (`END-GAME?` 等) |
| 3 | `old_parserdefs` | 209 | 0 | 0 | 0 | 0 | EZIP 定数 (`P-PSOFF=6`, `P-P1OFF=7`, `P-P1BITS=3`)、`M-*` 定数、`WT?` / `DEBUGGING-CODE` マクロ |
| 4 | `formdefs` | 189 | 0 | 0 | 0 | 0 | 電子申請書 (`FIELD` 構造体・`BUILD-FORM` マクロ・座標定数) |
| 5 | `bankdefs` | 61 | 0 | 0 | 0 | 0 | 銀行窓口・出入金フォーム・口座残高用 `DEFINE-GLOBALS` |
| 6 | `computerdefs` | 228 | 0 | 0 | 0 | 0 | Boysenberry / DVH2 用 `COMPUTER-GLOBALS` (`WILL-WIN?`, `COMPUTER-DEAD?` 等) |
| 7 | `xxjetdefs` | 112 | 0 | 0 | 0 | 0 | XXJet 機内イベント用状態定義 |
| 8 | `macros` | 439 | 0 | 0 | 0 | 0 | `IS?`, `MAKE`, `UNMAKE`, `T?`, `THIS-PRSO?`, `PROB` 等 |
| 9 | `syntax` | 2,323 | 0 | 0 | 0 | 642 | 語彙と 642 構文（`STINGLAI`、`CASH`、`SIGN`、会話系等） |
| 10 | `misc` | 1,406 | 79 | 0 | 10 | 0 | `DO-MAIN-LOOP`、`MAIN-LOOP`、`DISPLAY-PLACE`、`DISPLAY-BP`、`I-HUNGER` |
| 11 | `clocker` | 199 | 5 | 0 | 0 | 0 | `QUEUE`、`DEQUEUE`、`CLOCKER`、`I-BLOOD-PRESSURE` |
| 12 | `parser` | 3,350 | 77 | 0 | 3 | 0 | EZIP パーサー (`PARSER`、`PERFORM`、`STUFF-WORD`、`FAKE-VERB/NOUN`) |
| 13 | `other_misc` | 857 | 26 | 0 | 15 | 0 | `DO-FORM?`、`GO`、`INIT-STATUS-LINE`、共通小物 |
| 14 | `verbs` | 4,840 | 305 | 0 | 2 | 0 | 標準動詞群、`V-SCORE`、`UPDATE-BP`、`UPDATE-SCORE`、郵便漁り |
| 15 | `events` | 1,358 | 29 | 0 | 0 | 0 | `I-DMAN`、`I-MATRON-ANSWERS`、`I-ROBBERS`、`LLAMA-TABLE` |
| 16 | `people` | 1,526 | 43 | 0 | 14 | 0 | `CLERK-F`、`AGENT-F`、`MATRON-F`、`MOUSY-F`、`I-DOORBELL`、`I-NERD` |
| 17 | `places` | 1,375 | 44 | 18 | 6 | 0 | 自宅・街 18 部屋、`JIGS-UP` |
| 18 | `things` | 4,920 | 157 | 1 | 78 | 0 | `CAB-ROOM`、`WALLET`、`BEEZER`、`COMPUTER`、`JACK`、`MPLUG`、`CHECK`、`BOSS-CHECK` |
| 19 | `forms` | 678 | 28 | 0 | 0 | 0 | `GET-FORM`、`FILL-FORM`、`LICENSE-FORM`（全 14 項目）、`DRAW-FORM` |
| 20 | `computer` | 1,245 | 53 | 0 | 0 | 0 | `START-COMPUTER`、`COMPUTER-LOOP`、`RUN-TELE-COMM`、`DO-LOGIN`、`CHECK-WINNING?`、`I-COMPUTER-DIES` |
| 21 | `nnairport` | 3,110 | 104 | 11 | 22 | 0 | 空港 11 部屋、窓口、柱とスピーカー配線、ダクト、管制塔 |
| 22 | `paranoid` | 1,793 | 48 | 4 | 17 | 0 | マクナブ要塞 4 部屋、`I-SPY`、地下牢 (`JAIL`) と発電機・電動ノコギリ |
| 23 | `zalagasa` | 700 | 22 | 4 | 8 | 0 | ザラガサ 4 部屋、`NATIVES-REACT`、`ODD-GATE-F`、`RANDOM-CARTRIDGE` |
| 24 | `maze` | 835 | 23 | 5 | 5 | 0 | 対数迷路 `MAZE-ROOM`、`IN-COMPLEX`、`LANDING-STRIP`、`I-PLANE-ARRIVES`、`END-MAIL-F` |
| 25 | `mumble` | 543 | 10 | 0 | 0 | 0 | 補助・デバッグ/テスト用ルーチン |
| 26 | `bank` | 1,706 | 54 | 1 | 6 | 0 | Fillmore Fiduciary Trust 銀行 (`BANK`、`TELLER-F`、出入金フォーム) |
| 27 | `xxjet` | 3,867 | 123 | 6 | 19 | 0 | XXJet 機内・落下 6 部屋、`ASK-FOR-STINGLAI`、`CHUTE-F`、`GO-OUTSIDE-PLANE` |

### 1.3 EZIP (Version 4 / "Interactive Fiction PLUS") 世代の特性

*Bureaucracy* は `b.zil` で `VERSION('EZIP')` を宣言した Version 4 作品であり、*AMFV*・*Trinity* と共通する EZIP 世代の高度な画面・入力・辞書制御を備えています。

1. **9 文字辞書とオフセット (`old_parserdefs.py:46-57`, `old-parserdefs.zil:33-41`)**: V3 の 6 文字（4 バイト）から 9 文字（6 バイト）へ拡張され、`P-PSOFF = 6`、`P-P1OFF = 7`、`P-P1BITS = 3`、`P-WORDLEN = 4` が定義されています。
2. **ステータス行の右端血圧表示 (`other_misc.py:133`, `misc.py:486, 539`)**: `INIT-STATUS-LINE` が `SPLIT(1)` で上端 1 行を確保し、画面幅 `WIDTH >= 64` なら右端に `Blood Pressure:`（64 未満なら `BP:`）を描画します。毎ターン入力直前に `DISPLAY-PLACE()` と `DISPLAY-BP()` が差分のみを再描画します。
3. **`INPUT(1)` による 1 キー UI の多用**:
   - **電子申請書 (`forms.py:178, 440`)**: `GET-FORM` および `FILL-FORM` が `SPLIT(HEIGHT - 1)` によるフォーム画面上で 1 文字単位の入力処理・カーソル移動・`^` による前項目戻りを実行します。
   - **Boysenberry & DVH2 ハッキング (`computer.py:115, 624, 691`)**: 画面を 4 象限に分割し、`INPUT(1)` で擬似 OS（CHA/OS）のコマンド行・パスワード隠蔽入力 (`COMMAND-PASSWORD`)・ファイル操作を実現しています。
   - **機内電話 (`xxjet.py:1751`)** や **電子マニュアル/各種 UI (`things.py:2689`)** でも 1 キー入力が使われます。
4. **総オブジェクト数 255（部屋 50 + オブジェクト 205）**: 合計がちょうど 255 個ですが、EZIP の 9 文字辞書・`SPLIT`・`CURSET`・`HLIGHT`・`INPUT(1)`・`SOUND(1)` をフル活用しています。

---

## 2. パーサー内部構造の精密解析 (`parser.py` / `old_parserdefs.py`)

### 2.1 バッファとテーブルのメモリ配置

- **生入力バッファ (`parser.py:76-80, 138`)**: `P-INBUF`、`RESERVE-INBUF`、`OOPS-INBUF` はいずれも `ITABLE(99, ('BYTE', 'LENGTH'), 0)`（最大 99 バイト）です。
- **字句テーブル (`parser.py:74, 130-133`)**: `P-LEXV`、`AGAIN-LEXV`、`RESERVE-LEXV` は `ITABLE(59, ('LEXV',), 0, TBYTE(0), TBYTE(0))` で、`P-LEXWORDS = 1`、`P-LEXSTART = 1`、`P-LEXELEN = 2`（1 語あたり 2 ワード＝4 バイト）。
- **区切り文字 (`parser.py:13`)**: `SETG20(SIBREAKS, '.,"!?')` に加え、`VOC('#', 'BUZZ')` が定義されています。
- **文構造テーブル (`parser.py:108-118`)**: `P-ITBL` / `P-OTBL` は 10 ワード (`P-ITBLLEN = 9`: `P-VERB=0`, `P-VERBN=1`, `P-PREP1=2`, `P-PREP1N=3`, `P-PREP2=4`, `5=予約`, `P-NC1=6`, `P-NC1L=7`, `P-NC2=8`, `P-NC2L=9`)。`P-VTBL` / `P-OVTBL` は 4 ワード。
- **目的語格納テーブル (`parser.py:45-48`)**: `P-PRSO`、`P-PRSI`、`P-BUTS`、`P-MERGE` は各 32 ワード、`P-OCL1` / `P-OCL2` は各 25 ワードです。

### 2.2 `PARSER` の処理パイプライン (`parser.zil:159`)

```mermaid
flowchart TD
    IN["入力ソース選択<br/>1. RESERVE-PTR (FAKE-VERB/NOUN)<br/>2. P-CONT (複数文)<br/>3. DISPLAY-PLACE + DISPLAY-BP + ZREAD"] --> PRE["前処理<br/>quote / then / please / so / go+動詞 除去"]
    PRE --> META["メタ語処理<br/>OOPS (OOPS-TABLE/AGAIN-LEXV 置換)<br/>AGAIN / G (P-OTBL 復元)"]
    META --> SCAN["字句走査・名詞句切り出し<br/>方向ショートカット / NPC命令 / THEN分割"]
    SCAN --> SYN["構文照合 & 補完<br/>SYNTAX-CHECK / GWIM / ORPHAN"]
    SYN --> OBJ["目的語解決<br/>SNARF-OBJECTS / GET-OBJECT / GLOBAL-CHECK"]
    OBJ --> CHK["最終検証<br/>MANY-CHECK / TAKE-CHECK"]
```

1. **特殊ヘルパー `STUFF-WORD` と `FAKE-VERB/NOUN` (`parser.zil:100, 139`)**: ゲーム内イベントから擬似コマンドを注入するための機構で、`DIROUT(D_TABLE_ON, RESERVE-INBUF)` を使って辞書語を文字列として `RESERVE-INBUF` に書き出し、`RESERVE-PTR = 1` を立てて `PARSER(True)` → `MAIN-LOOP(False, True)` を再帰実行します。
2. **聞き返し (Orphan) 失敗時の血圧ペナルティ (`misc.zil:260` 付近 / `misc.py:314-315`)**: `P-WON` が偽で、かつ直前が聞き返し状態 (`P-OFLAG` が真) だった場合、`MAIN-LOOP` が直接 `ZG.UPDATE_BP(2)` を呼び出します。つまり **パーサーの聞き返しに正しく答えられないだけでもプレイヤーの血圧が上がる** 設計になっています。
3. **パーサー外 `READ` / `ZREAD`・`INPUT(1)` 呼び出し箇所**:
   - `DO-FORM?` (`other_misc.py:21`): ゲーム起動直後の `RESTORE` / `$VERIFY` / `QUICKLY`（申請書スキップ）判定。
   - `JIGS-UP` (`places.py:1362`): 死亡時の `RESTORE` / `RESTART` / `QUIT` ループ。
   - `V-QUIT` (`verbs.py:213, 269`): 終了確認の `Y/N`。
   - `FILL-FORM` / `GET-FORM` (`forms.py:178, 440`)、`COMPUTER-LOOP` / `DO-LOGIN` (`computer.py:115, 624, 691`)、`AIRPHONE` (`xxjet.py:1751`): いずれも `INPUT(1)` によるリアルタイム 1 キー入力UI。

---

## 3. 世界反映パイプライン・固有サブシステム (`misc.py` / `clocker.py` / `verbs.py`)

### 3.1 `MAIN-LOOP` → `PERFORM` → `CLOCKER`

1. **`MAIN-LOOP` (`misc.zil:98`, `misc.py:147`)**:
   - `QCONTEXT-ROOM` にいなければ `QCONTEXT = False` にリセット。
   - `IT` (`P-IT-OBJECT`) を `P-PRSI` / `P-PRSO` 内で展開。
   - 複数目的語 (`NUM > 1`) の場合、`DONT-ALL?`（`POCKET` 自身・着用物 `WORN`・`NOALL`・`LLAMA-PEN` 内等を除外）と `ACCESSIBLE?` を検証して順次 `PERFORM` を実行。
   - **時計を止める条件 (`misc.py:320`)**: `P-WON` が真、かつ `FAKE?` が偽、かつ `GROUP?` が偽、かつ `V != FATAL-VALUE`、かつ `not GAME-VERB?()`（`INVENTORY`, `TELL`, `TIME`, `SCORE`, `SAVE`, `RESTORE`, `SCRIPT`, `UNSCRIPT`, `DIAGNOSE`, `HELP`, `VERBOSE`, `BRIEF`, `SUPER-BRIEF`, `VERSION`, `QUIT`, `$REFRESH`, `$VERIFY`, `$ID`, `NOTIFY`, `$COMMAND`, `$UNRECORD`, `$RANDOM`）、かつ `not VERB?('SAY')` のときのみ `CLOCKER()` を呼び出します。
2. **`PERFORM` (`parser.zil:785`, `parser.py:760`)**:
   - `(PRSA, PRSO, PRSI, NOW-PRSI?)` をローカル変数に退避し再入可能。
   - `WHO`/`WHAT`/`WHERE` や `ME`/`YOU` 宛ての発話を `ANYONE-HERE?()` で見つけた相手へ自動転送 (`WINNER = WHO`)。
   - `IT` / `THEM` / `HER` / `HIM` を直前の参照対象へ解決（性別不一致なら `"This ... is a man/woman."` と弾く）。
   - **ディスパッチ順**: `NOT-HERE-OBJECT-F` → `WINNER(M-WINNER)` → `HERE(M-BEG)` → `PREACTIONS` → `LOC(PRSI)(M-CONT)` → `LOC(PRSO)(M-CONT)` → `PRSI(ACTION)` → `PRSO(ACTION)` → `ACTIONS(V-*)` → `LOC(WINNER)(M-END)`。
3. **`CLOCKER` と負数遅延 (`clocker.zil:40, 75`, `clocker.py:76, 119`)**:
   - `C-TABLE` は末尾から前方 (`C-INTS -= C-INTLEN`) に向かって割り込みを積みます。
   - 現在の `CLOCK-HAND` より後ろのスロットに `QUEUE` された場合、`TICK = -(TICK + 3)` として負数エンコードし、同ターン中の二重発火・即時発火を防ぎます（*Planetfall*・*Trinity* と同系）。
   - 全スロット走査後、`MINUTES` → `HOURS` → `DAY-TABLE` を 1 分進めます。

### 3.2 固有サブシステム ①: 冒頭電子申請書 (`forms.py` / `formdefs.py`)

起動時の `DO-FORM?` で `QUICKLY` / `Q` を入力しない限り、`GET-FORM()` → `FILL-FORM(LICENSE-FORM, ...)` が起動します。`LICENSE-FORM` は **14 項目**（`LAST-NAME`, `FIRST-NAME`, `MIDDLE-INITIAL`, `YOUR-SEX`, `STREET-NUMBER`, `STREET-NAME`, `CITY-NAME`, `STATE-NAME`, `ZIP-CODE`, `PHONE-NUMBER`, `EMPLOYER-NAME`, `LEAST-FAVORITE-COLOR`, `FRIEND`, `LAST-FRIEND`）で構成され、入力内容そのものがゲーム内の会話文・手紙・オタクのセリフ・タクシー配車（`CABNAME` と `LAST-NAME` の照合）に反映されます。また入力エラー回数 `FERROR-COUNT` がそのままゲーム開始時の **初期血圧上昇 (`UPDATE-BP(FERROR-COUNT)`)** に直結します。

### 3.3 固有サブシステム ②: 血圧 (`BP`)・空腹 (`HUNGER`)・オタク (`I-NERD`)

1. **血圧 (`UPDATE-BP`, `verbs.zil:388`, `clocker.zil:126`)**:
   - `BP` は `(SYSTOLIC * SYSTOLIC_SHIFT) | DIASTOLIC` の 1 ワードにパックされており、初期値は **120/80** です。
   - 拡張期血圧は常に `DIASTOLIC = 80 + (SYSTOLIC - 120) // 2` で算出されます。
   - **加速度的上昇**: `FACTOR > 0` かつ直前の変化 `LAST-BP-CHANGE > 0` の場合、**`FACTOR = FACTOR + LAST-BP-CHANGE`** と累積加算されるため、不条理なイベントを立て続けに踏むと血圧が急騰します。
   - **破裂死 vs 気絶**: **`SYSTOLIC > 230` かつ `DIASTOLIC > 130`** で脳血管破裂により即死 (`JIGS-UP()`)。逆に **`SYSTOLIC <= 96`** まで下がると居眠りして目を覚まし、120/80 にリセットされます。
   - **`I-BLOOD-PRESSURE`**: 毎ターン `BP-DELAY` を減算し、0 になると 120 に近づく方向へ `±2` ずつ自然回復します。
2. **空腹 (`I-HUNGER`, `misc.zil:692`)**:
   - 毎ターン `HUNGER` が +1 され、40 刻みで空腹メッセージが表示されます。銀行で現金を引き出すと空腹が一気に `180` へジャンプする演出があり、食堂 (`DINER`) で食事をとると `HUNGER = 0`・`DEQUEUE(I-HUNGER)`・**+1 点** となります。
3. **オタク (`I-NERD`, `people.zil:1202`)**:
   - `NO-NERD` フラグのない部屋にいるとき、毎ターン `PROB 94`（実際はコード上 `not (94 < ZRANDOM(100))` すなわち **6% の確率**）で出現し、申請書で入力したあなたの氏名・現住所・旧住所 (`5 Hippo Vista, Rhinoceros, New Jersey`) を読み上げながら、`NERD-OBJECTS` テーブルからランダムなガラクタ（`universal accessory`、`digital tooth meter` 等）を売りつけようとします。

### 3.4 固有サブシステム ③: 対数迷路 (`MAZE-ROOM`) と Persecution Complex (`maze.py`)

ザラガサの秘密施設へ続く `MAZE-ROOM` は、**`SAVE`/`RESTORE` による総当たりを構造的に無効化** した Infocom 屈指の知能迷路です。

- **部屋番号の動的生成 (`MAZE-ROOM-F`, `maze.zil:28`)**: 入室 (`M-ENTERING`) ごとに `ZRANDOM` を用いて `CURRENT-MAZE-ROOM` を増加させつつ、直前値との差の 1 の位 `(CURRENT - LAST) % 10` が `0〜5` のいずれかになるよう計算します。
- **脱出判定 (`CHECK-MAZE`, `maze.zil:96` & `MAZE-EXIT`, `maze.zil:73`)**:
  - プレイヤーは「現在の部屋の番号 − 直前の部屋の番号」の **下 1 桁** を計算し、次の対応表に従って移動しなければなりません。
    - `0` → `EAST` / `1` → `SOUTH` / `2` → `UP` / `3` → `NORTH` / `4` → `DOWN` / `5` → `WEST`
  - **1 歩でも間違えると `MAZE-LOSING? = True`** が記録され、規定歩数 `MAZE-STEPS = 6` 歩を歩き終えた時点で正解なら `INNER-ROOM`（+2 点で `IN-COMPLEX` へ進行）に到達し、1 度でも誤っていれば `IN-CLEARING` へ戻されます。
  - `SAVE` を打つと第 42 条ケンブリッジ協定の警告メッセージが表示されます。

### 3.5 固有サブシステム ④: Boysenberry & DVH2 メインフレーム破壊 (`computer.py`)

秘密基地 (`IN-COMPLEX`) にあるモジュラープラグ (`MPLUG`) を Boysenberry の `JACK` に差し込むと `RUN-TELE-COMM()` が起動し、全画面 1 キー操作の疑似ターミナル環境に入ります。

- **ログイン (`DO-LOGIN`, `computer.zil:714`)**: ID **`RANDOM-Q-HACKER`**、パスワード **`RAINBOW-TURTLE`**（8 回ミスでセキュリティガス室送り `SECURITY-COMES()` → `JIGS-UP()`）。
- **DVH2 CHA/OS での攻防 (`COMPUTER-LOOP`, `SETUP-NEXT-TARGET`, `CHECK-WINNING?`)**:
  - ターミナル上ではオタク (`USER RQH`) が `HAK.EXE` を使い、あなたの人生を狂わせた諸悪の根源ファイル群（`FIDUC.HAK` 銀行、`MENU.HAK` 食堂、`AIRPLANE.HAK` 航空会社、`POST.HAK` 郵便、`ZBUG.HAK` ザラガサ、`TRAVEL.HAK` 旅行代理店）を順番にハッキングしています。
  - 一方でディレクトリには **`DVH2.HAK`**（「友好的なコンピュータに向けてはならない、二度と動かなくなる」と警告された自己破壊ファイル）が存在します。
  - まず `RUN` コマンドで `PLANE.EXE` を実行して脱出用 DC-3 機を召喚 (`PLANE-SUMMONED? = True`) します。
  - 各ターゲットが切り替わってから **`COMMANDS-SINCE-START < 4` の間に**、そのターゲットファイルを `DVH2.HAK` で上書き（`COPY` または `RENAME`）すると **`CHECK-WINNING?` → `WILL-WIN? = True`** が成立し、5 コマンド目にオタク自身が `DVH2.HAK` を実行してメインフレームを自爆させます（`COMPUTER-WIN` → `I-COMPUTER-DIES`, `COMPUTER-DEAD? = True`, **+1 点**）。
  - 逆にターゲットを単に `DELETE` したり、`COMMANDS-SINCE-START == 5` までに存在しない/別ファイルにしてしまうと、即座に `DIE-ON-NEXT-COMMAND` が立ちフロンガスで処刑されます。

---

## 4. クリアを阻む因果的ターニングポイントと登場人物視点の考察

### 4.1 因果依存グラフ (`GO` → `END-MAIL` 勝利)

```mermaid
flowchart TD
    START["自宅 (FROOM / BROOM)<br/>パスポート・手紙・コンピュータ・ADVENTURE入手<br/>郵便受けから LEAFLET 入手"] --> TOWN["街の探索 & 4か所の誤配郵便回収<br/>銀行 (WFORM+BEEZER) で現金入手<br/>書店で ADVENTURE → RECIPE 交換<br/>旅行代理店で手紙 → TICKET 入手<br/>Mousyに LEAFLET → MOUSYMAIL等回収 (ENVELOPE)"]
    TOWN --> CAB["タクシーで空港へ ($17.50以上支払い)"]
    CAB --> AIR["空港 (AIRPORT)<br/>Air Zalagasa で ZTICKET 交換<br/>柱の配線ショートで Muzak 停止<br/>ダクト経由で管制塔 → 42便呼び戻し"]
    AIR --> JET["XXJet 機内 (xxjet.py)<br/>機体トラブル発生 (CRASH-COMING?)<br/>客室乗務員に STINGLAI 要求 → パラシュート入手・脱出"]
    JET --> ZAL["ザラガサ (zalagasa.py)<br/>鍋の中で RECIPE 実行 → 部族が熱狂し RANDOM-CARTRIDGE 入手<br/>ODD-GATE (3ハンドル) → CARD-ROOM で KEY 入手"]
    ZAL --> MAZE["対数迷路 (MAZE-ROOM)<br/>6歩すべて (現在-前回)%10 で移動 → INNER-ROOM"]
    MAZE --> COMP["秘密基地 (IN-COMPLEX)<br/>MPLUG で DVH2 ログイン<br/>PLANE.EXE 実行 & ターゲットに DVH2.HAK 上書き<br/>I-COMPUTER-DIES (+1)"]
    COMP --> END["DC-3 帰還 (I-PLANE-ARRIVES, +2)<br/>自宅 (FROOM) で END-MAIL を読む (+1, 21/21点)"]
```

### 4.2 不可逆ポイント・即死トラップ一覧

| 場面 | 条件・原因 | 結果 | 回避策 |
|---|---|---|---|
| **血圧急騰** | `SYSTOLIC > 230` かつ `DIASTOLIC > 130` (`UPDATE-BP`) | 脳血管破裂で即死 (`JIGS-UP`) | 無駄なミスや聞き返し連続を避け、`WAIT` 等で自然回復させる |
| **老婦人の銃撃** | `TROPHY-ROOM` で `MATRON` に気づかれる (`I-ROBBERS`) | 象撃ち銃で即死 (`JIGS-UP`) | 路地 (`IN-ALLEY`) から裏のベランダ (`IN-PORCH`) へ回り、ラジオに夢中な隙に回収 |
| **パラシュート破損・未装着** | 機上で `CHUTE` の紐を切る / `CHUTE` なしで飛び降りる (`CHUTE-F`) | 墜落死 (`JIGS-UP`) | 墜落危機後に `ask attendant for stinglai` で正規取得・装着して飛び降りる |
| **ODD-GATE 閉じ込め** | `CARD-ROOM` 内側から `ODD-GATE` を閉める (`ODD-GATE-F`) | 脱出不能になり退屈死 (`JIGS-UP`) | 内側からドアを閉めない |
| **DVH2 ハッキング失敗** | ログイン 8 回失敗 / ターゲット削除 / 時間切れ (`SECURITY-COMES`) | フロンガスとミニオタク軍団に殺される (`JIGS-UP`) | `RANDOM-Q-HACKER` / `RAINBOW-TURTLE` で入り、`PLANE.EXE` 実行後に現ターゲットへ `DVH2.HAK` を上書き |
| **メインフレーム未破壊で飛行機召喚** | `COMPUTER-DEAD?` が偽のまま `LANDING-STRIP` で帰還便に乗る (`I-PLANE-ARRIVES`) | 航法装置が乗っ取られジャングルへ墜落死 (`JIGS-UP`) | 必ず DVH2 を自爆させてから脱出する |
| **飛行機未召喚で滑走路へ** | `PLANE-SUMMONED?` が偽のまま `LANDING-STRIP` に滞在 (`LANDING-STRIP-F`) | 7 ターン後に絶望死 (`JIGS-UP`) | `IN-COMPLEX` でのハッキング中に必ず `RUN PLANE.EXE` を済ませる |

### 4.3 登場人物視点（ダイエジェティック視点）での分類

1. **物理的・工学的必然**: スピーカーの赤・黒配線を切って接触させれば館内放送がショートする（空港）、電動ノコギリを動かすには自転車発電機を漕ぐ必要があるが同時にドアは切れないので他者（`SPY`）の協力を要する（地下牢）、パラシュートの紐を切れば墜落死する（飛行機）。
2. **物語的・社会風刺的必然**: 銀行のチェックはマイナス 75 ドル、郵便は旧住所や近所のラマの餌桶・インコの止まり木の下に誤配され、航空会社は乗り遅れる直行便を親切顔で発券し、部族は日食予測より「レシピ集カートリッジ」に熱狂する。これらはダグラス・アダムズ的な「日常の官僚主義とテクノロジーの悪意ある噛み合わなさ」を体現しています。
3. **構造的・システム的不条理**: パーサーの聞き返しに答え損ねると `UPDATE-BP(2)` で文字通りプレイヤーの血圧が上がり、さらに `LAST-BP-CHANGE` による加速度的ペナルティで脳卒中に至る仕組みは、「UI のストレス」と「主人公の生理的限界」を同一変数 `BP` に直結させたメタ構造です。

---

## 5. 初見の知的理想行動 vs 必須行動のギャップ ＆ 人間ドラマの再構成

### 5.1 初見の知的理想行動 vs クリア必須行動のギャップ表

| フェーズ | 初見の知的・理想的な行動 | コード上で要求される必須行動 | ギャップの本質 |
|---|---|---|---|
| **冒頭申請書** | 正確かつ丁寧に全 14 項目を入力する | 何を入力しても嫌味や誤認識で血圧が上がり、後のイベントで皮肉に使われる | 入力の正確さではなく「官僚機構の不条理」を体験させる導入装置 |
| **銀行と郵便** | 銀行で普通に預金を下ろし、届いた給料小切手を換金する | 出金フォーム＋カード提示で少額を引き出し、4 か所の誤配郵便から `ENVELOPE` 等を回収する | 給料小切手 (`BOSS-CHECK`) はどの家でも破損済みで換金不能という罠 |
| **空港と飛行機** | 発券カウンターで事情を説明し、次の便へ振り替えてもらう | わざと間に合わない Air Zalagasa 42 便へ交換し、Muzak をショートさせて管制塔へ侵入・呼び戻す | 正規の手続きが一切機能しないため、物理的破壊と不正侵入が正解になる |
| **ザラガサ部族** | 知識を活かして「日食予測 (`ECLIPSE`)」カートリッジで部族を驚かせる | `ECLIPSE` は「昨日見た」「我々は Z-BUG 会員だ」と一蹴され、書店で交換した `RECIPE` が正解 | 古典的 SF/冒険小説（マーク・トウェイン『アーサー王宮廷のヤンキー』等）のお約束の意図的パロディ |
| **対数迷路** | `SAVE` と `RESTORE` を繰り返して迷路をマッピングする | `ZRANDOM` により毎回番号が再生成されるため、`(現在 - 前回) % 10` の法則を見抜いて 6 歩連続正解する | 従来のアドベンチャー攻略法（マッピング＋セーブ）を逆手に取った純粋な数値法則パズル |

### 5.2 作品内の因果と人間ドラマの再構成

- **過去軸（開始前の出来事）**: あなたは新居に引っ越したばかりで住所変更届を提出したにもかかわらず、銀行・郵便局・カード会社・航空会社・レストラン・宅配業者のシステムがことごとく狂っている。その黒幕は、あなたの個人情報を完全に把握し、Boysenberry 社製の周辺機器を売り歩きながら裏で世界中の主要インフラをハッキングしていた「オタク (`NERD` / `USER RQH`)」でした。
- **現在軸（本編と結末 `END-MAIL-F` の皮肉）**: あなたは文字通り血圧を上げながら、無能な窓口係、聴覚の遠い老婦人、パラノイアの住民とスパイ、ザラガサの部族、そしてオタクの秘密基地を突破し、ついにオタク自身の悪意あるハッキングツールを逆用して DVH2 メインフレームを自爆させます。帰国後、自宅の玄関で読める銀行頭取（Joel X. Slartibartfast）からの謝罪とパリ行きファーストクラス招待状 (`END-MAIL`) によって 21/21 点の完全勝利となりますが、**「その感謝状すら、依然としてあなたの旧住所宛てに送られて転送されてきたものだった」** というオチで幕を閉じます。システムは直っても、官僚主義そのものは永遠に治らないという完璧な円環構造です。

---

## 6. 数値・検証まとめ

- `tools/analyze_game.py out/bureaucracy` の出力（モジュール 27、ルーチン 1,230、部屋 50、オブジェクト 205、構文 642、動詞 209、割り込み `QUEUE` 34、グローバル変数・定数 373）と本文の全数値が一致しています。
- 満点 `MAX-GAME-SCORE = 21` 点は、`UPDATE-SCORE` 呼び出し全箇所（うちパラシュート装着の `xxjet.py:3576` と `xxjet.py:3779` は排他的）の合計 **21 点** と完全に一致しています。
