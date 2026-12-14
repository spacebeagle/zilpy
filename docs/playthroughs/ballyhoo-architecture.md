# Ballyhoo (Python 版) の内部構造と因果解析

ZilPy が *Ballyhoo* の ZIL ソース (`ballyhoo/`) から生成した Python 版 (`out/ballyhoo/`) を、静的構成要素・パーサーの内部処理・ゲーム世界への反映パイプライン・固有サブシステム・クリアを阻む因果的ターニングポイント・物語と人間ドラマの観点から詳細に解説します。

- **ネタバレ注意:** 仕掛けの解き方、不可逆な詰み条件、真犯人の動機、エンディング条件まで記載しています。
- **解析手順の再現性:** 本ドキュメントを作成した解析計画と手順は、`GameArchitecture.md`（および基礎棚卸し手順の `infocomGame.md`）に準拠しています。
- **元の ZIL の位置:** `parser.zil:125` のように記載します。生成コードの各定義直前の `# zil:` 注記と `out/ballyhoo/zilmap.json` から対応を引けます。

---

## 1. 全体像 (Stage 1)

### 1.1 規模

| 項目 | 数 |
|---|---|
| モジュール (ZIL ファイル) | 11 |
| 総行数 (生成 Python コード) | 21,013 行 |
| ルーチン | 743 |
| 部屋 | 36 |
| オブジェクト (部屋以外) | 203 |
| 構文 (`SYNTAX`) | 393 (動詞の語 146 個) |
| 割り込みの `QUEUE` 登録箇所 | 103 (割り込みルーチン 33 個) |
| グローバル変数・定数 | 297 |
| 満点 | 200 点 (10 点 × 20 イベント、`VALUE`/`TVALUE` は 0) |

ルーチンを役割で分類すると次のとおりです（`tools/analyze_game.py` による自動分類）。

| 役割 | 数 | 例 |
|---|---|---|
| オブジェクトのアクション | 188 | `FAT-F`、`HEADPHONES-F`、`TRAP-F` |
| 動詞のアクション (`V-*`) | 182 | `V-WALK`、`V-CLAP`、`V-PHONE` |
| そのほか | 169 | `PLAY-HAND`、`DREAM`、`JOEY-SCARED?` |
| そのほか (パーサー) | 53 | `PARSER`、`NUMBER?`、`CLEAN-TALK?` |
| そのほか (動詞の補助) | 38 | `GOTO`、`JIGS-UP`、`FINISH` |
| 部屋のアクション | 35 | `STANDS-ROOM-F`、`PROP-ROOM-F`、`LEFT-HANGING-F` |
| 割り込み (`I-*`) | 33 | `I-MEET`、`I-STANDS`、`I-END-GAME` |
| そのほか (共通のオブジェクト) | 32 | `PROTAGONIST-F`、`NOT-HERE-OBJECT-F` |
| 事前アクション (`PRE-*`) | 11 | `PRE-BOARD`、`PRE-BUY`、`PRE-PUT` |
| マクロから作った関数 | 2 | `PROB` 等 |

### 1.2 モジュールと読み込みの順

メインの `m4.py` (`m4.zil`) が次の順にモジュールを `from ... import *` で読み込み、最後に `ZG._link()` と `ZG.GO()` を実行します。

| # | モジュール | 行数 | ルーチン | 部屋 | オブジェクト | 構文 | 主な中身 |
|---|---|---|---|---|---|---|---|
| 1 | `m4` | 52 | 0 | 0 | 0 | 0 | 入口。タイトル出力 (`*** J3: Interactive Mystery ***`)、`PROPDEF` (`SIZE` 5, `CAPACITY` 0) |
| 2 | `misc` | 789 | 17 | 0 | 1 | 0 | `GO`、`MAIN-LOOP`、`MAIN-LOOP-1`、`PERFORM`、`QUEUE`/`INT`/`CLOCKER` |
| 3 | `parser` | 2,155 | 53 | 0 | 0 | 0 | 拡張パーサー（通貨解析・罵倒語フック `CLEAN-TALK?`・副詞 `P-ADVERB`） |
| 4 | `syntax` | 1,465 | 0 | 0 | 0 | 389 | 語彙 (`DIRECTIONS` 12 方向・`BUZZ`・`SYNONYM`) と構文 389 個 |
| 5 | `record` | 54 | 4 | 0 | 0 | 4 | デバッグ/記録用構文 (`#RANDOM`, `#COMMAND`, `#RECORD`, `#UNRECORD`) |
| 6 | `verbs` | 3,873 | 230 | 0 | 2 | 0 | 標準動詞群、`V-SCORE` (200 点満点)、`V-CLAP`、`V-PHONE`、`JIGS-UP` |
| 7 | `globals` | 1,449 | 56 | 0 | 31 | 0 | 共通オブジェクト、`PROTAGONIST-F`、`PROTAGONIST-HACK-F`、`NOT-HERE-OBJECT-F` |
| 8 | `cards` | 267 | 9 | 0 | 0 | 0 | 4 デッキ・ブラックジャックエンジン (`PLAY-HAND`、`ACE-CHECK`、`SHUFFLE-DECK`) |
| 9 | `way` | 3,841 | 129 | 16 | 64 | 0 | ミッドウェイ・見世物小屋・獣舎・ラジオ・カセットデッキ (16 部屋) |
| 10 | `bigtop` | 2,348 | 81 | 9 | 28 | 0 | 観客席の夢・ビッグトップ・綱渡り・ライオンの檻 (9 部屋) |
| 11 | `outside` | 4,720 | 164 | 11 | 77 | 0 | バックヤード・事務所・小道具テント・キャンプ・ピエロのトレーラー・終盤 (11 部屋) |

---

## 2. パーサーの内部処理と *Ballyhoo* 固有拡張 (Stage 2)

*Ballyhoo* のパーサー (`parser.py`, 53 ルーチン) は Z-machine v3 ベースの標準構造を持ちつつ、**サーカス・推理劇特有の 4 つの拡張** が組み込まれています。

### 2.1 バッファと辞書構造

- **入力バッファ:** `P-INBUF`, `RESERVE-INBUF`, `OOPS-INBUF` は各 60 バイト (`ITABLE('BYTE', 60)`)。`GO()` 内で `PUTB(ZG.P_LEXV, 0, 59)` が設定されます。
- **字句テーブル:** `P-LEXV`, `AGAIN-LEXV`, `RESERVE-LEXV` は各 120 バイト (`P-LEXWORDS=1`, `P-LEXSTART=1`, `P-LEXELEN=2`, `P-WORDLEN=4`)。
- **辞書エントリ:** v3 標準の 6 文字辞書 (`P-PSOFF=4`, `P-P1OFF=5`, `P-P1BITS=3`)。
- **`SIBREAKS`:** `'.,"'`。`PARSER` の字句走査ループ (`parser.zil:383`) では、直前の語 (`LW`) が `mr` または `dr` で次が `period` (`.`) の場合にピリオドを結合して `MR`/`DR` に戻す特例処理があります。

### 2.2 *Ballyhoo* 固有の 4 つのパーサー拡張

1. **通貨・時刻解析 (`NUMBER?`, `parser.zil:640`)**:
   - `$` や `dollar` / `cent` / `cents`、および `$1.85` のような小数点形式を認識し、`P-AMOUNT`（セント単位の整数、例: `185`）と `P-DOLLAR-FLAG = True` をセットし、`INTNUM` の `SDESC` を `'money'` に書き換えます。
   - コロン `:` を含む場合は時刻として `P-NUMBER = TIM * 60 + SUM` に変換します。
2. **痛み・罵倒語フック (`CLEAN-TALK?`, `parser.zil:1354` / `BUZZER-WORD?`, `parser.zil:1305`)**:
   - `BUZZ` 語に 27 語の罵倒語・感嘆詞 (`FUCK`, `DAMN`, `SHIT`, `HELL`, `DARN`, `OUCH` 等) が登録されています。
   - 通常時は `BUZZER-WORD?` が `[That's uncalled for.]` と弾きますが、ネズミ捕りに指を挟まれたりゴリラに踏まれる直前など **`I-CURSE` 割り込みが稼働中の場合**、`PARSER` の字句ループ先頭で `CLEAN-TALK?` が横取りします。
   - `DIRTY-WORD?`（汚い罵倒）は `TOO-DIRTY` で叱責され、`LIGHT-WEIGHT?`（`hell`, `darn`, `ouch` 等の軽い悪態）を 2 回入力 (`CURSED-ONCE?`) すると `"Cut! Cut! Okay, that's a wrap."` として `I-CURSE` を解除できます。4 回を超えると強制的に痛みに負けて `I-CURSE` が終了します。
   - なお、`RUNNING?(I-CURSE)` 中は `AGAIN` / `G` も使用禁止になります (`parser.zil:318`)。
3. **前方表現フラグ (`IN-FRONT-FLAG`, `parser.zil:12`)**:
   - `in front of ...` / `head of ...` を検出すると `IN-FRONT-FLAG = True` を立て、行列 (`LONG` / `SHORT`) への割り込みや移動先の判定に利用します。
4. **副詞保持 (`P-ADVERB`) と `SAY` 禁止**:
   - `BUZZER-WORD?` は `say` を入力するとマニュアル参照を促すメッセージ (`TELL-SEE-MANUAL`) を出して拒否します。

### 2.3 パーサーをバイパスする例外箇所 (`READ()` の直接呼び出し)

`Select-String -Path out\ballyhoo\*.py -Pattern "READ\("` による全数調査の結果、通常パーサー外で `READ()` を呼ぶ箇所は次の 4 箇所です。

- `verbs.py:183` (`YES?`): ブラックジャックのヒット確認 `(Y is affirmative)` や終了確認。
- `verbs.py:200` (`FINISH`): ゲームオーバー／クリア後の `RESTART` / `RESTORE` / `QUIT` 受付。
- `verbs.py:2989` (`I-REPLY`, `AWAITING-REPLY == 5`): 「最後の藁 (`last straw`)」のダミージョークで偽の `TELL_FINISH()` プロンプトを出し、1 行入力させてから「まだ終わらない」と再開させるメタ演出。

---

## 3. 世界反映パイプラインと固有サブシステム (Stage 3)

### 3.1 `MAIN-LOOP-1` と `PERFORM` (`misc.zil:270-618`)

```mermaid
flowchart TD
    P["PARSER()"] -->|False| FAIL["P-CONT=False / 時計進まず"]
    P -->|True| IT["IT を P-IT-OBJECT に置換"]
    IT --> BR{"WALK / 0語 / 複数語"}
    BR --> PF["PERFORM(PRSA, PRSO, PRSI)"]
    PF --> MEND{"V != M-FATAL & 非メタ動詞?"}
    MEND -->|Yes| REND["HERE.ACTION(M-END)"]
    MEND -->|No| CHK
    REND --> CHK{"非メタ動詞?"}
    CHK -->|Yes| CLK["CLOCKER() (割り込み実行 & MOVES+1)"]
    CHK -->|No| END["ターン終了"]
```

- **`CLOCKER()` をスキップするメタ動詞** (`misc.py:534`): `TELL`, `BRIEF`, `SUPER-BRIEF`, `VERBOSE`, `VERSION`, `QUIT`, `SCORE`, `SAVE`, `RESTORE`, `SCRIPT`, `UNSCRIPT`, `HELP`, `RESTART`。
- **`PERFORM` のディスパッチ優先順位** (`misc.zil:595-618`):
  1. `NOT-HERE-OBJECT` が含まれる場合 → `NOT-HERE-OBJECT-F`
  2. `WINNER` の `ACTION`（通常は `PROTAGONIST-F`、マスク着用時は `PROTAGONIST-HACK-F` に差し替え）
  3. 現在地 `LOC(WINNER)` の `ACTION(M-BEG)`
  4. `PREACTIONS[PRSA]`
  5. `PRSI` の `ACTION`
  6. `LOC(PRSO)` の `CONTFCN`
  7. `PRSO` の `ACTION`
  8. `ACTIONS[PRSA]` (`V-*`)

### 3.2 作品固有の 5 大サブシステム

1. **演技者横取り (`PROTAGONIST-HACK-F`, `globals.zil:813`)**:
   - ピエロのマスク (`MASK`) を着用 (`WEAR MASK`) すると `PUTP(PROTAGONIST, 'ACTION', PROTAGONIST-HACK-F)` に差し替えられ、会話系動詞 (`ASK-ABOUT`, `TELL`, `HELLO` 等) が「マスクで声がくぐもる」として遮断され、`INHALE` / `KISS` も遮断されます。外すと `PROTAGONIST-F` に戻ります。
   - またヘリウム (`I-HELIUM`) 吸気中は、通常相手には甲高い声で驚かれて会話が中断されますが、警備員 (`GUARD`) に対してのみ `SPEAK-HELIUM = True` となり、小人の Malcom と誤認して改札 (`TURNSTILE`) を開けさせます。
2. **4 デッキ・ブラックジャック (`cards.py`, 9 ルーチン)**:
   - `CARD-TABLE` (52 スロット × 初期値 4 枚) で 4 デッキのシューを再現。`ACE-CHECK` により 21 超過時に A を 11→1 (`+52` マーカー) に自動変換します。
   - ブルー ルーム (`BLUE-ROOM`) で `THUMB`（小人の Comrad Thumb）が同席していると、ディーラーがホールカードを覗き見た際にプレイヤーの足をタップしてカード値 (`DEALER-HOLE` 回) を密告します (`THUMB-TAPPED = True`)。
3. **16 スロット・カセットレコーダー & AM ラジオ (`HEADPHONES-F` / `I-RUN` / `I-RADIO`, `way.zil`)**:
   - `HEADPHONES` 内蔵のテープは 16 スロット (`ON-TAPE` = `0..15`、初期値 `6`、カウンタ表示は `ON-TAPE * 62`)。
   - スロット `0` 等にはジミ・ヘンドリックスのギターソロ、スロット `3, 4` には催眠術師 Rimshaw のサブリミナル音声（`"At the clap of my hands you shall obey my every command."`）が録音されています。
   - `RADIO` を ON (`I-RADIO`) にして `1170` kHz (WPDL 局のクラシック音楽) に合わせ、`record headphones` (`KNOB-SET = V?RECORD`) すると `TAPE-TABLE[ON-TAPE]` に `2`（クラシック音楽）が記録されます。これをゴリラの Mahler に聴かせることで鎮静化できます。
4. **仮想空間「催眠下の観客席迷路」(`DREAM` / `STANDS-ROOM-F`, `bigtop.zil`)**:
   - 催眠術師 Rimshaw にチケットを渡すと `DREAM()` が発動し、所持品と所持金 (`MONEY-BEFORE-DREAM`) を退避し、`POCKET-CHANGE = 1841` ($18.41) に書き換えて仮想の `STANDS-ROOM`（`TLOC` = `1..12` の 12 ノード迷路）へタイムスリップします。
   - 席から立ち上がり、`TLOC == 12` で売り子 (`HAWKER`) に `$1.85` を払うと `LOST-MONEY-LOC = TLOC` が記録されます。現実に戻って `WINGS` で本物の売り子に話しかけて `HAWKER.RMUNGBIT` を立て、再び催眠に入って `LOST-MONEY-LOC` へ移動すると、グラノーラバーが落ちてくる記憶が蘇り `WON-STANDS = True`（+10 点）で覚醒します。
5. **綱渡りバランス＆最終無線救助 (`TIGHTROPE-ROOM-F` / `ACROSS-ROPE` / `I-TREMBLE` / `I-RADIO` / `I-END-GAME`)**:
   - 綱の上 (`ON-ROPE` = `1..5`) ではランダムで `I-TREMBLE` が発火し、`LEAN NORTH/SOUTH` で体勢を立て直さないと `TREMBLE-C == 4` で転落死（`FALL-DOWN`）します。
   - 終盤 (`END-GAME = True`, `APE-LOC = 3`) にゴリラが少女 Chelsea を抱えて綱の中央に陣取ると、ラジオを `1170` に合わせて近づく途中 (`ON-ROPE` 3〜4) で WPDL 局が「寄付の電話がもう 1 本来るまでヴィヴァルディを流さない」と音楽を中断します (`DIAL.RMUNGBIT`)。綱を引き返して事務所 (`OFFICE`) から `phone WPDL` (`CALLED-STATION = True`) し、再び綱を `ON-ROPE == 5` まで進むと、音楽に聴き惚れたゴリラが少女をネットへ落とし、主人公はワイヤーに宙吊り (`LEFT-HANGING`) となって `I-END-GAME` で救出エンディングを迎えます。

---

## 4. 因果的ターニングポイントと障壁解析 (Stage 4)

### 4.1 必須進行ゲートと依存関係

```mermaid
flowchart TD
    START["開始: WINGS (所持金 $12.81)"] --> TICKET["UNDER-STANDS ゴミ漁り -> TICKET (+10)"]
    TICKET --> DREAM1["PARLOR: 催眠1回目 -> 売り子に$1.85払う"]
    DREAM1 --> HAWK["WINGS: 売り子と会話 -> HAWKER.RMUNGBIT"]
    HAWK --> DREAM2["PARLOR: 催眠2回目 -> LOST-MONEY-LOC到達 (+10)"]
    DREAM2 --> GRAN["UNDER-STANDS: GRANOLA入手"]
    GRAN --> FAT["FAT-WEST/EAST: GRANOLA渡し手を取る -> RADIO (+10)"]
    TICKET --> CLOWN_MASK["BESIDE-BIGTOP: MASK入手"]
    FAT --> MEET["PROP-ROOM: 隠れてMunrabと探偵の密談盗聴 (I-MEET)"]
    MEET --> CANVAS["CANVAS通過 (+10) & TRAP出現"]
    TRAP_DIS["TRAPを解除(RMUNGBIT)+チーズで放置 -> MOUSEをBUCKETで捕獲 (+10)"]
    CANVAS --> TRAP_DIS
    TRAP_DIS --> BULL["MEN: MOUSEで象を追い払う (+10)"]
    BULL --> GUARD["BACK-YARD: 風船のヘリウム吸ってGUARDと会話 (+10) -> 改札通過"]
    CLOWN_MASK --> CLOWN["WEST-CAMP: MASKのみ着てノック (+10) -> CLOWN-ALLEY"]
    CLOWN --> ASH["灰からSCRAP入手 & 7ターン待機でチケット裏口の秘密聴取"]
    ASH --> BLUE["NOOK: BLUE-DOOR下にTICKET差し込み (+10) -> 鍵(KEY)入手 (+10)"]
    BLUE --> APE["APE-ROOM: RADIO 1170をカセットに録音しAPEに聴かせる (+10)"]
    APE --> DICK["探偵からNOTEとTRADE-CARD入手"]
    FAT --> OFFICE["ON-WAGON -> OFFICE進入 (+10): SHEET入手 & チャックルズの本名確認"]
    OFFICE --> JOEY["EAST-CAMP: 5証拠+本名でチャックルズ撃退 (+10)"]
    JOEY --> LION["RING/DEN: 肉をCHUTEに投げGRATE閉鎖 -> 獅子台下からCASE入手 (+10)"]
    LION --> ANDREW["BOUDOIR: GUARDがCASEに触れた後ANDREW/JENNYを問い詰める (+10)"]
    ANDREW --> RESCUE["TAMER-ROOM: THUMBと協力しGIRL救出 (+10)"]
    RESCUE --> ENDG["I-GIRL -> 終盤(END-GAME)突入"]
    ENDG --> JIM["RING: 拍手でJIMを催眠しネットを張らせる (+10)"]
    JIM --> ROPE["TIGHTROPE: WPDL(1170)中断 -> OFFICEで電話 -> 再度綱渡りで救出 (+10)"]
```

### 4.2 不可逆なソフトロック・即死一覧（コード検証済み）

| 現象 / トラップ | 発生条件 | コード根拠 | 結果・ダイエジェティック分類 |
|---|---|---|---|
| **ネズミ捕りによるネズミ圧死 (ソフトロック)** | `TRAP` を**セットしたまま** (`not RMUNGBIT`) `CHEESE` を入れて `PROP-ROOM` に置き、2 回出入りする | `outside.py:2116-2122` (`PROP-ROOM-F`) | `DEAD-MOUSE` が生成され、生きた `MOUSE` が永久消失。象を追い払えずクリア不能（**物理的・工学的必然**） |
| **チャックルズの正体露見 (`UNMASKED?`)** | `CLOWN-ALLEY` で `MASK` を外す・トレイを長く持つ・ドアを開けたまま 6 ターン経過 (`CLOWN-COUNTER == 6`) | `outside.py:4464` (`UNMASK`) | 強制退場＆ `WARPED-DOOR` 永久施錠。`SCRAP` や裏口情報未取得なら詰み（**物語的必然**） |
| **ライオンの逆襲即死** | `ELSIE` が `CHUTE` にいる間に `GRATE` を開ける (`OPEN GRATE`) | `outside.py:854` (`GRATE-F`) | `JIGS-UP(2)`（"Nimrod's mane suddenly bursts from the dark passage"）（**物理的必然**） |
| **電気プロッド感電死** | テント上 (`ON-TENT`) で `I-POKE` 中に 3 回以上動かず突かれるか、`PROD` を掴んで落とす/遅れる (`POKE-C == 19`) | `way.py:866, 883` (`I-POKE`) | `JIGS-UP(3)`（**物理的必然**） |
| **ゴリラの殴殺** | `APE-ROOM` で `I-APE` が `APE-C == 7` に達するか、クラシック再生中に `HEADPHONES` を奪う | `way.py:249, 286` (`I-APE` / `HEADPHONES-F`) | `APE-DEATH` → `JIGS-UP(1/4)`（**物理的必然**） |
| **綱渡り中の転落・銃撃・突き落とし** | 1170kHz 電話未完了で `ON-ROPE == 5` に進む / バランスを崩す (`TREMBLE-C == 4`) / ネットなしで落ちる | `bigtop.py:1505, 1585` | `JIGS-UP(1)`（**構造的／物理的必然**） |
| **サーカス団の喧嘩・白杖刺殺・レターオープナー** | 野球チームに 2 回攻撃 (`FIGHT`) / 警備員への過度な敵対 / 事務所での長居 (`BARGE-OFFICE`) | `outside.py:445, 1084, 1509, 1827` | `JIGS-UP(3/5)`（**物理的・物語的必然**） |

---

## 5. 初見の知的理想行動 vs 必須行動 ＆ 人間ドラマの再構成 (Stage 5)

### 5.1 初見の知的理想行動 vs クリア必須行動のギャップ表

| フェーズ | ① 初見情報のみから導かれる知的・理想的な行動 | ② コード上でクリアに実際に要求される行動 | ③ ギャップの本質 |
|---|---|---|---|
| **観客席の記憶と太った女性** | 催眠術で戻った観客席で迷わず出口へ向かい、現実で太った女性に丁寧に話しかけてラジオを借りる | 迷路状の観客席で `$1.85` を払って `LOST-MONEY-LOC` を作り、現実で売り子と会話後に**再度催眠を受けて**同じ席へ戻り、`GRANOLA` を回収して餌付けし、差し出された手を握る | 記憶のトリガーを 2 段階に分断したアドベンチャー的探索設計 |
| **ネズミの捕獲** | チーズをセットしたネズミ捕りを仕掛けてネズミを捕まえる | ネズミ捕りを**解除 (`RMUNGBIT`) した状態**でチーズを置いて部屋を 2 回出入りし、生きているネズミをバケツですくう | 「ネズミ捕りは殺す道具であり生け捕りには使えない」という工学的逆転 |
| **小道具テントの盗聴と脱出** | すぐにテントから出て Munrab に協力を申し出るか、警察 (911) に通報する | タフト大統領像の陰に隠れて `I-MEET` を最後まで盗聴し、探偵の愚鈍さと Munrab の頑迷さを把握してから動く | 警察を呼べない状況（誘拐犯の脅迫と Munrab の体面）をプレイヤーに体験させる構造 |
| **チャックルズへの潜入と尋問** | 見つけた 1〜2 個の決定的証拠（身代金メモや印刷物）を突きつけて自白させる | ピエロのマスク**のみ**を着用して小人に変装し、6 ターン目までドアを閉めたまま待ち、`NOTE`, `SHEET`, `SCRAP`, `TRADE-CARD`, `RIBBON` の **5 点すべて**＋本名 (`EDDIE`) を揃えて突きつける | 厳格な 5 重フラグ同時成立条件 (`JOEY-SCARED?`) による推理網の強制 |
| **クライマックスの救助** | 少女を救出したらそのまま外へ逃げる。綱の上ではラジオを最大音量にしてゴリラを落ち着かせる | `I-GIRL` により Munrab が主人公を誘拐犯と誤認し、探偵に発砲を命じた結果ゴリラが暴走。さらにラジオ局 WPDL が寄付金募集で曲を止めるため、綱の途中で引き返して電話で寄付を約束 (`CALLED-STATION`) してから再登頂する | 善意の誤認と「寄付週間 (Pledge Week)」という不条理な日常の割り込みによるドラマ的緊張の最大化 |

### 5.2 作品内で行われていた行為と人間ドラマの再構成

*Ballyhoo* の物語は、「寂れた移動サーカス（The Traveling Circus That Time Forgot, Inc.）の経営危機と、園長 Munrab の強権的な支配が生んだ内部犯行」という人間ドラマとして設計されています。

1. **過去軸（ゲーム開始前に起きていた事件）**:
   - サーカスは興行収入が落ち込み、Munrab 園長は従業員に怒号と脅迫めいたメモ (`MEMOS`) を送り続けるワンマン経営に陥っていた。
   - 団員の一部（道化師チャックルズこと **Eddie Smaldone**、二重人格の **Andrew/Jenny** のうち Andrew 側、そして小人の **Comrad Thumb** の周囲の悪党連中）は、園長への不満と金銭的困窮から、園長の幼い娘 **Chelsea** を誘拐する計画を実行した。
   - チャックルズは新聞の文字を切り抜いて身代金要求書 (`NOTE`) を作成し（その切り抜き残骸の `M` が `SCRAP` としてピエロのトレーラーの灰皿に残り、計算書 `SHEET` や娘のトレードカード `TRADE-CARD`・赤いリボン `RIBBON` が事件の線として繋がる）、Chelsea を猛獣使い **Katzenjammer** のトレーラーの床下空間 (`CRAWL-SPACE`) に監禁した。
   - 世間体を気にする Munrab は警察を呼ばず、飲んだくれの私立探偵 (`DICK`) を雇って密かに捜査させた。
2. **現在軸（ゲーム中に起きる誤認と和解）**:
   - 主人公は「スポットライトを浴び、喝采を浴びたい」という密かな願望を抱えた一般の観客に過ぎないが、閉園後のサーカスに居残り、一連の証拠を自力で暴いていく。
   - 探偵は無能で酔っ払っており、ゴリラのケージに閉じ込められたりと醜態を晒す一方、小人の **Thumb** は実は少女の居場所を知りつつも悪党仲間を恐れていたが、主人公の助力で良心を取り戻し、Katzenjammer のトレーラーで Chelsea の救出を手助けする。
   - 少女を抱えて戻った主人公を、Munrab は「誘拐犯」と誤認して探偵に撃つよう命じる。その銃声と少女の悲鳴が引き金となり、クラシック音楽で大人しくなっていたゴリラの Mahler が再び暴走し、Chelsea をさらってビッグトップの綱の上へ登ってしまう。
   - そこで主人公は、自分が催眠術やサーカス内で覚えた技術——サブリミナル催眠で道具係の **Jim** を動かして安全ネットを張らせ、綱の上でラジオ局の寄付電話までこなしながら WPDL のクラシック音楽で Mahler を鎮める——を総動員し、Chelsea を救い出す。
   - 最後、綱に宙吊りになった主人公の眼下では、今回の危機を通じてサーカス団員全員が互いを許し合い、和解し、主人公の偉業を称えて安全ネットを差し出し、夢にまで見た「喝采の嵐」の中で幕が閉じる (`I-END-GAME`, `outside.zil:3716`)。
