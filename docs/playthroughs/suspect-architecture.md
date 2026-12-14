# SUSPECT (Python 版) の内部構造・推理エンジン・人間ドラマ解析

ZilPy が Infocom のリアルタイム推理アドベンチャー *Suspect* (1984) の ZIL ソース (`suspect/`) から生成した Python 版 (`out/suspect/`) を、`GameArchitecture.md` の 5 ステージ（静的棚卸し → パーサー内部解析 → 世界反映・時間・NPC 自律エンジン → 因果的ターニングポイントと登場人物視点 → 初見の知的理想行動 vs 必須行動のギャップと人間ドラマ）に沿って解説します。

- **ネタバレ注意:** 真犯人・共犯関係・全 12 点の立証条件・不可逆ソフトロック・全結末分岐まで記載しています。
- **解析手順の再現性:** 本ドキュメントは `GameArchitecture.md`（および `infocomGame.md`）に基づき、`tools/analyze_game.py` と生成コードの直接読解によって作成しています。
- **元の ZIL の位置:** `parser.zil:139` のように記載します。生成コードの `# zil:` 注記および `out/suspect/zilmap.json` と対応しています。

---

## 1. 全体像（Stage 1: 静的構成要素の棚卸し）

### 1.1 規模

`tools/analyze_game.py out/suspect` による全数一覧は次のとおりです。

| 項目 | 数 | 備考 |
|---|---|---|
| モジュール (ZIL ファイル) | 12 | `suspect`〜`events` |
| ルーチン | 592 | 内訳は下表 |
| 部屋 | 57 | 屋外 12 / 舞踏室 9 / 廊下・玄関 19 / 屋内諸室 16 / 仮想 (`POLICE-LAB`) 1 |
| オブジェクト (部屋以外) | 198 | 人物・証拠品・家具・ドア・グローバルプロキシ |
| 構文 (`SYNTAX`) | 263 | 動詞の語 117 個 |
| 割り込みの `QUEUE` 呼び出し | 51 | 割り込みルーチン (`I-*` / `G-*`) 32 個 |
| グローバル変数・定数 | 345 | `ZilGlobal.py` |
| 点数 (`VALUE` / `TVALUE`) | 0 (0 個) | 点数制ではなく **`SCORE`=時 (21〜9) / `MOVES`=分 (0〜59) と立証カウンタ `DETECTIVE-SEEN` (目標 `DETECTIVE-CONVINCED = 12`)** |

ルーチン 592 個の役割別内訳（`tools/analyze_game.py` 自動分類）:

| 役割 | 数 | 代表例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 146 | `V-ARREST`、`V-ACCUSE`、`V-ANALYZE`、`V-WAIT-FOR`、`V-CONTINUE` |
| そのほか | 130 | `ARREST`、`CASE-OVER`、`DETECTIVE-FINDS-BODY?`、`CHECK-GLASS` |
| オブジェクトのアクション | 124 | `DETECTIVE-F`、`MICHAEL-F`、`ALICIA-F`、`GLASS-F`、`CROWBAR-F` |
| そのほか (動詞の補助) | 58 | `V-WAIT`、`META-LOC`、`DONT-TAKE-EVIDENCE`、`LAB-RESULTS-TO-PLAYER` |
| そのほか (パーサー) | 41 | `PARSER`、`SYNTAX-CHECK`、`SNARFEM`、`GET-OBJECT`、`GLOBAL-CHECK` |
| 割り込み (`I-*` 等) | 32 | `I-SPILL`、`I-ALICIA-SNEAKS`、`I-BURNED`、`I-START-ARREST`、`I-FLEE` |
| 事前アクション (`PRE-*`) | 29 | `PRE-ARREST`、`PRE-ACCUSE`、`PRE-EXAMINE`、`PRE-PHONE` |
| 部屋のアクション | 10 | `HALLWAY-12-F`、`OFFICE-F`、`GARDEN-F`、`BARN-F`、`BALLROOM-8-F` |
| そのほか (メインループ) | 9 | `GO`、`MAIN-LOOP`、`PERFORM`、`QCONTEXT-CHECK` |
| そのほか (マクロ) | 8 | `macros.py` 内補助 |
| そのほか (時計) | 3 | `QUEUE`、`INT`、`CLOCKER` |
| マクロから作った関数 | 2 | `macros.py` |

### 1.2 モジュールと読み込みの順 (`out/suspect/suspect.py`)

| # | モジュール (元の ZIL) | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---|---|---|---|---|---|
| 1 | `suspect.py` (`suspect.zil`) | 82 | 1 | 0 | 0 | 0 | 入口。`DIRECTIONS` 12 方向・`PROPDEF` (`SIZE=5`, `CAPACITY=0`)・読み込み順 |
| 2 | `macros.py` (`macros.zil`) | 283 | 10 | 0 | 0 | 0 | マクロ定義 (`C-ENABLED` 等) |
| 3 | `syntax.py` (`syntax.zil`) | 1,142 | 0 | 0 | 0 | 263 | 語彙 (`BUZZ`, `SYNONYM`) と構文 263 個 |
| 4 | `parser.py` (`parser.zil`) | 1,688 | 41 | 0 | 0 | 0 | パーサー。`ABBREV?`・`NUMBER?` (時刻＋電話番号)・`GENERIC` 解決 |
| 5 | `clock.py` (`clock.zil`) | 92 | 3 | 0 | 0 | 0 | 時計 (`C-TABLELEN=300`, `C-INTLEN=6`) と割り込みディスパッチ |
| 6 | `main.py` (`main.zil`) | 414 | 10 | 0 | 0 | 0 | `GO`、`MAIN-LOOP`、`QCONTEXT-CHECK`、`PERFORM` |
| 7 | `goal.py` (`goal.zil`) | 950 | 24 | 0 | 0 | 0 | 自律 NPC・プレイヤー追尾統合エンジン（5 路線・9 視界コリドー） |
| 8 | `verbs.py` (`verbs.zil`) | 3,508 | 233 | 0 | 0 | 0 | 動詞の標準動作 (`V-WAIT`・`V-FOLLOW`・`V-ANALYZE`・`V-FINGERPRINT` 等) |
| 9 | `places.py` (`places.zil`) | 3,228 | 79 | 56 | 82 | 0 | Ashcroft 邸 56 室と家具・書類・ドア・トラップ (`HALLWAY-12-F`, `BARN-F`) |
| 10 | `people.py` (`people.zil`) | 4,834 | 135 | 1 | 74 | 0 | 全登場人物・`CORPSE`・`DETECTIVE-F`・`DUFFY`・`POLICE-LAB` |
| 11 | `things.py` (`things.zil`) | 1,076 | 37 | 0 | 42 | 0 | `GLASS`・`WEATHER-F` (雨タイムライン)・`CARD`・`COSTUME-SHOP` (`JACK`) |
| 12 | `events.py` (`events.zil`) | 405 | 19 | 0 | 0 | 0 | `INTRO`、`QUEUE-MAIN-EVENTS`、`ARREST`、`CASE-OVER`、`FINISH` |

*DEADLINE* (1982) や *The Witness* (1983) の系譜に連なる第 3 作でありながら、本作最大の構造的特徴は **「プレイヤー自身が第一容疑者として逮捕される脅威（`I-START-ARREST`）」** と **「12 個の証拠フラグすべてが必須となる厳格な立証システム（`DETECTIVE-SEEN == 12`）」** にあります。

---

## 2. パーサー内部構造の精密解析（Stage 2: `parser.py`）

### 2.1 バッファとテーブルのメモリ配置

- **入力バッファ**: `P-INBUF` (`ITABLE('BYTE', 100)`)。`V-YN` 用に `Y-INBUF` / `Y-LEXV` も別途存在。
- **字句テーブル**: `P-LEXV` (`ITABLE('BYTE', 120)`)。`P-LEXWORDS = 1`（語数バイトオフセット）、`P-LEXSTART = 1`（先頭語ワードオフセット）、`P-LEXELEN = 2`（1 エントリ 2 ワード = 4 バイト = `P-WORDLEN`）。区切り文字は `SIBREAKS = '.,"!?'`。
- **辞書エントリ構造 (`WT?`, `parser.zil:321`)**: `P-PSOFF = 4`（品詞ビットマスク）、`P-P1OFF = 5`（第 1 品詞値）、`P-P1BITS = 3`（2 ビットマスク）。Z-machine v3 標準の 6 文字辞書です。
- **文構造テーブル (`P-ITBL` / `P-OTBL`, `P-ITBLLEN = 9`)**: `P-VERB(0)`, `P-VERBN(1)`, `P-PREP1(2)`, `P-PREP1N(3)`, `P-PREP2(4)`, `P-PREP2N(5)`, `P-NC1(6)`, `P-NC1L(7)`, `P-NC2(8)`, `P-NC2L(9)` の 10 ワード構成。
- **目的語格納テーブル**: `P-PRSO`, `P-PRSI`, `P-BUTS`, `P-MERGE`, `P-OCLAUSE`（各 `ITABLE('NONE', 50)`、先頭 `P-MATCHLEN = 0` に一致数）。

### 2.2 `PARSER` (`parser.zil:139`) の処理パイプラインと推理・現代劇向け拡張

```mermaid
flowchart TD
    IN["入力ソース判定<br/>P-CONT あれば継続 / なければ READ(P-INBUF, P-LEXV)"] --> EMPTY{"P-LEN == 0 ?"}
    EMPTY -- "はい & プレイヤー追尾中<br/>(GOAL-S != 0)" --> CONT["PRSA = V?CONTINUE<br/>return 2 (Enterで追尾継続)"]
    EMPTY -- "はい & 非追尾" --> WHAT["What? (False)"]
    EMPTY -- "いいえ" --> QGUARD{"先頭語が why / how /<br/>when / did ?"}
    QGUARD -- "はい" --> MANUAL["マニュアル参照メッセージ<br/>(質問文を拒否)"]
    QGUARD -- "いいえ" --> SCAN["字句走査ループ<br/>ABBREV? 敬称ピリオド保護<br/>ACT?TELL/ASK の TO→quote<br/>NUMBER? (HH:MM & XXX-XXXX)"]
    SCAN --> ORPH["P-OFLAG なら ORPHAN-MERGE"]
    ORPH --> SYN["SYNTAX-CHECK (VERBS[255-VERB])<br/>GWIM / ORPHAN"]
    SYN --> SNARF["SNARF-OBJECTS → SNARFEM → GET-OBJECT<br/>2パス探索 (SLOCBITS=-1 → XBITS)<br/>GENERIC プロパティ解決 → GLOBAL-CHECK"]
    SNARF --> CHK["TAKE-CHECK / ITAKE-CHECK<br/>MANY-CHECK (SMANY)"]
```

1. **空行による自動追尾継続 (`parser.zil:177-184`)**:
   `P-LEN == 0`（空 Enter）の際、`GET(GET(GOAL-TABLES, PLAYER-C), GOAL-S)` が真（`follow <人>` で誰かを追尾中）であれば `PRSA = V?CONTINUE` として `2` を返します。これによりプレイヤーは毎ターン Enter を押すだけで目的地まで自動追尾できます。
2. **疑問詞ガード (`parser.zil:185-188`)**:
   先頭語が `why`, `how`, `when`, `did` の場合、即座に `"Sorry, but this program can't handle questions like that. Check your manual for more details."` を返して弾きます。
3. **敬称ピリオド保護 (`ABBREV?`, `parser.zil:314`)**:
   `mrs`, `mr`, `ms`, `sgt`, `col`, `sen` の直後の `.` (`period`) を文区切りとみなさず無視します（*DEADLINE* の 3 語から階級・役職を含む 6 語へ拡張）。
4. **`ACCUSE ... OF ...` の前置詞正規化 (`CLAUSE`, `parser.zil:365`)**:
   動詞が `ACT?ACCUSE` または `ACT?MAKE` のとき、名詞句内の `of` を `with` に書き換えることで `accuse michael of murder` を `ACCUSE PERSON WITH OBJECT` 構文に一致させます。
5. **時刻・電話番号パーサー (`NUMBER?`, `parser.zil:412`)**:
   コロン (`:`) を含む入力は時刻 (`TIM * 60 + SUM`、1〜7 時なら 12 を加算して 13〜19 時扱い) に変換し、ハイフン (`-`) を含む入力は局番 `P-EXCHANGE`＋番号 `P-NUMBER` として電話ダイヤル (`V-PHONE`) に渡します。
6. **`GENERIC` プロパティによる曖昧性解消 (`GET-OBJECT`, `parser.zil:1138`)**:
   複数候補 (`LEN > 1`) または 0 件時に `GETP(OBJ, 'GENERIC')`（例: `GENERIC-VERONICA-F`, `GENERIC-STUFF-F`）を呼び、同名の人物プロキシや衣装・死体などを動的に解決します。
7. **パーサー乗っ取りなし**:
   `out/suspect/*.py` 全体で `READ(` の直接呼び出しは `parser.py:254` と `verbs.py:262` (`YES?`) の 2 箇所のみで、通常パーサーを乗っ取る部屋はありません。

---

## 3. 世界反映・時間・自律 NPC エンジン（Stage 3: `main.py` / `clock.py` / `goal.py`）

### 3.1 `MAIN-LOOP`・`PERFORM`・`CLOCKER` の流れ

1. **`GO` (`main.zil:24`)**:
   `SCORE = 21`（午後 9 時）、`MOVES = 0`（0 分）、`PRESENT-TIME = 540`、開始部屋 `HERE = BALLROOM-9`（バー付近）を設定し、`QUEUE-MAIN-EVENTS()` と `START-MOVEMENT()` を起動します。
2. **`MAIN-LOOP` (`main.zil:42`)**:
   - `QCONTEXT` の部屋離脱チェック後、`PARSER()` を実行。
   - **複数目的語 1 ループ統合**: `ARREST` / `COMPARE` / `EXAMINE` で `NUM > 1` かつ `PTBL` が真の場合、`PERFORM(PRSA, OBJECT-PAIR)` を 1 回だけ呼びます（`arrest michael and alicia` の 2 人同時逮捕・`match hair and alicia's hair` 等の比較を実現）。
   - 各オブジェクト実行前に `QCONTEXT-CHECK` を呼び、`HELP`, `WHAT`, `TELL-ME`, `SHOW`, `GIVE` 等で部屋に人物が 1 人だけ（または `QCONTEXT` 継続中）なら `WINNER` を自動切替します。
   - **時計をスキップするメタ動詞 (`main.zil:156-163`)**:
     `$NEXT`, `$WHERE`, `$DEBUG`, `$TANDY`, `$GOAL`, `$TABLE`, `$FOLLOW`, `$SCORE`, `$HANDLE` はループ先頭へ戻り、`TELL`, `BRIEF`, `SUPER-BRIEF`, `VERBOSE`, `SAVE`, `RESTORE`, `RESTART`, `SPACE`, `UNSPACE`, `SCRIPT`, `UNSCRIPT`, `VERSION`, `SCORE`, `TIME`, `$VERIFY` は `CLOCKER()` をスキップします。
3. **`PERFORM` (`main.zil:225`)**:
   - `(PRSA, PRSO, PRSI)` を退避し、`IT` (`P-IT-OBJECT`) と `HIM-HER` (`P-HIM-HER`, 不在時は `CHARACTERIZE` でグローバル人物へ解決) を展開。
   - 7 段階ディスパッチ: `NOT-HERE-OBJECT-F` → `WINNER`'s `ACTION` → `LOC(WINNER)` の `M-BEG` → `PRE-*` → `PRSI`'s `ACTION` → `CONTFCN` → `PRSO`'s `ACTION` → `V-*`。終了後に部屋アクション `M-END`（`M-FATAL` でない場合）を実行します。
4. **`CLOCKER` (`clock.zil:39`)**:
   - `CLOCK-WAIT` が真ならフラグを倒してスキップ（`V-WAIT` / `V-WAIT-FOR` / `V-WAIT-UNTIL` の内部ループによる二重加算防止）。
   - `PRESENT-TIME += 1`、`MOVES += 1`（60 で `SCORE += 1`、24 で `0`）。
   - `C-TABLE`（`C-INTS`〜`C-TABLELEN=300`、1 スロット 6 バイト）を走査し、`C-TICK` をデクリメントして `<= 1` になった有効エントリを発火します。

### 3.2 自律 NPC 移動・視界・追尾エンジン (`goal.py`)

`goal.py` は Ashcroft 邸と敷地を **5 本の路線** と **乗換表 (`TRANSFER-TABLE`)** で表現し、`START-MOVEMENT()` (`goal.zil:516`) により毎ターン `I-FOLLOW (-1)` と `I-ATTENTION (-1)` を駆動します。

| 路線定数 | 種別 | 接続区間 |
|---|---|---|
| `HALL-LINE` | 線形 | `HALLWAY-1`〜`HALLWAY-15` 〜 `DINING-ROOM` 〜 `KITCHEN` 〜 `BACK-ENTRY` |
| `BALLROOM-LINE` | 環状 (24) | `BALLROOM-2` → `3` → `6` → `9` → `8` → `7` → `4` → `5` → `2` |
| `EAST-HALL-LINE` | 線形 | `HALLWAY-16` 〜 `HALLWAY-17` 〜 `HALLWAY-19` |
| `GARAGE-LINE` | 線形 | `HALLWAY-6` 〜 `HALLWAY-7` 〜 `WALKWAY` 〜 `GARAGE` |
| `OUTSIDE-LINE` | 環状 (24) | `GARDEN` 〜 `NORTH-OF-HOUSE` 〜 `WEST-OF-GARAGE` 〜 `WEST-OF-HOUSE` 〜 `CIRCLE` 〜 `OUTSIDE` 〜 `PATIO` 〜 `BACK-PORCH` 〜 `GARDEN` |

- **視界コリドー (`COR-1`〜`COR-256`)**: 9 本の直線視界テーブル（`COR-256` は `BALLROOM-6` ↔ `PATIO` のガラス越し視界を含む）により、隣接していない部屋からでも NPC の移動や行動（例: 暖炉や廊下での動き）を目撃できます。
- **プレイヤー追尾の統合**: `PLAYER` にも `GOAL-TABLES` 上の枠 (`PLAYER-C`) があり、`V-FOLLOW` が `ESTABLISH-GOAL(PLAYER, ...)` を呼ぶことで、NPC と同じ `FOLLOW-GOAL` アルゴリズムでプレイヤーを自動移動させます。

---

## 4. 因果的ターニングポイント・障壁解析と登場人物視点（Stage 4）

### 4.1 勝利条件 (`ARREST` & `CASE-OVER`, `events.zil:99, 307`)

プレイヤーが勝利エンディング（ピューリッツァー賞受賞・ベストセラー化）に到達するには、以下の **すべて** が必要です。

1. **`ARREST(MICHAEL, ALICIA)`**: 刑事 (`DETECTIVE`) に **`arrest michael and alicia`**（または `detective, arrest michael and alicia`）を命じること。単独逮捕（`michael` のみ、`alicia` のみ）や他人物との組み合わせ（`michael and col. marston` 等）は拒否されるか敗北になります。
2. **`FLEEING?` による逃亡中でないこと**: `FLEEING?` が真かつ 2 人が屋外にいてプレイヤーと別室だと、`Duffy` が見失って逮捕失敗になります。
3. **`DETECTIVE-SEEN == DETECTIVE-CONVINCED` (12 点満点)**: 12 個の証拠フラグすべてが立っていること。1 点でも欠けると陪審員を説得できず敗北（花博やソフト展示会の取材へ左遷）になります。

### 4.2 全 12 点の立証フラグ一覧 (`people.zil:3655-4138`)

| # | フラグ名 | 加点 | 立て方（コード上の条件） | 意味（事件のどの要素か） |
|---|---|---|---|---|
| 1 | `DETECTIVE-SEEN-CORPSE?` | +1 | 刑事が死体を発見（`DETECTIVE-FINDS-BODY?`）または死体を見せる | 殺人事件の発生 |
| 2 | `DETECTIVE-SEEN-ROPE?` | +1 | 刑事が事務所で投げ縄を見る（`DETECTIVE-SEES-ROPE?`）または見せる | 凶器（あなたの投げ縄） |
| 3 | `DETECTIVE-SEEN-CARD?` | +1 | 事務所のくずかご (`WASTE-BASKET`) の `CARD` を刑事に見せる | Cochrane へのミスリード／事務所の痕跡 |
| 4 | `DETECTIVE-SEEN-AGREEMENT?` | +1 | 机上の `SALE-FOLDER` / `SALE-AGREEMENT` を刑事に見せる | 農場売却計画（動機の発端） |
| 5 | `DETECTIVE-SEEN-COAT?` | (+2 の片方) | 東コート室 (`EAST-COAT-CLOSET`) の `ALICIA-COAT` を刑事に見せる | Alicia のコートがびしょ濡れである事実 |
| 6 | `DETECTIVE-TOLD-ABOUT-RAIN?` | (+2 の片方) | `SAW-RAIN-SLACK-OFF?` が真の状態で `tell detective about weather` | 9:10〜9:30 PM に雨が小降りだった事実（上記 5 と両方揃うと **+2**） |
| 7 | `DETECTIVE-SEEN-TRUST-DOCUMENTS?` | +1 | 車庫 BMW トランク内の `TRUST-FOLDER` / `TRUST-DOCUMENTS` を刑事に見せる | 信託資金の横領発覚（Marston と破り取られたページ） |
| 8 | `DETECTIVE-SEEN-LIST?` | +1 | Marston が暖炉に落とす `INVESTOR-LIST` を刑事に見せる | Michael と Marston が 50% ずつ共犯である決定打（動機） |
| 9 | `DETECTIVE-SEEN-HAIR?` | +1 | `FAIRY-MASK` 内の `HAIR`（`TOUCHBIT` なし・マスク内）を刑事に見せる／分析させる | 仮面の中にあった黒髪（Veronica は金髪） |
| 10 | `DETECTIVE-SEEN-GLASS?` | (+1) | `CHECK-GLASS()` を実行（`show glass to detective` または `detective, analyze/fingerprint glass`） | 割れたグラスの発見 |
| 11 | `GLASS-ANALYZED?` | (+1) | 同上（`CHECK-GLASS()` 内で初回自動セット） | グラスの中身が甘い酒（Singapore Sling）である分析 |
| 12 | `GLASS-ANALYZED-FOR-PRINTS?` | (+1) | `detective, fingerprint glass`（**重要: `GLASS` に `TOUCHBIT` が付いていないこと！**） | グラスの指紋が Veronica 本人のものではない証明（Alicia によるなりすまし） |

### 4.3 因果依存グラフと時間・不可逆トラップ

```mermaid
flowchart TD
    S["21:00 開始 (BALLROOM-9)"] --> RAIN["21:10〜21:29 窓/屋外で<br/>examine weather<br/>(SAW-RAIN-SLACK-OFF?)"]
    S --> SPILL["21:02 I-SPILL<br/>Veronica がグラスを落とし事務所へ"]
    SPILL --> ALICIA["21:04 I-ALICIA-SNEAKS<br/>Alicia が Veronica を殺害し入れ替わる"]
    SPILL --> BUTLER["Butler が GLASS を回収し<br/>Kitchen の TRASH-BASKET へ"]
    ALICIA --> MIKE_GAR["Michael が TRUST-FOLDER を<br/>BMW-TRUNK に隠す"]
    MIKE_GAR --> LIB["図書館で Michael が<br/>INVESTOR-LIST を Marston へ渡す"]
    LIB --> FIRE["Marston が BALLROOM-8 暖炉へ<br/>INVESTOR-LIST を投棄<br/>(2 ターンで灰になる!)"]
    RAIN --> COAT_LINK["Alicia の濡れたコート + 雨の証言 (+2)"]
    BUTLER --> FINGER["GLASS に触れず指紋鑑定 (+3)"]
    FIRE --> SAVE_LIST["2 ターン以内に暖炉から救出 (+1)"]
    MIKE_GAR --> CROW["GARAGE の CROWBAR で<br/>BMW-TRUNK をこじ開ける (+1)"]
    COAT_LINK & FINGER & SAVE_LIST & CROW --> CONV["DETECTIVE-SEEN == 12<br/>arrest michael and alicia → 勝利"]
```

#### 致命的な不可逆ソフトロック・敗北条件

| トラップ | 発生条件（コード根拠） | 結果 |
|---|---|---|
| **9:10〜9:29 PM の雨を見逃す** | `PRESENT-TIME` が `550`〜`569` の間に屋外へ出るか窓のある部屋で `examine weather` をせず `570` (`I-RAIN-POURS`) を迎える (`things.zil:216-253`) | `SAW-RAIN-SLACK-OFF?` が永久に立たず、最大 10/12 点止まりで有罪不可 |
| **割れたグラス (`GLASS`) に素手で触る** | `take glass` 等で `GLASS` に `TOUCHBIT` を付ける (`people.zil:4088`, `verbs.zil:605`) | 指紋が滲んで `GLASS-ANALYSIS-Q` になり、`DETECTIVE-SEEN` が +1 されず 11/12 点止まり |
| **ゴミ箱 (`TRASH-BASKET`) を台所から持ち去ったままにする** | `BUTLER` が `GLASS` を捨てに `KITCHEN` へ来たとき `TRASH-BASKET` がない (`people.zil:3310`) | ディスポーザーに捨てられ `REMOVE(GLASS)` → 永久消失 |
| **投資家リスト (`INVESTOR-LIST`) が燃え尽きる** | Marston が `BALLROOM-8` の暖炉に落とした後、`I-BURNED` が 2 回（2 ターン）発火する (`people.zil:2382`) | `POLICE-LAB` へ移動（焼失）し、動機証明が永久不可 |
| **妖精の仮面 (`FAIRY-MASK`) から黒髪 (`HAIR`) を抜き取る** | `take hair` すると `IN?(HAIR, FAIRY-MASK)` が偽になる (`people.zil:3809, 3967`) | 刑事が「証拠を弄った」と怒り、分析・受理を拒否 |
| **証拠不足 (5 点未満) のまま時間経過** | `DETECTIVE-FINDS-BODY?` 後の `I-START-ARREST` (10 分猶予) までに `DETECTIVE-SEEN > 4` にできない、または死体を運んでいる所を見られる (`people.zil:4373`) | **プレイヤー自身が殺人容疑で逮捕・有罪**（ゲームオーバー） |
| **犯人たちに証拠を突きつけすぎる** | Alicia に `ALICIABIT` 品を 3 回以上、または Michael に `MICHAELBIT` 品を 2 回以上見せる (`people.zil:1764`) | `I-FLEE` 発火 → 2 人が納屋 (`BARN`) へ逃走。暗闇で馬が暴れ Michael が踏み殺され (`BARN-F`)、20 ターン後に Alicia も逃亡 |

### 4.4 登場人物視点（ダイエジェティック視点）での分類

- **物理的・工学的必然**:
  - **濡れたコートと雨の時刻差**: 豪雨が小降りになった 9:10〜9:30 PM の後に到着したと主張する人物のコートがびしょ濡れなのは、実際には小降りになる前（9:10 PM 以前）に屋外にいた物理的証拠。
  - **グラスの指紋保全**: 糖分の多いシンガポール・スリングが付着したガラス片を素手で掴めば指紋が滲む（`TOUCHBIT`）のは法科学的に自然。
  - **納屋の馬の暴走**: 暗闇の納屋に慌てて飛び込めば、神経質で気性の荒い馬（Lurking Grue）が驚いて暴れる。
- **物語的・儀式的必然**:
  - **仮装パーティーの匿名性**: 仮面舞踏会だからこそ「背格好の似た愛人（Alicia）が Titania の衣装と仮面を奪って入れ替わる」トリックが成立する。
  - **12 点の完全立証**: 報道記者であるプレイヤーは「犯人を当てる」だけでなく、陪審員を納得させるだけの動機・機会・凶器・アリバイ崩しを検察側証人として揃える必要がある。
- **構造的・システム的不条理**:
  - **9:10〜9:29 PM の「雨を見る」必須窓**: 初見プレイヤーが屋内で会話を楽しみ、9:30 PM まで外や窓を一度も `examine weather` しなかった場合、ゲーム終盤まで一切の警告なしにクリア不能（10/12 点）が確定してしまう点は、典型的な「静かな時間窓ソフトロック」です。
  - **2 ターンの暖炉救出**: Marston が暖炉に紙を落とす瞬間を目撃していなければ、気づいた時には灰になっている厳しさ。

---

## 5. 初見の知的理想行動 vs クリア必須行動のギャップ ＆ 人間ドラマ（Stage 5）

### 5.1 初見の知的理想行動 vs 必須行動のギャップ

ゲームの冒頭（Turn 0〜1）でプレイヤーが知り得る事実は、**「ハロウィン当夜の 9:00 PM、旧友 Veronica Ashcroft の屋敷の仮装パーティーにカウボーイ姿で招かれている」「執事から預けた投げ縄（lariat）はもう身に着けていない」「Michael と Veronica が暖炉付近で話している」** だけです。この時点から知識ゼロの優秀なプレイヤーが取る「最も知的で合理的な行動」と、コードが要求する必須行動には以下のギャップが生じます。

| フェーズ | 初見情報からの最も知的・理想的な行動 | コード上でクリアに実際に要求される行動 | ギャップの本質 |
|---|---|---|---|
| **1. 9:02 PM のワインこぼし直後** | 「旧友 Veronica が酒をこぼして席を外した。様子を見に（あるいは会話しに）すぐ後を追おう」 | **後を追ってはいけない！** `HALLWAY-12` で執事（ゴリラ姿）と客に巻き込まれて 4 ターン足止めされ、`PLAYER-FOLLOWED-VERONICA?` フラグが立って容疑が深まる | **逆説的トラップ**: 親切心で追うほど「最後に彼女を生きて見た人物」に仕立て上げられる |
| **2. 9:10〜9:29 PM の天候確認** | 「屋内のパーティーや人間関係の観察に集中し、外の様子など気にしない」 | **必ず 9:10〜9:29 PM の間に屋外へ出るか窓越しに `examine weather` する** (`SAW-RAIN-SLACK-OFF?`) | **静かな時間窓ソフトロック**: 当夜の雨の変化を知らなければ Alicia の嘘を暴けないが、屋内にいる限り通知が一切出ない |
| **3. 割れたグラスの確保** | 「証拠品らしき割れたグラスを見つけたら、すぐ `take glass` で確保して保管しよう」 | **絶対に素手で触らない（`TOUCHBIT` 禁止）**。執事が運ぶ先の台所の `TRASH-BASKET` ごと運ぶか、現場に刑事を呼んで `fingerprint glass` させる | **法科学的リアリズムとパーサーの罠**: `take` の習慣がそのまま証拠汚染（指紋滲み）に直結する |
| **4. 容疑者への尋問** | 「怪しい証拠（横領書類やリストやヘアピン）を見つけたら、Michael や Alicia に直接突きつけて反応を見よう」 | **絶対に 2 回（Alicia は 3 回）以上証拠を見せてはいけない** (`I-FLEE` 発火で納屋へ逃走し Michael 死亡＝完全解決不能) | **心理戦の罠**: 真犯人を追い詰めると自白ではなく「パニック逃走→事故死」という最悪の結末を招く |

### 5.2 作品内で行われていた行為と人間ドラマの再構成

#### 過去軸（ゲーム開始 9:00 PM 前に仕組まれていた陰謀）
1. **横領の発覚と農場の売却計画**:
   夫 **Michael Wellman** と **Colonel Robert Marston** は、Ashcroft 家の家族信託（Ashcroft Family Trust）から資金を抜き取り、2 人が 50% ずつ出資するダミー会社（Southeast Planning Corporation）へ流用していました。妻 **Veronica** が農場を売却して田舎へ移る計画（`SALE-AGREEMENT`）を立て、信託を調査させたことで、Marston だけでなく夫 Michael も同罪の共犯であることが発覚寸前となります。
2. **殺害と「なりすましアリバイ」計画**:
   離婚すれば Ashcroft 家の財産を失う Michael は、愛人 **Alicia Barron** と共謀し、仮装パーティーを利用した完全犯罪を計画しました。
   - あなたのカウボーイ衣装の**投げ縄（`ROPE`）**と**銃弾（`BULLET`）**を事前に拝借し、凶器と偽装工作に流用。
   - Alicia は豪雨の中を早め（9:10 PM 前）に到着し、裏の納屋付近に車を隠して屋敷の事務所へ潜入。Veronica と同じ「妖精の女王 Titania」の衣装を用意していました。

#### 現在軸（ゲーム進行中にリアルタイムで起きるドラマ）
1. **9:02 PM〜9:05 PM — 犯行と入れ替わり**:
   Veronica が酒をこぼして服を拭きに事務所へ戻った瞬間、待ち構えていた Alicia があなたの投げ縄で Veronica を絞殺し、死体を大きな机の裏へ隠して、自分が Titania の仮面を被って舞踏室へ戻ります。Michael はずっと舞踏室にいたため「完璧なアリバイ」が成立し、しかも Titania（中身は Alicia）が堂々とパーティーに居座ることで「Veronica はまだ生きていた」という時間軸の偽装まで完成します。
2. **「小さな後ろめたさ」の連鎖（ミスリード群像劇）**:
   - **Cochrane**: 農場売却に怒って脅迫めいた名刺 (`CARD`) を残していたため、第一のミスリード役になります。
   - **Marston**: 自分の横領がバレるのを恐れ、図書館で Michael から受け取った投資家リスト (`INVESTOR-LIST`) を舞踏室の暖炉で焼き捨てようとします。
   - **Michael**: 事務所にあった信託書類 (`TRUST-FOLDER`) を自分の BMW のトランクへ隠しますが、プレイヤーや警察が迫り、証拠を突きつけられると共犯関係が崩壊し、Alicia と共に暗闇の納屋へ逃げ込んで Veronica の愛馬（Lurking Grue）に踏み殺されるという皮肉な破滅を迎えます。

---

## 6. この解説の検証

- `tools/analyze_game.py out/suspect` による全数（モジュール 12・ルーチン 592・部屋 57・オブジェクト 198・構文 263・動詞 117・`QUEUE` 51・グローバル変数/定数 345）と完全に一致しています。
- `GO`, `MAIN-LOOP`, `PERFORM`, `CLOCKER`, `PARSER`, `goal.py`, `ARREST`, `CASE-OVER`, `DETECTIVE-F`, `CHECK-GLASS`, `I-BURNED`, `I-FLEE`, `BARN-F`, `HALLWAY-12-F`, `WEATHER-F` を生成コードから直接確認済みです。
