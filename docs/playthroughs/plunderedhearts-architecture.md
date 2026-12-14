# Plundered Hearts (Python 版) の内部構造と因果解析

ZilPy が *Plundered Hearts* の ZIL ソース (`plunderedhearts/`) から生成した Python 版 (`out/plunderedhearts/`) を、構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン・固有サブシステム・クリアを阻む因果的ターニングポイント・物語体験の観点から詳細に解説します。

- **ネタバレ注意:** 仕掛けの解き方、不可逆な詰み条件、全 4 種のエンディング分岐条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、プロジェクトルートの `GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）にまとめています。
- **元の ZIL の位置:** `parser.zil:138` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/plunderedhearts/zilmap.json` から対応を引けます。

---

## 1. 全体像 (Stage 1: 静的棚卸し)

### 1.1 規模

*Plundered Hearts* は Infocom 初の本格的なロマンス＋海賊冒険作品であり、Z-machine v3 (ZIP) でありながら 615 ルーチン・166 オブジェクト・408 構文という大規模な構成を持ちます。数値はすべて `tools/analyze_game.py` の機械的出力と一致します。

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 11 |
| ルーチン | 615 |
| 部屋 | 57 (`FRONTISPIECE` 1 + 船・海 20 + 島・屋敷・地下牢 36) |
| オブジェクト (部屋以外) | 166 |
| 構文 (`SYNTAX`) | 408 (動詞の語 144 個) |
| 割り込みの `QUEUE` 箇所 | 117 (`I-*` ルーチン 43 個) |
| グローバル変数・定数 | 342 (`state` 170、`const` 107、`scratch` 65) |
| 満点 | 25 点 (`VALUE` 0 / `TVALUE` 0、全点イベント加算) |

ルーチンを役割で分類すると次のとおりです（`tools/analyze_game.py` による自動分類）。

| 役割 | 数 | 例 |
|---|---|---|
| 動詞のアクション (`V-*`) | 168 | `V-WALK`、`V-SCORE`、`V-YES`、`V-WRING` |
| オブジェクトのアクション | 124 | `FUSE-F`、`CROC-F`、`GARTER-F`、`PISTOL-F`、`STONE-F` |
| そのほか | 83 | `GO`、`MAIN-LOOP-1`、`PERFORM`、`CLOCKER` |
| そのほか (パーサー) | 53 | `PARSER`、`SYNTAX-CHECK`、`GET-OBJECT`、`LIT?` |
| そのほか (動詞の補助) | 51 | `FINISH`、`JIGS-UP`、`H-JIGS-UP`、`GOTO` |
| そのほか (共通のオブジェクト) | 45 | `LADDER-F`、`WINDOW-F`、`CLIMBING`、`AFFIRMATIVE-ANSWER` |
| 割り込み (`I-*`) | 43 | `I-CRULLEY`、`I-SHIP-EXPLODES`、`I-LDANCE`、`I-LSED`、`I-ENDGAME` |
| 部屋のアクション | 37 | `CAPT-QUARTERS-F`、`LAFS-ROOM-F`、`GALLERY-F`、`CELL-4-F` |
| 事前アクション (`PRE-*`) | 10 | `PRE-TAKE`、`PRE-PUT`、`PRE-POUR`、`PRE-DOFF` |
| マクロから作った関数 | 1 | `PROB` |

### 1.2 モジュールと読み込みの順

メインの `plundered.py` (`plundered.zil`) が `from ... import *` 順で 11 モジュールを読み込み、プロパティ既定値 (`SIZE` 5、`CAPACITY` 5、`CONTENTS` 0) を定義したあと、`ZG._link()` で遅延定義を解決し `ZG.GO()` を呼び出します。

| # | モジュール (元の ZIL) | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な役割 |
|---|---|---|---|---|---|---|---|
| 1 | `plundered.py` (`plundered.zil`) | 58 | 0 | 0 | 0 | 0 | 入口、読み込み順、`PROPDEF` |
| 2 | `misc.py` (`misc.zil`) | 902 | 25 | 0 | 1 | 0 | `GO`、`MAIN-LOOP-1`、`PERFORM`、`CLOCKER`/`QUEUE`、`C-TABLE` 初期登録 |
| 3 | `parser.py` (`parser.zil`) | 2,122 | 53 | 0 | 0 | 0 | パーサー本体 (`PARSER`、`THIS-IS-IT`、`ITAKE-CHECK`、`LIT?` 等) |
| 4 | `syntax.py` (`syntax.zil`) | 1,773 | 0 | 0 | 0 | 408 | `DIRECTIONS`・`BUZZ`・`SYNONYM`・`SYNTAX` 408 個 |
| 5 | `verbs.py` (`verbs.zil`) | 3,890 | 230 | 0 | 0 | 0 | 標準動詞 (`V-*` / `PRE-*`)、`FINISH`、`JIGS-UP`、`H-JIGS-UP`、`V-SCORE` |
| 6 | `globals.py` (`globals.zil`) | 2,257 | 71 | 0 | 35 | 0 | 共通オブジェクト (`LADDER`, `WINDOW`, `PROTAGONIST` 等)、`I-END-PROLOGUE`、`CLIMBING` |
| 7 | `ship.py` (`ship.zil`) | 2,903 | 84 | 20 | 42 | 0 | 海賊船 *Lafond Deux* / *Helena Louise* / ラグーンと海流 (`I-CURRENT`, `I-LOOK-SEA`) |
| 8 | `hero.py` (`hero.zil`) | 703 | 10 | 0 | 2 | 0 | Captain Nicholas Jamison (The Falcon) と `RAPIER`、出会い・舞踏・逮捕・東屋イベント |
| 9 | `island.py` (`island.zil`) | 3,256 | 84 | 36 | 55 | 0 | St. Sinistra 島・Lafond 邸・秘密地下通路・地下牢 (`CROC`, `MANACLES`, `CELL-4`) |
| 10 | `clothes.py` (`clothes.zil`) | 927 | 19 | 0 | 17 | 0 | 衣装・変装 (`BOY-DRESS?`, `GOWN`)、医療品 (`SALTS`, `BOTTLE`/`LAUD`)、靴下留め (`GARTER`) |
| 11 | `extras.py` (`extras.zil`) | 1,934 | 39 | 0 | 15 | 0 | NPC 群 (`CRULLEY`, `BUTLER`, `LUCY`, `DAD`, `LAFOND`)、`I-LDANCE`/`I-LSED`/`I-ENDGAME`/`FINALE` |

---

## 2. パーサーの内部構造 (Stage 2: Parser Internals)

パーサー (`parser.py`, 53 ルーチン) は Z-machine v3 (ZIP) 準拠の 6 文字辞書・4 バイト語エントリ方式を採用しつつ、固有名詞略記 (`St.`) や人称代名詞 (`HIM`/`HER`/`IT`)、容器内液体 (`WINE`) の特例を組み込んでいます。

### 2.1 バッファとテーブルのメモリ配置

| テーブル / 定数 | サイズ・構造 | 役割 |
|---|---|---|
| `P-INBUF` / `RESERVE-INBUF` / `OOPS-INBUF` | 80 バイト (`P-INBUF-LENGTH = 80`) | `READ` が書き込む生入力バッファと予備/`OOPS` 用退避バッファ |
| `P-LEXV` / `AGAIN-LEXV` / `RESERVE-LEXV` | 79 語 (`ITABLE(79, ('LEXV',), 0, TBYTE(0), TBYTE(0))`) | 字句テーブル。`P-LEXWORDS = 1`、`P-LEXSTART = 1`、`P-LEXELEN = 2` (1 語 = 2 ワード = 4 バイト `P-WORDLEN = 4`) |
| `SIBREAKS` | `'.,"'` | 独立トークンとして切り出す区切り文字 |
| `P-ITBL` / `P-OTBL` | 10 スロット (`P-ITBLLEN = 9`) | 文構造スロット (`P-VERB=0`, `P-VERBN=1`, `P-PREP1=2`, `P-PREP1N=3`, `P-PREP2=4`, `P-NC1=6`, `P-NC1L=7`, `P-NC2=8`, `P-NC2L=9`) |
| `P-VTBL` / `P-OVTBL` | 4 バイト | 動詞語彙・文字長・開始オフセットの保持 |
| `P-PRSO` / `P-PRSI` / `P-MERGE` | 44 バイト (`P-MATCHLEN = 0`) | 解決済み直接/間接目的語リストおよび `GWIM`/`LIT?` 用マージ領域 |
| `P-BUTS` | 10 バイト | `BUT` / `EXCEPT` 除外対象リスト |
| `P-OCL1` / `P-OCL2` | 25 ワード | 名詞句コピー用領域 (`CLAUSE-COPY`) |

### 2.2 辞書エントリと品詞判定 (`WT?`)

Z-machine v3 辞書フォーマットに従い、各辞書語は以下のオフセットを持ちます (`parser.zil:88-95`)。

- `P-PSOFF = 4`: 品詞ビットマスクのバイト位置
- `P-P1OFF = 5`: 第 1 品詞の値スロット位置
- `P-P1BITS = 3`: 第 1 品詞判定マスク

`WT?(PTR, BIT, B1)` (`parser.zil:564`) は `BTST(GETB(PTR, P-PSOFF), BIT)` で品詞の有無を検査し、`B1 <= 4` なら `(GETB(PTR, P-PSOFF) & P-P1BITS) == B1` に応じて `P-P1OFF` または `P-P1OFF + 1` から値（動詞番号・方向・前置詞番号など）を読み出します。

### 2.3 `PARSER` の処理パイプラインと作品固有の拡張

```mermaid
flowchart TD
    A["入力ソース選択: RESERVE-PTR / P-CONT / READ(P-INBUF, P-LEXV)"] --> B{"OOPS / AGAIN(G)?"}
    B -- OOPS --> C["AGAIN-LEXV をインプレース修正し OOPS-INBUF へ追記"]
    B -- AGAIN --> D["P-OTBL を P-ITBL へ復元"]
    B -- 通常文 --> E["トークン走査 (parser.zil:138)"]
    E --> F{"St. 略記融合? (LW=='st' & WRD=='period')"}
    F -- Yes --> G["CHANGE-LEXV で St. Sinistra 等を単一語扱い"]
    E --> H["方向ショートカット / 動詞 / CLAUSE 切り出し / QUOTE-FLAG"]
    H --> I["P-OFLAG なら ORPHAN-MERGE"]
    I --> J["SYNTAX-CHECK (GWIM / ORPHAN)"]
    J --> K["SNARF-OBJECTS -> GET-OBJECT (2パス探索 + GLOBAL-CHECK)"]
    K --> L["MANY-CHECK (SMANY) -> TAKE-CHECK / ITAKE-CHECK"]
```

本作のパーサーには以下の顕著な固有挙動があります。

1. **`St.` ピリオド融合 (`parser.zil:419`)**: 通常 `.` (`SIBREAKS`) は文区切り (`period`) として扱われますが、直前語が `st` で現語が `period` の場合、`P-NCN` を戻して `CHANGE-LEXV` で直前語を維持し、`St. Sinistra` が文分割されないようにしています。
2. **3 種の代名詞記憶 (`THIS-IS-IT`、`parser.zil:60`)**: `OBJ` が `FEMALEBIT` を持てば `P-HER-OBJECT`（Lucy）、`ACTORBIT` を持てば `P-HIM-OBJECT`（Jamison, Lafond, Crulley 等）、それ以外は `P-IT-OBJECT` に記録します。
3. **`ITAKE-CHECK` の特例 (`parser.zil:1698`)**:
   - `WINE` が対象で `BLUE-GLASS` または `GREEN-GLASS` を所持している場合は `ITAKE` を要求せず `TAKEN = False` として通過させます。
   - `ON-LADDER` で `LADDER` を対象にする場合も同様に通します。
4. **`LIT?` (`parser.zil:1823`)**: `P-GWIMBIT = ONBIT` を一時設定し、`DO-SL` を再利用して `WINNER`・`PROTAGONIST`・`RM` 内の光源を探索します（本作は夜間でも月明かりや松明によりほとんどの部屋が `ONBIT` を持ちます）。

### 2.4 通常パーサーをバイパスする `READ()` 呼び出し

`Select-String` で `READ(` を検索すると、`parser.py:308` 以外に以下 4 箇所が検出されます。

| 箇所 | 元の ZIL | 用途 |
|---|---|---|
| `misc.py:324` | `misc.zil:213` (`GO`) | 冒頭プロローグ（偽プロンプト `>SHOOT THE PIRATE` 演出）後の `[Press RETURN or ENTER to begin.]` 待機 |
| `globals.py:496` | `globals.zil:526` (`I-END-PROLOGUE`) | *Lafond Deux* 甲板から *Helena Louise* 船室へ場面転換する際の `[Press RETURN or ENTER to continue.]` 待機 |
| `verbs.py:136` | `verbs.zil:99` (`YES?`) | `QUIT` / `RESTART` 確認の `YES`/`NO` 直接入力 |
| `verbs.py:164` | `verbs.zil:111` (`FINISH`) | ゲーム終了・死亡後の `RESTART` / `RESTORE` / `QUIT` 直接入力 |

---

## 3. 世界反映パイプラインと固有サブシステム (Stage 3)

### 3.1 `MAIN-LOOP-1`・`PERFORM`・`CLOCKER` の流れ

1. **`MAIN-LOOP-1` (`misc.zil:267`)**:
   - `PARSER()` 成功後、`P-PRSI` / `P-PRSO` 内の `IT` を `P-IT-OBJECT` に置換（暗闇時は `TOO-DARK-FOR-IT?` で中断）。
   - `V?WALK`・目的語 0 個・目的語 1 個以上に分岐し、複数目的語 (`NUM > 1`) または `ALL`/`EVERYT` 時は `DONT-ALL` (`misc.zil:434`) でフィルタリングして 1 件ずつ `PERFORM-PRSA` を呼び出します。
   - **重要定数**: 本作の `M-FATAL` は **`8`**（Zork I の `2` ではない、`misc.zil:79`）です。`M-FATAL` (`8`) が返ると複数目的語ループと `P-CONT` を破棄します。
   - `CLOCKER-VERB?` (`misc.zil:477`: `VERSION`, `HELP`, `$RECORD`, `$UNRECORD`, `$COMMAND`, `$RANDOM`, `SAVE`, `RESTORE`, `RESTART`, `QUIT`, `SCRIPT`, `UNSCRIPT`, `BRIEF`, `SUPER-BRIEF`, `VERBOSE`, `SCORE` の 16 語) が真かつ `TELL` 以外のとき、現在地の部屋アクションを `M-END` で呼び出します。
   - 最後に `CLOCKER-VERB?` が真なら `CLOCKER()` を実行します。
2. **`PERFORM` (`misc.zil:516`)**:
   - 呼び出し前の `(PRSA, PRSO, PRSI)` を退避・復元する再入可能設計です。
   - `HIM` / `HER` を `VISIBLE?` な `P-HIM-OBJECT` / `P-HER-OBJECT` に解決します（不可視時は `FAKE-ORPHAN` または `REFERRING` を呼び `M-FATAL = 8` を返却）。
   - `THIS-IS-IT` 更新後、`NOT-HERE` → `WINNER` の `ACTION` → `LOC(WINNER)` の `M-BEG` → `PREACTIONS` → `PRSI` → `PRSO` → `ACTIONS` の優先順で `D-APPLY` します。
3. **`CLOCKER` と静的初期割り込み (`misc.zil:692-765`)**:
   - `C-TABLE` (`C-TABLELEN = 60`, `C-INTLEN = 4`) は初期状態で末尾 3 スロットが静的に埋められており (`C-INTS = 48`)、ゲーム開始直後から **`I-PIRATE-ATTACK (-1)`**、**`I-COFFER (5)`**、**`I-CRULLEY (9)`** が稼働します（`GO` 内の `QUEUE` 呼び出しはコメントアウトされています）。
   - `QUEUE` は `CLOCK-HAND` より後ろのスロットに再登録する際、`TICK = -(TICK + 3)` で負数補正し、同一ターン内での二重減算を防ぎます。

### 3.2 作品固有の 5 大サブシステム

#### ① 服装・変装・階級判定システム (`clothes.py`, `CLIMBING`, `BALLROOM-ENTRANCE`)
主人公が 18 世紀の若い貴婦人 (`PROTAGONIST`) であるため、「何を着ているか」が物理行動と社会的通行許可の両方を制御します。
- **ボーイ変装 (`BOY-DRESS?`)**: `SLEEPING-CUPBOARD` で `PANTS` と `SHIRT` を着ると `BOY-DRESS? = True` になります。これが偽のまま甲板 (`POOP`, `QUARTERDECK`, `MAIN-DECK`, `FOCSLE`) へ出ると海賊たちに正体が露見し、即座にゲームオーバー (`JIGS-UP`) となります。
- **舞踏会ドレス (`GOWN`)**: `BEDROOM` で `GOWN` を着ないと、`FOYER` の執事や `BALLROOM-ENTRANCE` (`island.zil:714`) が「みすぼらしい格好の娘／汚い小僧」として入場を拒否します。
- **登攀制限 (`CLIMBING`、`globals.zil:1276`)**: `DRESS` または `GOWN` を着用中 (`WORNBIT`) は、縄梯子・マスト・蔦の昇降がすべて禁止されます（`"In these clothes? You jest."`）。

#### ② 非同期・非ブロッキング会話＆リアクションシステム (`AWAITING-REPLY`, `REACTION`, `I-REPLY`)
本作は `READ()` で入力をブロックする代わりに、会話の問いかけ時に `QUESTIONER`・`AWAITING-REPLY` (`1..17`)・`I-REPLY` (1〜2 ターン) をセットし、次のプレイヤー入力の動詞を **`REACTION`** (`REACTION-POSITIVE = 1` / `REACTION-NEUTRAL = 0` / `REACTION-NEGATIVE = -1`) として解釈します。
- `V-YES` / `V-NO` は `AWAITING-REPLY` の番号に応じて応答文を変化させます。
- `AFFIRMATIVE-ANSWER` (`globals.zil:1058`) により、`KISS`・`EMBRACE`・`CURTSEY`・`DANCE`・`THANK`・`I-LOVE-YOU` などの好意的行動も自動的に `YES` と同等に扱われます。
- **死の会話チェック (`I-LDANCE`)**: Lafond に `"Will you dance?"` と問われた際、`REACTION-POSITIVE` を返さないと 2 ターン後に `I-CKILLS-DAD` が発火し、父が殺されて主人公も後追い自殺 (`H-JIGS-UP(..., DAD_DEAD=True)`) します。

#### ③ 潮汐・海流・漂流物理エンジン (`I-CURRENT`, `I-LOOK-SEA`, `I-TIDES-TURN`)
- **海賊船の漂流 (`I-LOOK-SEA`, `ship.zil:2424`)**: 15 ターンごとに `SHIP-LOC` が `+1` され、`SHIP-LOC == 10` に達すると暗礁に座礁して難破（`FWTD`）します。`FOCSLE` の `LEVER` を上げて `ANCHOR` を落とす (`FCLEAR(ANCHOR, MUNGBIT)`) と `I-LOOK-SEA` が停止します（+1 点）。
- **樽・小舟の漂流 (`I-CURRENT`, `ship.zil:2481`)**: `CASK`（初期位置 `CASK-LOC = SHIP-LOC - 2`）または `SKIFF`（`SKIFF-LOC = 5`）に乗ると毎ターン `ROWING` (`-1`, `ROWWEST = -3`, `ROWEAST = 2`) が加算され、西（岸 `SHALLOWS`、位置 `1`）へ流されます。`CASK` にはオールがないため自動的に岸へ漂着します。

#### ④ 三層結末・敗北システム (`JIGS-UP` / `H-JIGS-UP` / `FWTD`)
通常の死亡 (`JIGS-UP`) に加え、ロマンス作品特有の 2 種類の敗北演出が実装されています。
- **`FWTD` ("a fate worse than death")**: 殺害ではなく、誘拐・監禁・ポルトガル船への拉致・薬で眠らされて Lafond に辱められる等の「死よりも惨めな運命」でゲーム終了。
- **`H-JIGS-UP`**: Nicholas または父 Dimsford が死亡した際、主人公自身は無傷でも絶望・自責の念から生ける屍／自害に至る専用ゲームオーバー (`verbs.zil:3285`)。

#### ⑤ 原作 ZIL と生成コードの既知の挙動差・バグ
実プレイ検証とコード解析により、以下の 2 点の特異挙動を確認しています。
1. **原作 ZIL のグローバル変数代入ミス (`island.zil:1949`)**: `SPICES-F` 内で Lafond に香辛料を吹きかけた際、原作が `<SETG LAFOND-LOOKING <>>` ではなく **`<SET LAFOND-LOOKING <>>`**（ローカル変数代入）と書かれているため、生成コード `island.py:1844` でも `LAFOND_LOOKING = False`（`ZG.` なし）になります。結果として `I-LSED` が `LAFOND-CTR == 6` に到達して `ZG.LAFOND_LOOKING = True` が立ってしまうと、香辛料を吹きかけても `ZG.LAFOND_LOOKING` が解除されず部屋から出られなくなります。
2. **`V?POUR` の `PREACTIONS` 範囲外 (`syntax.zil:546`, `misc.py:704`)**: `SYNTAX POUR ... = WASTES PRE-POUR POUR` は `ACTION` が `WASTES` で `VERB-NAME` が `POUR` ですが、生成コードでは `SYMBOL('V?POUR')` (352) が `ZG.PREACTIONS` テーブル長を超えており、`pour wine in blue glass` や `fill blue glass with wine`（内部で `V?POUR` を呼ぶ）を実行すると `ZilError: table index 352 out of range` で停止します。

---

## 4. 因果的ターニングポイントと登場人物視点 (Stage 4)

### 4.1 クリアまでの因果依存グラフ

```mermaid
flowchart TD
    S0["開始: CABIN (I-COFFER/I-CRULLEY 稼働)"] --> S1["プロローグ脱出: DEUX-DECK -> CAPT-QUARTERS"]
    S1 --> S2["窓破壊: COFFER を窓へ (+1) & BOY-DRESS 着替え (+2)"]
    S2 --> S3["船の危機回避: 水濡れ RAG で FUSE 消火 (+1) & LEVER で投錨 (+1)"]
    S3 --> S4["必需品回収: MIRROR + BOTTLE(LAUD) + DAGGER + PORK"]
    S4 --> S5["脱出: CASK で LINE 切断 (+1) -> SHALLOWS -> BEACH"]
    S5 --> S6["情報・変装: KITCHEN で LUCY から GARTER 入手 / BEDROOM で GOWN 着用 (+1)"]
    S6 --> S7["潜入・舞踏: 執事買収 (+1) -> BALLROOM で Jamison/Lafond と踊る (+1)"]
    S7 --> S8["東翼・地下牢: SUPPER-ROOM テーブル下 -> LIBRARY(TREATISE+1, GLOBE+1) -> CELL-1(KEY, HORN)"]
    S8 --> S9["ワニ無力化 (DOPED PORK/GARTER +1) -> CELL-4 で父と再会 (+1)"]
    S9 --> S10["召還: I-HARRESTED -> I-SUMMONS -> LAFS-ROOM (+1)"]
    S10 --> S11["酒宴・救出要請: 青グラス飲酒 -> 紙一重で SPICES (+1) -> MIRROR 合図 (+1)"]
    S11 --> S12["最終決戦: DUNGEON(CRULLEY+1, BROOCH+1, SALTS+1) -> GALLERY ロープ (+1)"]
    S12 --> S13{"海岸 BEACH 決着 (I-ENDGAME)"}
    S13 -- "PISTOL 装填(+1) & CRULLEY 狙撃(+1)" --> E4["Rank 4: Happily Ever After (25/25)"]
    S13 -- "GARTER+STONE(+1) & CRULLEY 狙撃(+1)" --> E1["Rank 1: Orphan (父犠牲)"]
    S13 -- "PISTOL 装填(+1) & 空へ発砲(+1)" --> E2["Rank 2: Love Transcending Death"]
    S13 -- "SKIFF で逃亡 (SCORE=25)" --> E3["Rank 3: Pirate Queen"]
```

### 4.2 不可逆なソフトロックと即死要因

| 要因 | 発生条件 | 結果・対策 |
|---|---|---|
| **船上アイテムの取り忘れ** | `MIRROR`（手鏡）または `BOTTLE`（ラウダナム）を取らずに `CASK` / `SKIFF` で島へ渡る | 船は復帰不能（`CASK` は消滅、`SKIFF` は帰還しても間に合わない等）。`TRAY` が鏡の代用になる場合もあるが、`BOTTLE` なしではワニ／執事の無力化や 25 点達成が極めて困難 |
| **導火線・座礁タイムリミット** | `HOLD` の `FUSE` を消さずに放置 (`I-TEAR-RAG` 85t + `I-SHIP-EXPLODES` 15t)、または `LEVER` を上げずに放置 (`SHIP-LOC == 10`) | 船が爆散または座礁すると、終盤の `SIGNAL-SHIP` が失敗し、海賊の援軍も来ず勝利不能になる |
| **父によるワニ覚醒** | 眠らせたワニ (`I-CROC-SLEEPS`) や猿轡 (`GARTER`) を付けたワニの部屋を父と通る | 父が勝手にワニを撫でて起こし、`GARTER` も外してしまう (`DAD-FOLLOWS-YOU` / `ANTEROOM`)。終盤は `COOKIE` にワニの相手をさせて通過する必要がある |
| **隠し扉の閉め忘れ** | `LIBRARY` の `PORTRAIT` を開けたまま `I-SUMMONS` を迎える | 執事に秘密通路への侵入が露見し、即座に連行・監禁 (`FWTD`) |
| **決闘ロープのタイミング** | `GALLERY` で `I-DUEL` の `HERO-CTR >= 15` 以降にスイングする、または `I-DUEL` 以外の時にスイングする | 敵味方に誤殺される (`JIGS-UP`) か、踊り子に突っ込んで気絶・追放 (`FWTD`) |

### 4.3 登場人物視点での 3 層評価

1. **物理的・工学的必然**: 湿った布切れ (`WET-RAG`) を金網の隙間から投げて導火線を消す、錨のウィンチを解放して座礁を防ぐ、海流 (`I-CURRENT`) に乗って樽で漂着する、シャンデリアの滑車ロープを解いて階下へ体当たりする、火薬と拳銃を装填して狙撃する——いずれも 18 世紀の帆船と屋敷の物理構造に即した説得力ある解決法です。
2. **物語的・儀式的必然**: 貴婦人が男装して甲板に紛れ込み、舞踏会ではドレスを纏って敵役と踊り、父の命を盾に脅迫され、気付け薬（Smelling Salts）で恋人を蘇生させ、最後は愛と犠牲の選択（Rank 1〜4）を突きつけられる構成は、ゴシック・ロマンス小説の様式美そのものです。
3. **構造的・システム的不条理**: `I-LDANCE` における 1 ターンの返答遅延による父の即死、そして `island.zil:1949` の `<SET LAFOND-LOOKING <>>` バグや `V?POUR` のテーブル参照外は、物語内論理ではなく実装上の制約・バグとして現れます。

---

## 5. 初見の知的理想行動 vs 必須行動、および人間ドラマの再構成 (Stage 5)

### 5.1 初見の知的理想行動とクリア必須行動のギャップ

| フェーズ | 初見情報から導かれる知的・理想的な行動 | コード上で実際に要求される必須行動 | ギャップの本質 |
|---|---|---|---|
| **船内脱出** | 男装したからには、すぐ甲板から小舟 (`SKIFF`) で逃げて島へ向かう | 逃げる前に船倉の火薬庫の導火線を消し (`FUSE`)、船首の錨を落とし (`LEVER`)、乗員室で割れた鏡と薬瓶を回収する | 後に自分が呼び戻す「海賊船」が自爆・座礁しては詰むという、時間軸を跨いだ因果設計 |
| **舞踏会での対峙** | 父を人質に取った悪党 Lafond の誘いは毅然と拒否 (`NO`) する | 必ず **`YES`** と答えて Lafond と踊らなければならない | 拒否すると 2 ターン後に `I-CKILLS-DAD` で父が処刑され即ゲームオーバーになる（屈辱的な妥協が必須） |
| **秘密通路の発見** | 執事に賄賂を渡したのだから、そのまま東側の廊下 (`HALL-E`) へ進む | 執事は `FOYER` から東への通行を絶対に許さないため、`BALLROOM` → `SUPPER-ROOM` の**長いテーブルの下を這って**東廊下へ抜ける | 社交界の玄関口では通れない場所を「テーブルの下を這う」という非貴族的・物理的抜け道で突破する構造 |
| **寝室での酒宴** | Lafond に注がれた酒を警戒して飲まずにやり過ごすか、すぐ香辛料で反撃する | まず素直に青いグラスを飲み（または 2 ターン経過させ）、**Jamison が乱入して捕縛されるイベント (`LAFOND-CTR == 2`)** を起こしてから香辛料で反撃する | Jamison が地下牢へ送られないと最終盤の脱獄・決闘ルートが成立しないというイベント順序依存 |

### 5.2 作品内で行われていた行為と人間ドラマの再構成

- **過去軸（開始前の因縁）**: 主人公の父 **Ernest Dimsford** は、かつて *Helena Louise* 号の名のもとに関わりを持った人物（主人公の母の名と同じ船名）。悪徳総督 **Jean Lafond** は、Jamison の兄を殺して指輪 (`LRING`) を奪い、Dimsford を地下牢 (`CELL-4`) に監禁し、さらに手先 **Davis** を使って主人公を人質として島へ連れ去ろうとしていました。一方、*Falcon* こと **Captain Nicholas Jamison** は、Dimsford からの密書 (`LETTER`) を託され、復讐と救出のために *Lafond Deux* 号を襲撃しました。また屋敷の厨房では、元ロンドンの女性 **Lucy** が Dimsford と密かに愛し合っており、赤のガーター (`GARTER`) にその想いを託していました。
- **現在軸（2 日間のドラマ）**: 海賊船上での劇的な出会いから 2 日後、島に辿り着いた主人公は、男装の少年から華やかな夜会服の令嬢へと姿を変え、敵の懐である舞踏会へ飛び込みます。父を救うために仇敵 Lafond と踊り、寝室での屈辱に耐えながら隙を突いて胡椒を吹きかけ、月明かりを手鏡で反射して海賊たちを呼び寄せます。最後は恋人の救出、父の救出、そしてシャンデリアからの劇的な飛び降りを経て、夜明けの浜辺で Crulley の凶弾を阻止することで、4 通りの未来（幸福な船出、父を失った孤児、復讐の海賊女王、死をも超える愛）へと辿り着きます。

---

## 6. 点数 (25 点満点) の全獲得源

`V-SCORE` (`verbs.zil:1882`) の満点は **25 点**（すべて `+1` 点、および逃亡エンド時の `SCORE = 25`）です。相互排他を含め全獲得源は以下のとおりです。

| # | 条件 | 点 | ルーチン / 箇所 |
|---|---|---:|---|
| 1 | `CAPT-QUARTERS` で `COFFER` を窓に投げて割る | +1 | `WINDOW-F` (`globals.py:1522`) |
| 2 | `SLEEPING-CUPBOARD` で `PILE-OF-CLOTHES` を調べる/取る | +1 | `PILE-OF-CLOTHES-F` (`clothes.py:59`) |
| 3 | 男装 (`PANTS` または `SHIRT` を着る) | +1 | `GARMENT-F` (`clothes.py:184`) |
| 4 | 船倉 `HOLD` で水濡れ `RAG` を投げ `FUSE` を消火する | +1 | `GATE-F` (`ship.py:976`) |
| 5 | 船首 `FOCSLE` で `LEVER` を上げて錨を落とす | +1 | `LEVER-F` (`ship.py:1977`) |
| 6 | 船室 `CREWS-QUARTERS` で `BOTTLE` (ラウダナム) を取る | +1 | `BOTTLE-F` (`clothes.py:677`) |
| 7 | `QUARTERDECK` で `CASK` に入り `LINE` を切って海へ脱出 | +1 | `LINE-F` (`ship.py:1585`) |
| 8 | `BEDROOM` で `GOWN` を着る | +1 | `GARMENT-F` (`clothes.py:201`) |
| 9 | `FOYER` で執事に `BANKNOTE` (または `INVITE`) を渡す | +1 | `BRIBE-BUTLER` (`extras.py:835`) |
| 10 | `BALLROOM` で Lafond と踊り切る | +1 | `I-LDANCE` (`extras.py:1230`) |
| 11 | `LIBRARY` で `Treatise of Power` を傾ける | +1 | `POWER-F` (`island.py:1424`) |
| 12 | `LIBRARY` で地球儀の `St. Sinistra` を押し隠し扉を開ける | +1 | `GLOBE-F` (`island.py:1339`) |
| 13 | `CELL-1` で `LARGE-KEY` を取る | +1 | `KEY-F` (`globals.py:612`) |
| 14 | `ANTEROOM` でワニを眠らせる **または** 猿轡をする（排他） | +1 | `I-CROC-SLEEPS` (`island.py:2121`) / `CROC-F` (`island.py:2826`) |
| 15 | `CELL-4` に入り父と再会する | +1 | `CELL-4-F` (`island.py:3212`) |
| 16 | `LAFS-ROOM` に入る | +1 | `LAFS-ROOM-F` (`island.py:1643`) |
| 17 | `LAFS-ROOM` で Lafond の顔に `SPICES` を吹きかける | +1 | `SPICES-F` (`island.py:1841`) |
| 18 | `LAFS-ROOM` から手鏡（または銀盆）で船へ合図を送る | +1 | `SIGNAL-SHIP` (`ship.py:1274`) |
| 19 | 執事に薬入りワインを飲ませて眠らせる | +1 | `I-WATCH-SLEEP` (`island.py:2099`) |
| 20 | `DUNGEON` で Crulley を撃退する | +1 | `CRULLEY-F` (`extras.py:97`) |
| 21 | `DUNGEON` でブローチを使い Jamison の手錠を解く | +1 | `MANACLES-F` (`island.py:3056`) |
| 22 | `DUNGEON` で気付け薬 (`SALTS`) を使い Jamison を蘇生する | +1 | `REVIVE-HERO` (`clothes.py:638`) |
| 23 | `GALLERY` で決闘中にロープでスイングし Lafond に体当たり | +1 | `ROPE-F` (`island.py:2382`) |
| 24 | 浜辺決戦準備: `PISTOL` 装填 **または** `GARTER` に `STONE`（排他 `PENULTIM-POINT`） | +1 | `PISTOL-F` (`extras.py:1762`) / `GARTER-F` (`clothes.py:477`) |
| 25 | 浜辺決着: `CRULLEY` 狙撃 **または** 空へ発砲 **または** 石投擲（排他） | +1 | `PISTOL-F` (`extras.py:1795, 1788`) / `STONE-F` (`ship.py:2783`) |
| (特例) | 浜辺決戦中に小舟 (`SKIFF`) で海賊船へ逃げ帰る (`Rank 3`) | `= 25` | `I-ENDGAME` (`extras.py:1817`) |
