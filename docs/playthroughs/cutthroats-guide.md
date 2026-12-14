# Cutthroats ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `cutthroats/`（Infocom *Cutthroats* の ZIL ソース）および ZilPy で変換した Python 版 `out/cutthroats/cutthroats.py`（`out/cutthroats` ディレクトリで `python cutthroats.py` として実行）。

- 「確認済み」= `main.zil` / `events.zil` / `island.zil` / `boat.zil` / `wrecks.zil` / `people.zil` の該当ルーチンを読んで確かめた内容。
- **注意:** 本作は **第 2 回会合 (`I-SECOND-MEETING`) 時に `WRECK-FOUND = RANDOM(2)` で対象沈没船が 2 パターンに分岐** します（沈没船 1: 金貨 → 400ft / 沈没船 2: 皿 → 150ft）。さらに **同梱資料（難破船の古書・地図）に記された緯度・経度** の入力が必要です。

---

## 1. ゲームの目的と勝利条件（確認済み）

1. 合計 3 回の密会を時間通りにこなし、銀行で資金を引き出し、Outfitters Int'l で船と潜水装備を整えて出航する。
2. 海底の目標沈没船から財宝（**沈没船 1 なら `TREASURE-CHEST` を安全ロープで引き揚げる**、**沈没船 2 なら `GLASS-CASE` 内の `STAMPS` を水没させずに持ち帰る**）を回収して浮上する。
3. 浮上時（`UNDERWATER-U`, `wrecks.zil:48`）に、**裏切り者 Weasel が暴かれている (`WEASEL-BLOWN` が真)** か、あるいは **Weasel が McGinty と接触せず証拠封筒が不可視のまま (`ENVELOPE` に `INVISIBLE` が残存)** であれば勝利エンディング（+20 点、`V-SCORE` → `QUIT`）となる。

### 絶対に守るべきこと（確認済み）

| 事項 | 理由 |
|---|---|
| **開始直後に `PASSBOOK`（通帳）を必ず持ち歩く** | 部屋に残すと Weasel が盗み、第 1 回会合に来なくなって進行不能になる |
| **酒を飲みすぎない (`BLOOD-ALCOHOL <= 10`)** | 酔った状態で会合に出ると交渉決裂または崖から突き落とされる |
| **McGinty を密会場所に連れて行かない** | 第 2・第 3 会合や船上に McGinty がいる（または近くにいる）と、その場で刺殺・射殺・転落死する |
| **Outfitters で McGinty がいる間に `BUY` / `RENT` しない** | 店員・Johnny との商談が McGinty に筒抜けになり (`MCGINTY-KNOWS = True`)、先に船を借りられて詰む |
| **McGinty 事務所の封筒 (`ENVELOPE`) から `ID-CARD` を抜かない** | 空の封筒やカード単体を Johnny に見せると `CLUMSILY-HANDLED = True` となり、以後二度と信用されない |
| **封筒は「出航後 (`AT-SEA = True`)」まで Johnny に見せない** | 陸上で見せると `ROUGH-JUSTICE()` が発動し、クルー不足で遠征中止 (`FINISH()`) になる。船の寝台の下 (`UNDER-BUNK`) に隠すか、海上に出てから見せる |
| **紙類・露出電池を持って潜らない** | `V-DIVE` で `PASSBOOK`, `BOOK`, `NOTE`, `ENVELOPE`, `DIVING-BOOK` および剥き出しの電池が即座に水濡れ破損 (`RMUNGBIT`) する |

---

## 2. スコア・時間・所持金システム（確認済み）

### スコア (`RATING`, 最大 250 点)
- ステータス行は通常 **腕時計の時刻**（`SCORE` = 時、`MOVES` = 分）を表示する（腕時計を外すと `111:99` 表示）。実スコアは `score` コマンドで確認する。
- 主な固定イベント点: 第 1 会合完了 (+20)、第 2 会合完了 (+20)、第 3 会合資金提示 (+20)、Outfitters 商談成立 (+20)、出航 (+20)、海底/沈没船到達後の浮上 (+25)、財宝回収浮上 (+25)、Weasel 告発済で勝利 (+20) ＝ 計 170 点。残りは沈没船内の探索・ギミック点（`WRECK-1` 20 点、`WRECK-8` 10 点 / `WRECK-6` 25 点、ロープ切断 15 点、チェスト登り 10 点、チェスト結束 15 点、`GLASS-CASE` 25 点等）。

### 時刻と銀行・フェリー
- 開始時刻: **8:00 AM (`PRESENT-TIME = 480`)**。
- 営業時間 (`BUSINESS-HOURS?`): **9:00 AM (`540`) 〜 5:00 PM (`1020`)**。9:00 前に銀行や Outfitters へは入れない。
- 初期所持金: 手持ち (`POCKET-CHANGE`) **$20**、通帳残高 (`PASSBOOK-BALANCE`) **$603**（合計 $623）。
- 満潮（出航時刻）: **2:30 PM (`870`)**。装備は 2:00 PM (`840`) ごろ船に配送される。
- 出航後は翌朝 **5:45〜6:00 AM (`345 + RANDOM(15)`)** へスキップし、**12:00 PM (`720`)** までに潜水を始めないと `I-ENDIT` で殺される。

---

## 3. 2 つの沈没船シナリオ比較（確認済み）

| 項目 | シナリオ 1（沈没船 1） | シナリオ 2（沈没船 2） |
|---|---|---|
| Johnny が見せる品 (`SAMPLE-TREASURE`) | `GOLD-COIN` (`WRECK-FOUND = 1`) | `DINNER-PLATE` (`WRECK-FOUND = 2`) |
| 座標（緯度分 / 経度分） | **Latitude `40`, Longitude `45`** | **Latitude `25`, Longitude `25`** |
| 水深 (`OCEAN-BOTTOM`) | **400 feet**（200ft 超 → **YES**） | **150 feet**（200ft 以下 → **NO**） |
| 選ぶ船 (`SHIP-CHOSEN`) | **Salvager (*Mary Margaret*)** | **Trawler (*Night Wind*)** |
| Johnny への分担金 (`AMT-OWED`) | **$401〜$450** (`400 + RANDOM(50)`) | **$51〜$100** (`50 + RANDOM(50)`) |
| 潜水装備 | 深海潜水服 (`DEEP-SUIT`) + `AIR-HOSE` + 船上コンプレッサー (`MM-COMPRESSOR`) ON | SCUBA (`WET-SUIT`, `AIR-TANK`, `MASK`, `FLIPPERS` 着用) |
| 船内の固有ツール | `METAL-DETECTOR`（Storage Locker） | `DRILL`（Storage Locker） |
| 購入必須アイテム（Outfitters） | `FLASHLIGHT` ($24)（他に `SHARK-REPELLENT` $20 等は任意） | `FLASHLIGHT` ($24), `BATTERY` ($1), `TUBE` of putty ($15), `MAGNET` ($250) |
| 目標財宝 | `TREASURE-CHEST` (`WRECK-11`) | `STAMPS` 入りの `GLASS-CASE` (`WRECK-8` の `SAFE` 内) |

※ 座標 `(15, 50)`（水深 350ft）はハズレの空船（沈没船 3）、`(20, 25)` は島そのものの座標で指定すると Johnny に即死させられる。

---

## 4. 共通パート：開始〜出航までの手順

### 4.1 朝の準備と第 1 会合（08:00〜08:55）
1. `BEDROOM` で起床し、ドレッサーから `BOOK`（難破船の本）と `PASSBOOK` 等を回収する。
   - コマンド例: `get up` / `open dresser` / `take book and passbook` / `take watch`（着用確認）
2. 外に出て `The Shanty` へ移動する（`n` / `d` / `out` → `Wharf Road 1` から東へ `Wharf Road 5` → `s`）。
3. 椅子に座り (`sit on chair`)、Johnny・Pete・Weasel が揃うまで待つ (`z`)。
4. Johnny が話を切り出したら **`yes`** と答える（+20 点）。その後立ち上がり (`stand`) 外へ。

### 4.2 第 2 会合と銀行での引き出し（〜09:45）
1. 灯台前 (`WINDING-ROAD-1`、`Wharf Road 1` から西・南西方向) へ移動し、McGinty が近くにいないことを確認しつつ待機 (`z`)。
2. 3 人が揃うと Johnny が **`GOLD-COIN`**（シナリオ 1）か **`DINNER-PLATE`**（シナリオ 2）を見せる（+20 点）。
   - この時点で上記表に従い、どちらのシナリオか確定する。
3. 09:00 AM 以降になったら銀行 (`BANK`、`Shore Road 2` の北) へ行き、全額近い **$550〜$600** を引き出す。
   - コマンド: `withdraw $580`（`PASSBOOK` 所持必須）

### 4.3 第 3 会合（10:45 Point Lookout）
1. 10:45 ごろまでに `POINT-LOOKOUT`（`Ocean Road 3` の南東/上）へ行く。
   - ※ McGinty が `POINT-LOOKOUT` や `OCEAN-ROAD-3` にいる場合は離れるまで待つ。
2. Johnny が資金を尋ねたら、金または通帳を見せる (`show money to johnny` または `give $500 to johnny` 等、反応を見て提示、+20 点)。
3. Johnny が **「200 フィートより深いか？」** と尋ねる:
   - シナリオ 1 (`GOLD-COIN`) なら **`yes`** → *Mary Margaret* (`SALVAGER`) 選択。
   - シナリオ 2 (`DINNER-PLATE`) なら **`no`** → *Night Wind* (`TRAWLER`) 選択。

### 4.4 Outfitters での調達（McGinty 退店待ちが最重要）
1. `OUTFITTERS-HQ`（`Wharf Road 4` の南）へ入る。
2. **McGinty が店内にいる間は絶対に `buy` / `rent` を入力しないこと！** Johnny の指示通り `z`（`wait`）で McGinty が退店するのを待つ。
3. Johnny が店員と商談を完了し、`AMT-OWED` の金額を告げたら（+20 点）、店員に支払う:
   - `give money to salesman`（または `give $450 to salesman`）
4. 必要な装備を購入する:
   - **共通必須**: `buy flashlight` ($24)
   - **シナリオ 2 必須**: `buy battery` ($1), `buy tube` ($15), `buy magnet` ($250)
   - （注意: `SHARK-REPELLENT` を買った場合、**絶対に水上や気密室で開けないこと**。開けると毒ガスで即死）

### 4.5 出航と Weasel の証拠回収（〜14:30）
1. 14:00 ごろまでに該当する船（東が *Mary Margaret*、西が *Night Wind*）に乗船する。
2. Johnny に座標を伝える（+20 点は出航時）:
   - シナリオ 1: `johnny, latitude 40` / `johnny, longitude 45`
   - シナリオ 2: `johnny, latitude 25` / `johnny, longitude 25`
3. **（McGinty と Weasel が接触し `ENVELOPE` が発生した場合）**:
   - McGinty が留守の隙に `MCGINTY-HQ`（裏口 `BACK-ALLEY-2` の窓等）から `ENVELOPE` を入手する。**絶対に開封せず、`ID-CARD` を抜かない。**
   - 乗船後、自室の寝台の下 (`put envelope under bunk`) に隠しておき、**出航後（翌朝 `AT-SEA = True`）に取り出して `show envelope to johnny`** を実行する（`ROUGH-JUSTICE()` で Weasel が拘束され、`WEASEL-BLOWN = True` になる）。
4. 14:30 (`I-BOAT-TRIP`) に自動出航し、翌朝現場へ到着する。

---

## 5. 沈没船別パート（潜水〜勝利）

### 5.1 シナリオ 1: 沈没船 1（400ft / *Mary Margaret*）
1. **潜水準備（船上）**:
   - `FLASHLIGHT` を持ち、`PASSBOOK` や `BOOK` など紙類は船室に置いておく。
   - `wear deep suit`、`attach air hose to suit`（接続確認）、甲板/機関室で **`turn on compressor`**（`MM-COMPRESSOR` を ON にしないと潜水直後に窒息死！）。
   - `Aft Deck` 等から `dive`（`turn on flashlight` で視界確保）。
2. **沈没船 1 内部の攻略**:
   - `d` で 400ft の `WRECK-1` へ降下する。
   - `WRECK-5` へ行き `IRON-BAR` を入手 (`take iron bar`)。
   - `WRECK-7` にある倒れた寝台 (`FALLEN-BUNK`) を動かす:
     - `move bunks with iron bar` → **すぐ次ターンで** `put iron bar under bunks`（2 ターン放置すると `I-PLUMMET` でホースが潰れ即死）。
   - `WRECK-11` へ行き `TREASURE-CHEST` を押して `WRECK-12` → `WRECK-13` へ運ぶ:
     - ※ `WRECK-12` には巨大イカ (`SQUID`) が寝ており、**2 ターン留まると `I-SQUID` で即死** するため、`push chest south` で 1 ターン通過する。
   - `WRECK-13` で `climb on chest` → `u` で `WRECK-8` へ戻る（+10 点）。
   - あるいは `TREASURE-CHEST` に `SAFETY-LINE`（`WRECK-11` 外の `WEST-OF-WRECK-11` 等、ラインが届く位置で `tie line to chest`）を結ぶ（+15 点）。
3. **浮上**: `u` を繰り返して `DEPTH = 0` まで浮上。チェストが安全ロープに結ばれており、Weasel 問題が解決していれば勝利！

### 5.2 シナリオ 2: 沈没船 2（150ft / *Night Wind*）
1. **潜水準備（船上）**:
   - Storage Locker から `DRILL` を取り、`open drill` → `put battery in drill` → `close drill`（**閉じてから潜らないと電池が水没破損する！**）。
   - 買った `TUBE`（パテ）、`MAGNET`、`FLASHLIGHT` を持つ（紙類は船に置く）。
   - `wear wet suit` / `wear mask` / `wear flippers` / `take air tank`。
   - `Aft Deck` から `dive`（`turn on flashlight`）。
2. **沈没船 2 内部の攻略**:
   - `d` で 150ft の `WRECK-1` へ降下する。
   - **金庫の開封**: `WRECK-8` の `SAFE` をドリルで開ける:
     - `turn on drill` → `drill safe with drill`（`SAFE` が開き、`GLASS-CASE` が出現。**この瞬間 `I-CASE-LEAK` が起動し、10 ターン以内に処置しないと切手が水没する**）。
     - `take glass case`。
   - **気密室での修理（10 ターン以内）**:
     - `WRECK-5`（`AIRTIGHT-DOOR` が閉じており未浸水の部屋）へ移動する。
     - `drill case with drill`（未浸水の `WRECK-5` 内なので、ケース内の水が外へ抜ける！）。
     - `open tube` → `put putty on case`（または `plug case with putty`）で割れ目と穴を封印し、`I-CASE-LEAK` を停止する。
   - **機雷の無力化（必要に応じて `WRECK-11` 通過時）**:
     - `WRECK-11` の機雷には触らず、`MAGNET` を ON にして引き離し、離れた場所で `turn off magnet` すると安全に無力化される。
3. **浮上**: `GLASS-CASE`（未水没 `STAMPS` 入り）を持って `u` で `DEPTH = 0` まで浮上し、Weasel 問題が解決していれば勝利！
