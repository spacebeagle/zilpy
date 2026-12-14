# SUSPECT ゲームプレイ解説（攻略リファレンス）

> **注意（ライセンス・ネタバレ）**
> 本ガイドは *Suspect*（© 1984 Infocom, Inc.）の生成コード（`out/suspect/`）の解析に基づき、攻略・自動プレイ向けのリファレンスとして作成したものである。MIT ライセンス対象作品ではないため、ゲームの文章やソースコードの転載は行わず、構造・判断基準・手順の解説にとどめる。自力で解きたい場合は読まないこと。

- **対象:** `out/suspect`（エントリ `suspect`）
- **前提:** 本ガイドの数値・フラグ・条件はすべて `out/suspect/*.py` のコード読解により確認済み。

---

## 0. 最初に読むこと（パーサーの落とし穴・実プレイの教訓）

### 0.1 パーサーの落とし穴
| 通らない・危険な入力 | 推奨される入力 | 理由 |
|---|---|---|
| `take glass` | （素手で拾わず、`take trash basket` するか現場で鑑定させる） | `take glass` すると `TOUCHBIT` が付き、指紋が滲んで `DETECTIVE-SEEN` が 11/12 止まりになり **クリア不能** になる |
| `take hair` | `examine mask` の後に **`show hair to detective`**（マスクに入れたまま） | 仮面から抜くと刑事が「証拠を弄った」と怒り、分析も受理もしなくなる |
| `arrest michael` / `arrest alicia` | **`arrest michael and alicia`** | 2 人の共犯であり、単独逮捕は拒否または失敗になる |
| `wait`（1 分待つつもり） | `look`（1 分） / `wait for 5` | 本作の `wait` は既定で **10 分** 進む |
| 疑問文 (`why ...`, `how ...`, `when ...`, `did ...`) | `ask <人> about <話題>` / `tell <人> about <話題>` | 先頭が `why/how/when/did` だとマニュアル参照エラーで弾かれる |
| 追尾中 (`follow <人>`) の空打ち | 空 Enter（改行のみ） | 追尾中に空行を送ると `V-CONTINUE` として 1 歩追尾が進む |

### 0.2 実プレイ上の教訓
- **待機中の割り込みプロンプト:** `wait` / `wait for ...` / `wait until ...` の途中でイベントが起きると `Do you want to keep waiting?`（または `continue what you were doing?`）と聞かれる。続ける場合は **`y`** を送る。
- **犯人に証拠を突きつけない:** `Michael` に `MICHAELBIT` 証拠（信託書類・投資家リスト）を **2 回以上**、または `Alicia` に `ALICIABIT` 証拠（コート等）を **3 回以上** 見せると、`I-FLEE` が発火して 2 人が納屋へ逃走し、Michael が馬に踏み殺されて完全クリア不能になる。証拠は **すべて刑事 (`DETECTIVE`) にだけ見せる** こと。

---

## 1. ゲームの目的と真相・勝利条件

### 1.1 真相
- 被害者 **Veronica Ashcroft** の夫 **Michael Wellman** と **Colonel Robert Marston** は、Ashcroft 家の家族信託から資金を横領し、2 人が 50% ずつ出資するダミー会社へ流用していた。
- Veronica が農場売却（`SALE-AGREEMENT`）と信託調査を進めたことで横領が発覚寸前となり、Michael は愛人 **Alicia Barron** と共謀して Veronica の殺害と「なりすましアリバイ」を計画した。
- ハロウィン当夜（9:00 PM）、Veronica が衣装の汚れを落としに事務所へ戻った隙に、待ち構えていた Alicia があなたの**投げ縄（`ROPE`）**で Veronica を絞殺し、死体を机の裏へ隠して「妖精の女王 Titania」の仮面を奪い、本人になりすまして舞踏室へ戻った。

### 1.2 勝利条件（完全解決 `CASE-OVER`）
警察到着後、**`DETECTIVE-SEEN` を満点の `12`（`DETECTIVE-CONVINCED`）** にした状態で、刑事に **`arrest michael and alicia`**（または `detective, arrest michael and alicia`）を実行する。

#### 全 12 点の立証条件一覧
| # | 証拠・証言 | 加点 | 入手・提示方法 |
|---|---|---|---|
| 1 | 死体 (`CORPSE`) | +1 | 刑事が事務所で発見（または `show body to detective`） |
| 2 | 凶器の投げ縄 (`ROPE`) | +1 | 刑事が事務所で発見（または `show rope to detective`） |
| 3 | Cochrane の名刺 (`CARD`) | +1 | 事務所のくずかご (`WASTE-BASKET`) から回収し刑事に見せる |
| 4 | 農場売買契約書 (`SALE-FOLDER` / `SALE-AGREEMENT`) | +1 | 事務所の大きな机の上から回収し刑事に見せる |
| 5 | Alicia の濡れたコート (`ALICIA-COAT`) | (+2) | 東コート室 (`EAST-COAT-CLOSET`) から回収し刑事に見せる |
| 6 | 9:10〜9:29 PM の雨の証言 | (+2) | **9:10〜9:29 PM に窓際／屋外で `examine weather`** した上で `tell detective about weather`（5 と両方で +2） |
| 7 | 信託書類 (`TRUST-FOLDER` / `TRUST-DOCUMENTS`) | +1 | Michael が BMW トランクに隠した後、`CROWBAR` でこじ開けて回収し刑事に見せる |
| 8 | 投資家リスト (`INVESTOR-LIST`) | +1 | Marston が舞踏室の暖炉 (`BALLROOM-8`) に落としたら **2 ターン以内** に拾って刑事に見せる |
| 9 | 仮面の中の黒髪 (`HAIR`) | +1 | 事務所の `FAIRY-MASK` を `examine mask` して髪を見つけた後、**抜かずに** `show hair to detective`（または `detective, analyze hair`） |
| 10 | 割れたグラス (`GLASS`) | (+1) | `CHECK-GLASS` 実行（`show glass to detective` または `detective, fingerprint glass`） |
| 11 | グラスの成分分析 | (+1) | 同上（初回自動セット） |
| 12 | グラスの指紋鑑定 | (+1) | **`TOUCHBIT` なし（素手で触っていない）状態** で `detective, fingerprint glass` を実行し、Duffy の帰還（20 分後）を待つ |

- **合計:** `1 + 1 + 1 + 1 + 2 + 1 + 1 + 1 + 3 = 12` 点。1 点でも欠けると陪審員を説得できず敗北する。

---

## 2. 詰み条件・ゲームオーバーの一覧

| やってはいけないこと | 結果 | 対策 |
|---|---|---|
| **9:10〜9:29 PM に `examine weather` しない** | `SAW-RAIN-SLACK-OFF?` が立たず、最大 10/12 点で有罪不可 | 9:10 PM 以降〜9:29 PM までに必ず窓のある部屋か屋外で `examine weather` |
| **割れたグラス (`GLASS`) に素手で触る (`take glass`)** | 指紋が滲み、`GLASS-ANALYZED-FOR-PRINTS?` が加点されず 11/12 点止まり | 絶対に `take glass` しない。台所の `TRASH-BASKET` ごと運ぶか、その場に刑事を待って鑑定させる |
| **台所のゴミ箱 (`TRASH-BASKET`) を持ち出したままにする** | 執事が `GLASS` をゴミ箱に捨てられず、ディスポーザーで粉砕 (`REMOVE(GLASS)`) | 執事がグラスを捨て終わるまで `TRASH-BASKET` を台所から動かさない |
| **暖炉の `INVESTOR-LIST` を 2 ターン放置する** | `I-BURNED` 2 回で灰になり、動機証明が永久不可 | Marston が `BALLROOM-8` の暖炉前に来たら即座に `take paper` |
| **仮面から `HAIR` を抜き取る (`take hair`)** | 刑事が証拠汚染として受け取らない | `examine mask` したら `take mask` ごと運び、`show hair to detective` |
| **死体発見後 10 分以内に 5 点以上の証拠を出せない** | `I-START-ARREST` により **プレイヤーが殺人犯として逮捕される** | 警察が来る前に事務所・コート室等の証拠を先回りして集めておく |
| **犯人（Michael / Alicia）に証拠を見せすぎる** | `I-FLEE` で納屋へ逃走し Michael が馬に踏まれて死亡 | 証拠は刑事のみに見せる |
| **時間切れ（翌朝 9:00 AM / 720 分経過）** | `I-GAME-OVER`（朝刊締切に間に合わず強制終了） | 深夜〜未明には逮捕を完了させる |

---

## 3. マップの要点（主要地点のみ）

- **舞踏室 (`BALLROOM-1`〜`9`)**: 開始地点は `BALLROOM-9`（バー付近）。`BALLROOM-8` に暖炉、`BALLROOM-5` がダンスフロア。
- **事務所 (`OFFICE`)**: `HALLWAY-3` の北（または `MEDIA-ROOM` の東、`WALKWAY` の南西）。死体 (`CORPSE`)、投げ縄 (`ROPE`)、大きな机 (`SALE-FOLDER`)、くずかご (`CARD`)、妖精の仮面 (`FAIRY-MASK` + `HAIR`) がある。
- **東コート室 (`EAST-COAT-CLOSET`)**: `HALLWAY-12` の西（`BALLROOM-7` から西へ出た廊下）。`ALICIA-COAT` が掛けられる。
- **台所 (`KITCHEN`)**: `BALLROOM-3` の北。執事が `BALLROOM-8` で掃いた `GLASS` を `TRASH-BASKET` へ捨てる。
- **車庫 (`GARAGE`)**: `GARDEN` → 南 `WALKWAY` → 西 `GARAGE`。（注意: `GARDEN` 初回進入時は番犬が出るため、5 ターンほど待って犬がおとなしくなってから進む）。中に `TOOL-CHEST`（`CROWBAR` 入り）と `BMW`（`BMW-TRUNK`）がある。

---

## 4. 攻略手順（時系列ルート）

### 第 1 幕：雨の確認・酒こぼし・殺人発生（9:00 PM 〜 9:15 PM）
1. **開始 (`BALLROOM-9`, 9:00 PM)**:
   - `I-SPILL`（9:02 PM）で Veronica が `BALLROOM-8` でグラスを落として席を外すまで、無理に後を追わない（`HALLWAY-12` のドタバタに巻き込まれないため）。
   - `west` (`BALLROOM-8`) で状況を観察しておくと良いが、**絶対に `GLASS` を `take` しない** こと。
2. **9:10 PM〜9:29 PM の間に雨を確認（超重要）**:
   - `BALLROOM-9`・`BALLROOM-6`・`PATIO` 等（窓がある部屋または屋外）で **`examine weather`** を実行し、雨が小降りになったメッセージ（`SAW-RAIN-SLACK-OFF?`）を確認する。
3. **警察を呼ぶ／殺人発覚を待つ**:
   - 9:04 PM 頃に Alicia が事務所で Veronica を殺害して入れ替わる。
   - しばらくすると Michael たちが事務所へ向かうか、自分で事務所（`OFFICE`）に入って死体を発見し、電話で警察（`call police`）を呼ぶ（25 分後に警察到着）。
   - **注意**: 死体や投げ縄は動かさず、**死体を絶対に運ばない**こと。

### 第 2 幕：初期証拠の回収（警察到着まで）
1. **事務所 (`OFFICE`) の証拠回収**:
   - `examine wastebasket` → `take card`（Cochrane の名刺）。
   - `examine large desk` → `take sale folder` → `open sale folder`（`SALE-AGREEMENT`）。
   - `examine fairy mask`（中の `HAIR` を見つける）→ **`take fairy mask`**（髪は抜かない！）。
   - （※死体を発見済みなら `phone police` しておく）
2. **東コート室 (`EAST-COAT-CLOSET`)**:
   - Alicia が到着してコートを預けた後、`HALLWAY-12` の西の `EAST-COAT-CLOSET` へ行き、`take alicia's coat`（`examine coat` でラベル確認）。
3. **車庫 (`GARAGE`) の準備**:
   - `GARDEN` を経由して（番犬が出たら 5 ターン待つ）`WALKWAY` → `GARAGE` へ行き、`open tool chest` → `take crowbar`。
   - Michael が `GARAGE` に来て `BMW-TRUNK` に `TRUST-FOLDER` を隠した後、Michael が立ち去ってから **`open bmw trunk with crowbar`** → `take trust folder` → `open trust folder`。

### 第 3 幕：暖炉のリスト救出と警察への提示
1. **暖炉の `INVESTOR-LIST` 救出**:
   - 図書館での密談後、Col. Marston が `BALLROOM-8` の暖炉前で紙（`INVESTOR-LIST`）を暖炉に落とす。
   - **2 ターン以内** に `BALLROOM-8` で **`take paper`**（または `take list`）して灰になるのを防ぐ。
2. **刑事 (`DETECTIVE`) への証拠提示（到着後すぐ 5 点以上出して自分の逮捕を防ぐ！）**:
   - 刑事が事務所で死体と投げ縄を見た後（`DETECTIVE-BEEN-TO-OFFICE?` が真になった後）、集めた証拠を次々と刑事に見せる:
     - `show card to detective` (+1)
     - `show sale folder to detective` (+1)
     - `show alicia's coat to detective`
     - **`tell detective about weather`**（これでコート＋雨の **+2** が成立！）
     - `show trust folder to detective` (+1)
     - `show list to detective` (+1)
     - `show hair to detective` (+1)
3. **割れたグラス (`GLASS`) の指紋鑑定 (+3)**:
   - 執事が `BALLROOM-8` から `KITCHEN` の `TRASH-BASKET` に `GLASS` を捨てた後、`KITCHEN` で **`take trash basket`** して刑事のいる部屋へ運ぶ（または刑事が来るのを待つ）。
   - 刑事が同じ部屋にいる状態で **`detective, fingerprint glass`** を実行（絶対に `GLASS` 本体に触っていないこと！）。
   - Duffy がラボへ持って行き、20 分後に戻るまで `wait for duffy`（途中の確認は `y`）で待つ。戻ってレポートを受け取れば `GLASS` 関連の **+3** が揃い、合計 **12/12 点**！

### 第 4 幕：逮捕・エンディング
- Duffy が戻り、刑事が同じ部屋にいる状態で **`arrest michael and alicia`**（または `detective, arrest michael and alicia`）を実行する。
- `CASE-OVER` が呼ばれ、Michael・Alicia の第一級殺人および Marston の横領罪での有罪判決、そしてピューリッツァー賞受賞・ベストセラー 42 週連続 1 位の完全解決エンディングに到達する。
