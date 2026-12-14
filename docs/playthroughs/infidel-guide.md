# Infidel ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `infidel/`（Infocom *INFIDEL* の ZIL ソース）と、それを ZilPy で変換した `out/infidel/infidel.py`（Python 版、`out/infidel` ディレクトリで `python infidel.py` として実行）。

- 「確認済み」= `infidel/*.zil` および生成コード `out/infidel/*.py` の該当ルーチンを読んで確かめた内容
- 「推奨手順」= 上記の事実から組んだ 400/400 点満点ルート

---

## 1. ゲームの目的と勝利条件

1. エジプト砂漠のキャンプから失われたピラミッドを発見し、内部の 4 つの封印と古代の罠を突破する。
2. 4 つの女神の宝石を集めて `ANNEX` の石板 (`SLAB`) を開き、`DEAD-BOOK`（死者の書）と `SPATULA` を入手する。
3. 太陽の船 (`BARGE`) のマスト (`BEAM`) と地下神殿の金銀の聖杯 (`GOLD-CUP`, `SILVER-CUP`) を使い、`TREASURY` の天秤から `SCARAB` を奪取する。
4. `BURIAL-CHAMBER` の石棺 (`SARCOPH-COVER`) の窪みに `SCARAB` と `DEAD-BOOK` を置き、4 女神像を正しい順序 (`NEITH -> SELKIS -> ISIS -> NEPHTHYS`) に回転させる。
5. 石棺の蓋を開ける (`open cover`) と **400/400 点でエンディング（`ENDING`）** となる。

### 絶対に守るべきこと（確認済み）

| 事項 | 理由 |
|---|---|
| **水筒の水を飲み切らない・砂を詰めない** | `TREASURY` の天秤は左右の皿に**重さ 8** の物体が必要。`GOLD-CUP` は単体で重さ 8 だが、`SILVER-CUP` は重さ 5 しかないため、水筒の `WATER`（重さ 3）を注いで 8 にする必要がある。また `CANTEEN` に砂を詰めると水が消滅する |
| **`DEAD-BOOK` は必ず `SPATULA` で開く** | 素手で `open book` するとページが粉々に崩れ、`CRUMBLED-BOOK`（**-20 点**）に変化してヒントも読めなくなる |
| **無限砂漠 (`ENDLESS-DESERT`) で 20 歩迷わない** | `DESERT-HACK == 20` で `ROB-HIM-BLIND` が発動し、**所持品がすべて永久消滅**する |
| **油を塗ってから松明に火を点ける** | 油なし (`not OILED-TORCH`) で松明を点けると 1 ターンで燃え尽きて消える (`I-TORCH`)。油は 5 回分 (`OIL-LEFT = 100`, 1 回 20 消費) あり、1 回で 175 ターン燃焼する |
| **扉・天井の支えにした `BEAM` を抜くタイミングに注意** | `ANNEX-DOOR` や `NORTH-ANTE-DOOR` が開いている間に `BEAM` を抜くと、即座に岩が落ちて通路が**永久封鎖**される。`ANNEX` は用が済んだ後に抜いてよいが、`NORTH-ANTECHAMBER` では `BEAM` を絶対に抜かない |
| **毒針の指輪 (`RING`) を嵌めない・針 (`NEEDLE`) に触らない** | 嵌めるか触れると `I-RING-KILL` が起動し 8 ターン後に毒死。舐める (`taste needle`) と即死する |

---

## 2. 得点の内訳（確認済み、合計 400 点）

### アイテム初取得点 (`VALUE` → `SCORE-OBJ`, 合計 85 点)

| アイテム | 場所 | 点数 | 備考 |
|---|---|---:|---|
| `BEAM` (wooden beam) | `BARGE-CENTER` / `BELOW-MAST` | 15 | くさび (`SHIM`) を抜いて引き上げる |
| `GOLD-CUP` (golden chalice) | `GCUP-ROOM` | 15 | 地下神殿西側 |
| `SILVER-CUP` (silver chalice) | `SCUP-ROOM` | 15 | 地下神殿東側 |
| `SCARAB` (scarab) | `TREASURY` (`MID-DISC`) | 10 | 天秤を 8:8 に釣り合わせて取る |
| `DEAD-BOOK` (ancient book) | `ANNEX` (`SLAB` 内) | 10 | 素手で開くと `CRUMBLED-BOOK` (-20 点) になる |
| `NEPHTH-JEWEL` (diamond cluster) | `ROOM-OF-NEPHTHYS` | 5 | NW 廊下の奥 |
| `SELKIS-JEWEL` (ruby cluster) | `ROOM-OF-SELKIS` | 5 | NE 廊下の奥 |
| `ISIS-JEWEL` (emerald cluster) | `ROOM-OF-ISIS` | 5 | SW 廊下の奥 |
| `NEITH-JEWEL` (opal cluster) | `ROOM-OF-NEITH` | 5 | SE 廊下の奥 |
| **小計** | | **85** | |

### イベント・部屋到達点（合計 315 点）

| 条件 | ルーチン | 点数 |
|---|---|---:|
| テントのトランクの南京錠 (`LOCK`) を破壊する | `LOCK-FCN` | 5 |
| `EX8` で砂を 6 回掘りピラミッドを露出させる | `V-DIG` | 25 |
| `STONE-KEY` を `ROCK-LOCK` に入れてピラミッドを開放する | `STONE-KEY-FCN` | 20 |
| `LANDING-ZERO` (Circular Room) に初めて入る | `CIRCULAR-ROOM-FCN` | 30 |
| 4 女神の部屋 (`ROOM-OF-NEPHTHYS` 等) に初めて入る | `SCORE-RMS` | 25 × 4 = 100 |
| `SOUTH-CENTER` のパネルから `1 -> 3 -> 5` の順でレンガを抜く | `TAKE-BRICK-FCN` | 25 |
| `STAIRS-BOTTOM` の漆喰 (`PLASTER1`) を砕く | `PLASTER1-FCN` | 10 |
| `WEST-END-OF-PASSAGE` の漆喰 (`PLASTER`) を砕く | `PLASTER-FCN` | 25 |
| `NORTH-ANTE-DOOR` (Burial Chamber の扉) を開く | `NORTH-ANTE-DOOR-FCN` | 40 |
| 4 女神像を正しい順 (`NEITH -> SELKIS -> ISIS -> NEPHTHYS`) に回して固定する | `I-RESET-STATUES` | 35 |
| **小計** | | **315** |

合計: 85 + 315 = **400 点** (`SCORE-MAX = 400`)。

ランク: `>390` = master adventurer / `>320` = very good adventurer / `>200` = fairly good looter / `>100` = poor professor / `<=100` = fumbling beginner。

---

## 3. 基本システムとサバイバル（確認済み）

### 渇き・空腹・熱中症
- **屋外の渇き (`I-GINANDTONIC`)**: 砂漠やキャンプを歩くと `THIRST` が増加（移動 +15、行動 +3、掘削 +4）。`THIRST > 400` で脱水死。ナイル川 (`RIVER-BANK`) で水を飲めば `THIRST = 0` にリセットされるため、キャンプ中は水筒を温存しナイル川で飲む。
- **ピラミッド内の渇き (`I-PYRAMID-DRINK`)**: ピラミッド内で `FOOD`（干し肉）を食べると起動し、25 ターンで熱中症死する。食料を食べるなら**ピラミッド突入前（屋外）**に食べるか、飲水余裕のある序盤に済ませるのが安全。
- **空腹 (`I-GROWL`)**: 70 ターン超で警告、140 ターン超で餓死。`FOOD` を食べると完全に無効化される。

### 松明とマッチ
- **マッチ (`MATCHES`)**: 合計 20 本。1 本点火すると 3 ターンで燃え尽きる (`I-MATCH-OUT`)。松明に火を移す用途にのみ使う。
- **松明 (`TORCH`)**: `CHAMBER-OF-RA` の祭壇にある。`OIL-JAR` を開け、`pour liquid on torch` してから `light torch with match` する。1 回の給油で 175 ターン（150 で警告、162 で暗くなり、175 で消灯）。

### 太陽の船 (`BARGE`) での火気厳禁
- `BARGE-CENTER`〜`BELOW-MAST` の船内では、点火したマッチや松明を落とすと `BURN-THE-BARGE` により**船ごと焼死**する。

---

## 4. 主要パズルの仕組み（確認済み）

### 4.1 砂漠の発掘座標 (`EX8`)
- キャンプ東の 3×3 砂漠グリッドのうち、正解は南東寄りの **`EX8`**（北緯 24°11'3"・東経 32°12'43"）。
- 正解以外の砂漠マスは `RANDOMIZE-HOLES` で初期深さが 1〜2 に設定されており、深さ 6 に達すると生き埋め即死する。`EX8` だけは深さ 6 でピラミッドの頂上と `ROCK-LOCK`（四角い穴）が出現する。

### 4.2 円形の間 (`LANDING-ZERO`) の巨大像と 4 つの石扉
- 4 本の廊下 (`A-PRIME`: NW, `B-PRIME`: NE, `D-PRIME`: SW, `E-PRIME`: SE) の奥にある石扉は、**対角の廊下**と天秤で連動している (`STATUE-OPPOSITE?`)。
- 扉を開くには対角の廊下の総重量 (`WEIGHT`) が **300 超** である必要がある。
- `HUGE-STATUE` の初期重量は `281 + HEAD(20) = 301` だが、最初に押すと `HEAD` が折れて落下するため本体は `281` になる。よって、**像を対角廊下へ押し込んだうえで、折れた `HEAD` (20) も同じ廊下に置く** (`281 + 20 = 301 > 300`) ことで対角の扉が開く。

### 4.3 太陽の船の梁 (`BEAM`)
- `BELOW-MAST` で `SHIM` を抜いたあと、**持ち物をすべて床に置いて両手を空けた状態 (`CCOUNT(WINNER) == 0`)** で `raise beam` すると、上の甲板 (`BARGE-CENTER`) に引き抜ける。
- `BEAM` の 4 つの用途:
  1. `WEST-END-OF-PASSAGE`: 窪み (`NICHES`) に架け (`put beam in niches`)、その上に立って (`stand on beam`) 漆喰を砕き、穴を越えて `MID-ANTECHAMBER` へ渡る。
  2. `SOUTH-ANTECHAMBER`: 入口 (`DOORWAY` / `ANNEX-DOOR`) に挟んで (`put beam across doorway`)、`ANNEX-DOOR` の圧死トラップを防ぐ。
  3. `NORTH-ANTECHAMBER`: 入口の鴨居 (`T-LINTEL` / `DOORWAY`) の下に立てて (`put beam under doorway`)、`N-ANTE-SEAL` 破壊時の 3 トンの落石を支える。

### 4.4 `ANNEX` の石板 (`SLAB`) と 4 つの宝石
- 4 つの穴の配置対応:
  - `HOLE-1` (first / NW) ← `NEPHTH-JEWEL` (diamond cluster)
  - `HOLE-2` (second / NE) ← `SELKIS-JEWEL` (ruby cluster)
  - `HOLE-3` (third / SW) ← `ISIS-JEWEL` (emerald cluster)
  - `HOLE-4` (fourth / SE) ← `NEITH-JEWEL` (opal cluster)
- 4 つすべてを対応する穴に入れると `open slab` で開き、`DEAD-BOOK` と `SPATULA` を取れる。

### 4.5 キューブ迷路のレンガパネル (`PUNCH-PANEL`)
- `SOUTH-CENTER` のパネルには 1〜9 の点記号が刻まれたレンガが並んでいる。
- 正しい順序は **1 (`BRICK-ONE`) → 3 (`BRICK-THREE`) → 5 (`BRICK-FIVE`)**（`take first brick`, `take third brick`, `take fifth brick`）。

### 4.6 宝物庫 (`TREASURY`) の天秤とスカラベ
- 中央の皿 (`MID-DISC`) の `SCARAB` は重さ 8。左右の皿にそれぞれ**重さ 8** を載せてから `take scarab` する。
  - 左の皿: `GOLD-CUP`（重さ 8）
  - 右の皿: `WATER`（重さ 3）を入れた `SILVER-CUP`（重さ 5）＝ 合計 8

### 4.7 玄室 (`BURIAL-CHAMBER`) の最終封印
- `SARCOPH-COVER` の小さい窪み (`S-AREA`) に `SCARAB`、大きい窪み (`L-AREA`) に `DEAD-BOOK` を置く。
- 4 女神像を **`NEITH` → `SELKIS` → `ISIS` → `NEPHTHYS`** の順に回し (`turn <女神名>`)、1 ターン待つ (`wait`) と封印が解除される。その後 `open cover` でエンディング。

---

## 5. 最短・安全 400 点クリア ウォークスルー（推奨手順）

> **注**: `wait` などで 7 ターン目を迎えるとパラシュートの木箱 (`CRATE`) が落下します（屋外にいればその場に、テント内ならキャンプ内のランダムな場所に落ちます）。以下は常に屋外で 7 ターン目を迎えつつ効率よく回収するルートです。

### Phase 1: キャンプの物資回収とピラミッド発掘
```text
get out of cot
s
w
get water
(RIVER-BANK で川に到達。あとで水筒を満タンにするため一度南の TENT2 側へ)
e
se
s
s
in
take note
take knapsack
wear knapsack
open knapsack
take rope
take canteen
open canteen
out
nw
w
in
take pick axe
take shovel
out
n
w
drink water from river
fill canteen with water
e
se
take matches
take wrapper
take rock
n
in
hit lock with pick axe
take broken lock
open trunk
take map
take food
take slip
eat food
unfold map
take stone cube
s
e
se
se
```
*(このあたりで 7 ターンを超え、飛行機から `CRATE` が落下する。屋外にいればその場に落ちるので `open crate` → `take black box` → `press button` で座標確認可能。現在地が `EX8` なら北緯 24°11'3"・東経 32°12'43" が表示される。`P2` から `e` → `se` → `se` で `EX8` に着く)*

```text
dig sand with shovel
dig sand with shovel
dig sand with shovel
dig sand with shovel
dig sand with shovel
dig sand with shovel
put stone cube in opening
enter pyramid
```

### Phase 2: ラーの間と太陽の船・地下神殿（梁と金銀の聖杯）
```text
open jar
pour liquid on torch
light match
light torch with match
take torch
take jar
climb down south stairs
s
ne
nw
u
e
d
w
take shim
drop all
raise beam
take all
e
u
w
take beam
w
read scroll
e
d
w
n
e
n
n
n
n
w
s
take golden chalice
n
e
e
s
take silver chalice
pour water in silver chalice
n
w
s
s
s
se
s
w
u
s
sw
n
u
```
*(最後の `u` で `LANDING-TWO` から `CHAMBER-OF-RA` へ戻る。`ALTAR` の近くに戻る前に松明の火が暗くなっていたら `pour liquid on torch` で給油する)*

### Phase 3: 円形の間（4 女神の宝石回収）
```text
tie rope to altar
put rope in north stairs
climb down rope
push statue
take head
push statue se
drop head
nw
nw
nw
take diamond cluster
se
se
se
take head
push statue nw
push statue nw
drop head
se
se
se
take opal cluster
nw
nw
nw
take head
push statue se
push statue ne
drop head
sw
sw
sw
take emerald cluster
ne
ne
ne
take head
push statue sw
push statue sw
drop head
ne
ne
ne
take ruby cluster
sw
sw
u
```

### Phase 4: キューブ迷路・漆喰通路・Annex（死者の書とヘラ）
```text
climb down east stairs
w
s
take first brick
take third brick
take fifth brick
e
n
w
break plaster with pick axe
w
w
w
put beam in niches
stand on beam
break plaster with pick axe
open inner door
w
take beam
s
put beam across doorway
open annex door
w
put diamond cluster in first hole
put ruby cluster in second hole
put emerald cluster in third hole
put opal cluster in fourth hole
open slab
take ancient book
take spatula
open book with spatula
read page
```

### Phase 5: 宝物庫の天秤と玄室の最終封印（400/400 点）
```text
e
take beam
n
n
put beam under doorway
break seal with pick axe
open burial door
n
e
put golden chalice on left disc
put silver chalice on right disc
take scarab
w
put scarab in smaller recess
put ancient book in larger recess
turn neith statue
turn selkis statue
turn isis statue
turn nephthys statue
wait
score
open cover
```

`score` で **400 / 400 点 (`master adventurer`)** を確認し、`open cover` でエンディングを迎えます。
