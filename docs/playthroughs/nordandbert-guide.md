# Nord and Bert Couldn't Make Head or Tail of It 攻略ガイド（LLM プレイ用リファレンス）

対象: `nordandbert/`（Infocom ZIL ソース、エントリー `j3.zil`）と、それを ZilPy で変換した `out/nordandbert/j3.py`（Python 版）。

本ガイドは生成コード (`out/nordandbert/*.py`) および内蔵ヒント (`invis.py`) の全数検証に基づいて作成しています。

---

## 1. ゲームの目的と勝利条件（確認済み）

1. ハブ地点 **Beginning (`STARTING-ROOM`)** から 7 つの短編章に入り、各章をクリアして **7 つの称号 (`RANKBIT`)** を獲得する。
2. Beginning で `meet mayor` を実行し、7 章すべての `RANKBIT` が揃っていると最終章 **Meet the Mayor (`EIGHT`)** に進む（未取得章がある場合、その章の称号名を答えることでも `RANKBIT` を獲得可能）。
3. 最終章で市長 Jimmy "Fat Baby" Kazooli の政治的問題をすべて解決し、`give decree to mayor` で条例に署名させる (`WON_GAME = True`)。
4. 最後に `rest on my laurels`（または `sit on laurels`）を実行するとエンディング (`FINISH()`) となり勝利。

### 絶対に守るべきこと（確認済み）

| 事項 | 理由 |
|---|---|
| **`COMEDY` のマッチ (`match`) を無駄に燃やさない** | `light match` 後 **4 ターン** (`I-MATCH`) で灰になり `REMOVE(MATCH)` される。`put match in bob's shoe` の前に燃え尽きると `COMEDY` の 10/10 点が不可能になり**永久ソフトロック** |
| **こまめに `save`** | `I-CLIENT`、`I-FROST`、`I-PAN`、`I-DEVICES` など数ターン猶予の即死タイマーがある |
| **動詞なし名詞句を活用する** | 言葉遊びによる物体変換は `head louse`、`pretty girl`、`mousse` のように**動詞なし**で入力する（`V-NO-VERB` → `TRANS-PRINT`） |
| **`HAZING` と `AISLE` では複数目的語を使わない** | `ALL` / `EVERYTHING` 以外の複数指定（`take A and B` 等）は `PREGNANT()` で拒否される |

---

## 2. 全 8 章の一覧と構成（確認済み）

| # | 章 (モジュール) | 突入コマンド | 満点 | 終了条件 | 獲得称号 (Rank) |
|---|---|---|---:|---|---|
| 1 | Shake a Tower (`hazing`) | `tower` | 26 | Shining Door 解錠（早期終了可） | **Kinkering Cong** |
| 2 | The Manor of Speaking (`dueling`) | `manor` | 7 | `revolve attic`（早期終了可） | **Honored Guest** |
| 3 | The Shopping Bizarre (`aisle`) | `bizarre` | 22 | セール品 `buy`（早期終了可） | **Super Saver** |
| 4 | Jack of All Traits (`north`) | `jack` | 11 | 人魚救出（早期終了可） | **Jackster** |
| 5 | Buy the Farm (`farm`) | `farm` | 19 | **19/19 満点必須** | **Sodbuster** |
| 6 | Eat Your Words (`restaurant`) | `words` | 31 | `gore ox`（早期終了可） | **Satisfied Customer** |
| 7 | Playing the Part (`comedy`) | `part` | 10 | **10/10 満点必須** | **King of Comedy** |
| 8 | Meet the Mayor (`eight`) | `meet mayor` | 14 | 署名後 `sit on laurels` | **Key to the City** |

- 章の途中でも Beginning に戻りたい場合は `beginning` と入力する（ただしタイマー進行中の緊急時は戻れない場合がある）。

---

## 3. 即死・時間制限・要注意ポイント（確認済み）

| 章 | 危険箇所 | 条件・猶予 | 対策 |
|---|---|---|---|
| 共通 | 自害 | `kill me` / `mung me` で即死 | 入力しない |
| `HAZING` | 雲の上 (`CLOUD-ROOM`) | 巨人に `lead house` のままにする／戻すと落下死 | まず帽子を脱いで巨人に渡し、その後に `lead house` |
| `HAZING` | 巨人 / Client (`I-CLIENT`) | `STALK-ROOM` で 4〜5 ターン、`CLOUD-ROOM` で 7 ターン以内に解決しないと死亡 | 事前に `bed sheets` / `crushing blow` 等を準備する |
| `JOAT` | 吹雪 (`I-FROST`) | 5 ターンで凍死・雪崩死 | `wear sleeves` を着用し、`jack frost` などの手順を素早く進める |
| `RESTAURANT` | フライパン (`I-PAN`) | 6 ターン以内に `jump into fire` しないと焼死 | すぐ `jump into fire` へ移行 |
| `RESTAURANT` | コック (`I-DEVICES`) | 5 ターン以内にコックを止めないとミンチ死 | 研いだ斧で `gore ox` を実行 |
| `DUELING` | `DOLDRUMS` 部屋 | 同じ単語を 2 回使うと拒否 (`DOLDRUMS-WORD?`)。30 語使うと `ID-ROOM` に強制送還 | 毎回違う単語で行動するか、最初から `old bottle` / `clock` 手順を進める |

---

## 4. 章別ステップ・バイ・ステップ攻略（コード検証済み）

### 第 1 章: Shake a Tower (`hazing`) — 目標: Shining Door 解錠
Clearing から開始。スプーナリズム（語頭音交換）で物体を変換する。
1. `head louse`（`house` → `head louse`）
2. `pretty girl`（`gritty pearl` → `pretty girl`）
3. `dine on the shore`（`shine on the door` → 浜辺へ移動、少女が `pan of keys` を持つ）
4. `can of peas` → `open can` → `take shiny key`
5. `take off your shoes`（靴を脱いで泳ぐ準備）
6. `give peas to rocks` → `red fox`（`rocks` → `fed rocks` → `red fox`）
7. `dear old queen` / `loving shepherd` / `hair-raising experience` / `read between the lines`（砂文字解読）
8. `pull rabbit out of hat` / `riddle while foam burns` / `well-oiled bicycle`
9. `make small talk with elf` → `old self`
10. `bean stalk` → `clean giant` → `square meal` → `give square meal to girl` → `crushing blow`
11. 豆の木を登る前後に帽子 (`hat`) を用意し、雲の上 (`CLOUD-ROOM`) で巨人に帽子を渡してから `lead house` で落とす。脱出は `bed sheets` → `tie sheets together` → `climb down sheets`（縫い付けられたら `show myself to another seat`、巨人は `take blow` → `hit giant with blow`）。
12. `gritty pearl` に戻し、`make small talk with elf` を済ませ、`ride bike to clearing` → `unlock door with shiny key` でクリア（`I-END-SCENE` 発火）。

### 第 2 章: The Manor of Speaking (`dueling`) — 目標: `revolve attic`
1. Pharmacy（薬局）で `old bottle` を見つける。
2. Interior Decorated (`ID-ROOM`) で `put old bottle on mantel` → 返事に `yes` → 見返りを聞かれたら `louis xiv chair`。
3. 館内で `clock` と `box` を見つけ、`wind clock` → `put clock in box` → `close box` → `go to kremlin`。
4. 椅子 (`louis xiv chair`) を使って高い所の金庫に届き、`unlock safe with clock key` で中から `revolution` を入手。
5. `ATTIC` に行き、`revolve attic` を実行するとクリア。

### 第 3 章: The Shopping Bizarre (`aisle`) — 目標: セール品を買う
同音異義語（ホモニム）で商品を変換して買う。
1. `mousse`（moose → mousse）、`pie`（22/7 → pie）。
2. Meets Aisle (`LET-ROOM`) で `steak` とミント (`mints`) を確保し、`give mints to vampire` → `kill vampire with steak`。
3. `bratwurst`（少女）、British Aisle で `pudding section`。
4. `aunts`（ants → aunts）→ `give worst brat to aunts`。
5. `flower`（flour → flower）→ `cent`（scent → cent）で通貨を入手。
6. `bear claws`、`stationery`、`knock down quarts`、`lox` → `remove lox`。
7. `jam`（jamb → jam）、`tax`（tacks → tax）、`sale`（sail → sale）、`muscles`（mussels → muscles）。
8. Cellar (`ILL-ROOM` 下) で `seller` を出現させ、`put <item> on sale` → `buy <item>`（`cent` と `tax` を所持）でクリア。

### 第 4 章: Jack of All Traits (`north` / `JOAT`) — 目標: 人魚を救出
1. `heat griddle` → `mix batter`（ホットケーキ）。
2. `pull tail`、`wear sleeves`（防寒着）。
3. 吹雪の部屋で `jack frost`、`turn crank`、`turn on switch`（凍結池）。
4. 人魚の部屋で `turn faucet`（お湯で温める）→ 温まったら `pull plug` → `examine mermaid` → `pull out blade` → `cut fishing line` でクリア（`MERMAID-LEAVES`）。

### 第 5 章: Buy the Farm (`farm`) — **19/19 満点必須**
全 19 個の慣用句をすべて実行する必要がある。
1. `teach old dog new tricks`
2. `find needle in haystack` → `turn sow's ear into silk purse`
3. `make mountain out of molehill`
4. `take stone from dog` → `kill two birds with one stone`
5. `hammer swords into plowshares`
6. `examine horse` → `look gift horse in mouth` → `lead horse to water` → `make him drink` → `put cart before horse` → `ride cart to market`
7. `upset applecart`
8. `pick a peck of pickled peppers`
9. 財布からペニーを取り、`buy a pig in a poke` → `take bag` → 納屋 (`BARN`) で `let cat out of bag`
10. `pin tail on donkey`
11. 犬がミルクをこぼした後、`don't cry over spilt milk`
12. `put my nose to grindstone`
13. `hit broad side of barn`
14. `sow my wild oats`

### 第 6 章: Eat Your Words (`restaurant`) — 目標: `gore ox`
1. `look at waitress with jaundiced eye` / `give waitress evil eye`
2. `vent my spleen upon waitress` / `look at tablecloth` / `give waitress short shrift`
3. `turn tables on waitress` / `take umbrage with waitress` / `swallow my pride`
4. `eat pie` / `eat crow` → `get down to nitty-gritty` / `turn other cheek`
5. `pull wool over her eyes` → `get her dander up` → `knock chip off her shoulder`
6. `break cookie` → `shake salt shaker` → `take advice with grain of salt`
7. `give waitress her comeuppance` / `read waitress riot act` / `give waitress her just desserts`
8. `break off branch` → `offer olive branch to waitress` / `rake waitress over coals`
9. `wave white flag` / `hit ceiling` / `call waitress onto carpet`
10. `wipe up blood with cape` → `wave red cape`
11. Kitchen で `get cook's goat` → `cook his goose` → 缶のラベルを読んで `make laughing stock out of cook`
12. `jump from frying pan into fire` → `leave cook to his own devices`
13. `sharpen ax` → `gore ox` でクリア。

### 第 7 章: Playing the Part (`comedy`) — **10/10 満点必須**
1. ノックノックギャグ（計 3 回発生）：`who's there` → 相手が名乗ったら `<名前> who`（最初は `bob`、途中 `gorilla` と `dwayne`）。
2. `give bob a lobotomy`（ナイフ使用）。
3. `blow up bottle` → Bob がキッチンに行ったら `put bottle under seat cushion`。
4. `wear gloves` → `pick up wire` → `shake hands with bob`。
5. Bob がスープのハエについて言ったら `the backstroke`。
6. `wear lamp shade`。
7. **注意（4 ターン制限）**: Bob が戻ったら `light match` → すぐ `put match in bob's shoe`（燃え尽きると詰み）。
8. Bob を `sponge` と呼ぶ（Bob がいなくなる展開まで含め 10/10 でクリア）。

### 第 8 章（最終章）: Meet the Mayor (`eight`) — **14/14 満点で勝利**
1. 屋外 (`SQUARE`) で切り株の角笛に対し `possession is nine tenths of the law`（または `take possession of horn`）で入手。
2. `take beer under false pretenses`（条例の下からビールを取る）。
3. 屋敷 (`LOBBY`) の大きな瓶 (`jar`) に `a door` → 開いたクローゼットに対し `search closet with fine-tooth comb` → 中の骸骨 (`skeleton`) を `give skeleton the deep six`。
4. 浴室 (`BATHROOM`) でアヒルに `lame duck`（市長 Jimmy Kazooli に戻る）→ `throw out baby with bathwater`（市長が `LOBBY` に移動）。
5. 市長の前で `toot your own horn`（自分の角笛を吹く）。
6. 屋外 (`SQUARE`) に戻り `wash dirty linen in public`。
7. 変装 (`disguise`) の中に `blessing` を隠す（`put blessing in disguise`）→ 市長に `bless mayor`（または `give blessing to mayor`）。
8. `give decree to mayor` → 市長が署名して `WON_GAME = True`。
9. 最後に月桂樹 (`laurel`) に対して `rest on my laurels`（または `sit on laurels`）を実行 → エンディング（勝利、`FINISH()`）。
