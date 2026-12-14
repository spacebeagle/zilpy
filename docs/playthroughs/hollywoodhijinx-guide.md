# Hollywood Hijinx ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `hollywoodhijinx/`（Infocom *Hollywood Hijinx* の ZIL ソース）および ZilPy 生成コード `out/hollywoodhijinx/`。
本ガイドは生成コード（`verbs.py`, `parlor.py`, `first_floor.py`, `second_floor.py`, `bshelter.py`, `outside.py`, `elevator.py`, `hedgemaze.py`, `points.py`）の直接読解に基づいて作成しています。

---

## 1. ゲームの目的と勝利条件

1. 屋敷と敷地内に隠された **10 個の「お宝」** をすべて見つけて取得する（各 10 点、計 100 点）。
2. 10 個目のお宝を取った瞬間に、**欠けたペグ (`chipped peg` / `PEG-0`)** と **伯母ヒルデガルドからのメモ (`NOTE`)** が出現する（`BOKS-BIG-ONE`、`verbs.py:2692`）。
3. 屋敷の **動くクローゼット (`CLOSET`)** の奥の壁にある穴に `PEG-0` を差し込む（+10 点、`CLOSET-HOLE-PSEUDO`、`elevator.py:26`）。
4. 地下の **小道具庫 (`PROP-VAULT`)** に落とされた後、映画の小道具（`PROPS`）を拾って **いとこのハーマン (`HERMAN`) を 3 回殴り倒し**（`HERMAN-HITS == 3`）、すぐに **丸ノコを止める (`turn off saw`)** と伯母を救出して完全勝利（+20 点、`SAW-F`、`elevator.py:1165`）。

### 時間制限（確認済み）
- 午後 9:00 (`MOVES = 0`) から始まり、**720 ターン（午前 9:00、`I-SANDS-OF-TIME` が `MOVES == 719` で発火）** に達すると強制的にゲームオーバーになる。
- 10 個のお宝を居間に並べて 9 時まで待っても、メモの指示に従わなかったとして敗北する（`second_floor.py:846-856`）。
- 6:07 AM (`MOVES == 547`) に夜が明け、6:17 AM (`MOVES == 557`) に窓のある部屋が明るくなる（`I-SUNRISE`）。それまでは暗い部屋で `turn on flashlight` を使う（`FLASHLIGHT` は電池切れしない）。

---

## 2. 得点の内訳（確認済み、合計 150 点）

### お宝 10 個（各 10 点 = 100 点）

| # | お宝 | 初期位置 / 入手場所 | 主なギミック |
|---:|---|---|---|
| 1 | **stuffed penguin** (`PENGUIN`) | `CHIMNEY-3`（煙突最上部） | 暖炉のレンガを外し、総重量 38 以下で登る |
| 2 | **cheese grater** (`GRATER`) | `OUTSIDE-PARLOR` の `WALL-SAFE` | 3 体のロウソクの指の数 (`R3, L7, R5`) で解錠 |
| 3 | **parking meter** (`PARKING-METER`) | `FIRST-SECRET-ROOM`（床下北奥） | ピアノを北→南ニッチの柱除去→南へ 2 回押す |
| 4 | **Uncle Buddy's toupee** (`TOUPEE`) | `CELLAR`（初期は隠蔽） | 7 色のパンチカードを計算機に入れ `576-3190` へ電話 |
| 5 | **Maltese finch** (`FINCH`) | `UPSTAIRS-HALL-EAST` の `SACK` | 必ず `take sack` してから `open window`、その後 `open sack` |
| 6 | **Big Diamond Ring** (`RING`) | `GAME-ROOM` の `TOKYO` 模型 | 5 色ボタンでチワワを操作しドームを溶かす |
| 7 | **rubber stamp** (`RUBBER-STAMP`) | `HEART-OF-MAZE`（生垣迷路の中心） | 迷路中心でシャベルを使い穴を掘る |
| 8 | **fire hydrant** (`FIRE-HYDRANT`) | `ATTIC` の `TRUNK` | 水入りバケツの昇降機で屋根裏へ行きパネルを開く |
| 9 | **catcher's mask** (`MASK`) | `CANNON-EMPLACEMENT` の `COMPARTMENT` | 大砲の導火線に火を点けて車輪を退かす |
| 10 | **A Corpse Line** (`CORPSE-LINE`) | `BOMB-SHELTER` の `BS-SAFE` | ロウ塗りマッチで水中通路→シーソー射出→金庫 (`L4, R5, L7`) |

### イベント点（合計 50 点）

| 条件 | 点 | 確認箇所 |
|---|---:|---|
| 映写室でフィルム＋スライド映写機の焦点を合わせメッセージを投影する | 10 | `parlor.py:312` |
| スキーを履いて `TOP-LANDING` からビーチ階段を滑り降りる | 10 | `outside.py:1093` |
| クローゼットの穴に `PEG-0` を差し込む | 10 | `elevator.py:29` |
| 小道具庫でハーマンを倒して `turn off saw` で丸ノコを止める | 20 | `elevator.py:1167` |

---

## 3. 絶対に避けるべきソフトロック・即死一覧

| 行為 | 結果 | 対策 |
|---|---|---|
| 東京模型の **赤ボタン** を `DOG-LOC == 10` 以外で 1 回でも押す | **詰み**（火炎ブレスは計 3 回限定で、ドーム溶融に 3 回すべて必要） | 敵は白・黒ボタンだけで倒す |
| パーラーの **北ニッチの柱 (`ROUND-POST`)** を抜いてピアノを北へ傾ける | **詰み**（`FIRST-SECRET-ROOM` へ入れなくなり再傾斜も不可） | 必ずピアノを北へ押してから **南ニッチの柱 (`SQUARE-POST`)** を抜き、南へ 2 回押す |
| 2 階東廊下で **`take sack` せずに `open window`** する | **詰み**（フィンチが落下・破損し `VALUE = 0`、10 個達成不能） | 必ず `take sack` → `open window` → `open sack` |
| `CORPSE-LINE` を映写機に入れて再生する | **即死**（恐怖による心臓発作） | 絶対に映写しない |
| 崖の **ハッチ (`HATCH`)** を開けずに防空壕のシーソーで射出する | **即死**（鋼鉄ハッチに激突） | 先に `CLIFF` で `open hatch` しておく |
| クローゼットがいない階から縦穴へ入る / `SHAFT-BOTTOM` で `PEG-1` を作動させる | **即死**（墜落死 / 圧死） | クローゼットの位置を確認する |
| 小道具庫でハーマンを **3 回倒した後、さらに攻撃する** | **バッドエンド**（伯母も丸ノコで死亡） | 3 回当てて倒れたら即 `turn off saw` |
| 暖炉のレンガの穴 (`BRICK-HOLE`) やビーチ階段の隙間 (`GAP`) に小物を落とす | **アイテム永久消滅** | 重要アイテムを入れない |

---

## 4. 主要パズルの仕組みと解法

### 4.1 玄関の開錠 (`BUCK`)
- `SOUTH-JUNCTION` のバック・パレス像を **西 (`west`) → 東 (`east`) → 北 (`north`)** の順に回す（`turn buck west` 等）と、正面玄関の樫のドア (`OAK-DOOR`) の鍵が開く。

### 4.2 映写室とピアノ (`PROJECTION-BOOTH` / `PARLOR`)
- `PROJECTION-BOOTH` に初めて入った時、正解の曲 `SONG-NUMBER` (0–9) がランダムに決まる：
  `Yesterday`, `Greensleeves`, `Camelot`, `Stardust`, `Misty`, `People`, `Feelings`, `Tomorrow`, `Tonight`, `Oklahoma`。
- 手順：`take lens cap` → `turn on slide projector` → `focus slide projector` → `turn on film projector` → `look in window`（または `SCREENING-ROOM` で `examine screen`）。これで **+10 点** かつ曲名が判明する。
- `PARLOR` で `play <曲名>`（例：`play yesterday`）を実行すると床下の扉 (`CRAWL-SPACE-DOOR`) が開く。
- **ピアノ傾斜**: ピアノを `push piano north` → `open crawl space door` → `d` → `s` (`CRAWL-SPACE-SOUTH`) → `take dirty pillar` (`SQUARE-POST`) → `n` → `u` → `push piano south` → `push piano south`。これで床が南に傾き、北の隠し部屋 (`FIRST-SECRET-ROOM`) で **parking meter** を入手できる。

### 4.3 3 体のロウソクと壁金庫 (`OUTSIDE-PARLOR`)
- `LIVING-ROOM` のマントル上にある 3 体の像の指の数が金庫のダイヤル番号（赤＝右 3、白＝左 7、青＝右 5）。
- `OUTSIDE-PARLOR` で `pull portrait` すると `GREEN-CARD` が落ち、`WALL-SAFE` が現れる。
- `turn dial right to 3` → `turn dial left to 7` → `turn dial right to 5` → `open safe` で **cheese grater** を入手。

### 4.4 7 枚のパンチカードと電話 (`COMPUTER` / `V-PHONE`)
7 枚のカードを集めて `CELLAR` で `turn on computer` し、すべて `put <色> card in computer` で投入する：
1. `INDIGO-CARD`: `FIREPLACE` で `pull brick`
2. `GREEN-CARD`: `OUTSIDE-PARLOR` で `pull portrait`
3. `VIOLET-CARD`: `PARLOR` で `open piano`
4. `YELLOW-CARD`: `SCREENING-ROOM` の床
5. `ORANGE-CARD`: `PATIO` の地面
6. `RED-CARD`: `UPSTAIRS-BATHROOM` で `move mat` (`BATH-MAT`)
7. `BLUE-CARD`: `CELLAR` で `open closet door` → `s` (`SHAFT-BOTTOM`) に落ちている

7 枚投入後、`LIVING-ROOM` か `BEDROOM-1` の電話で `call 576-3190` を掛けると、**Uncle Buddy's toupee** が `CELLAR` の `HOPPER` に出現する。

### 4.5 東京模型 (`TOKYO` in `GAME-ROOM`)
ボタンの役割：**緑**＝東へ 1 歩前進 (`DOG-LOC` 1→10)、**黒**＝踏み潰し（戦車・トラック破壊）、**白**＝叩き落とし（飛行機破壊）、**青**＝指輪を掴む（`DOG-LOC == 7`）、**赤**＝火炎ブレス（**計 3 回限定、すべて `DOG-LOC == 10` まで温存**）。
1. 位置 1→2→3: `push green button` を繰り返す。戦車 (`tank`) と並んだら `push black button` を 2 回（50% で 1 回でビルに蹴り飛ばすこともあり、戦車が全滅するまで押す）。
2. 位置 3→4→5: 飛行機 (`plane`) と並んだら `push white button` を 2 回。
3. 位置 6→7: 公園東端 (`DOG-LOC == 7`) に着いたら、**先に `push black button` でトラックを踏み潰し（ロケットも自滅する）**、次に **`push blue button` で指輪を掴ませる**。
4. 位置 8→9→10: `push green button` で東端 (`DOG-LOC == 10`) まで進み、**`push red button` を 3 回** 押してプラスチックドームに穴を開ける。
5. `take ring` で **Big Diamond Ring** を入手。

### 4.6 生垣迷路 (`HEDGE-MAZE`)
`WEST-GARDEN` で `SHOVEL` を拾い、`NORTH-GARDEN` → `N` (`ENTRANCE-TO-MAZE`) → `N` (`HM_ROOM = 439`)。
`439` から `HEART-OF-MAZE` 手前 (`388`) への最短経路（52 手、すべて交差点まで自動直進）：
> `W, N, W, N, W, S, W, W, N, W, S, E, S, E, N, E, S, W, N, W, S, W, N, W, S, W, N, E, N, E, N, E, E, N, E, S, E, E, S, E, N, E, N, E, S, W, S, W, S, E, N, W`

続いて `S` で `HEART-OF-MAZE` に入り、`dig with shovel` で **rubber stamp** を掘り出す。帰りは `N` で `388` に戻り、上記 52 手を逆順（`E, S, W, N, E, N, E, N, ...`）で `439` に戻ってから `S` で脱出する。

### 4.7 クローゼット昇降機と屋根裏 (`CLOSET` / `CLOSET-TOP` / `ATTIC`)
1. 地下の `CLOSET`（または 1 階 `FOYER`）で `CLOSET` に入り、`BUCKET` を拾う（`FOYER` の時は `PEG-2` が 1 階、`CELLAR` が `PEG-1`、`UPSTAIRS-HALL-MIDDLE` が `PEG-3`）。
2. 屋外の `NORTH-GARDEN` の池 (`POND`) 等で `fill bucket with water`（水量 26、`I-DRIP` 開始）。
3. 1 階 `FOYER` にクローゼットがある状態で `CLOSET` に入り、`hang bucket on third peg`（`PEG-3` が重みで下がる）。
4. クローゼットを出て `UPSTAIRS-HALL-MIDDLE` へ上がり、`open closet door` → `s` で **`CLOSET-TOP`（クローゼットの屋根の上）** に乗る。
5. `wait` を繰り返して水量が 10 未満になるのを待つと、`PEG-3` が跳ね上がりクローゼットが 2 階へ上昇、屋根の上に乗ったプレイヤーは **`ATTIC`（屋根裏）** へ到達する。
6. `ATTIC` で `open panel`（床の梯子が降り、`TRUNK` の鍵も開く）→ `open trunk` → **fire hydrant** を入手。また 2 階廊下の `turn newel`（ロジャー・コーマン像）を回すと階段の滑り台ギミックが解除される。

### 4.8 大砲・ビーチ階段・水中通路・防空壕 (`OUTSIDE` / `BOMB-SHELTER`)
1. `LIVING-ROOM` でロウソクに火を点け、**赤いマッチと緑のマッチの両方にロウを塗っておく**（`pour red wax on red match`、`pour red wax on green match`）。ロウソクはすぐ吹き消す。
2. `CANNON-EMPLACEMENT` で `light match` → `light fuse with match` で大砲を発射し、露出した `COMPARTMENT` を開けて **catcher's mask** を入手。
3. 隣の `CLIFF` へ行き、**必ず `open hatch` しておく**。
4. 1 階 `CLOSET` から `SKIS` を取り、`TOP-LANDING` で `wear skis` → `d` で階段の隙間を飛び越える（**+10 点**）。`remove skis` で脱ぐ。
5. `BEACH` → `W` (`INLET`) → `S` (`ON-POOL-1`) → `E` (`BOAT-DOCK`) に置ける荷物を調整し（重要：ロウ塗りマッチと懐中電灯のみ推奨）、`ON-POOL-1` から `d` → `d` → `w` → `u` → `u` (`ON-POOL-2`) → `n` (`LEDGE`) → `n` (`TUNNEL`) → `u` (`BOMB-SHELTER`) と一気に泳ぎ切る（息は 6 ターン制限）。
6. `BOMB-SHELTER` で：`push down right end` → `stand on right end` → `light match` → `burn rope with match` → `wait`（2 ターン）で金庫が左端に落下し、**開いたハッチから `CLIFF` へ射出される**。
7. `CLIFF` で `take ladder` → `put ladder in hole` → `d` で再び `BOMB-SHELTER` へ降り、`turn dial left to 4` → `turn dial right to 5` → `turn dial left to 7` → `open safe` で **A Corpse Line** を入手し、`u` で `CLIFF` へ戻る。

### 4.9 最終決戦 (`PROP-VAULT`)
10 個目のお宝を取ると、`PEG-0` と `NOTE` が出現する。
1. `CLOSET` に入り、`put chipped peg in hole`（**+10 点**）。所持品は（身に着けた `RING`, `TOUPEE`, `MASK` 以外）すべて落下し、`PROP-VAULT` へ滑り落ちる。
2. ハーマン (`HERMAN`) が小道具を拾って攻撃してくるが、ダメージは受けない。落ちている小道具を `take <prop>` → `hit herman with <prop>` を **3 回** 繰り返す（小道具は 1 回ごとに壊れるので別のものを拾う。4 回目は絶対に殴らない！）。
3. 3 回目でハーマンが気絶したら（`HERMAN-DOWN = True`）、次の 1 ターン以内に **`turn off saw`** を入力する（**+20 点**、計 **150/150 点** で完全クリア！）。

---

## 5. 最短攻略ルート概要（ステップ・バイ・ステップ）

1. **玄関突破**: `turn buck west` → `turn buck east` → `turn buck north` → `n` → `open door` → `n` (`FOYER`)。
2. **1 階探索**:
   - `CLOSET` で `SKIS` と `BUCKET` を確認。
   - `LIVING-ROOM`: 懐中電灯点灯。マントルの赤ロウソクに火を点け、赤・緑マッチにロウを塗り、ロウソクを消す。
   - `FIREPLACE`: `pull brick` → `INDIGO-CARD` 入手。荷物を置いて `u`×3 → **#1 penguin** → `d`×3 → `out`。
   - `DINING-ROOM` / `KITCHEN`: `MATCHBOX` と `HORIZONTAL-MAP` 確認。
   - `OUTSIDE-PARLOR`: `pull portrait` → `GREEN-CARD` → `turn dial right to 3` / `left to 7` / `right to 5` → `open safe` → **#2 grater**。
3. **パーラー＆映写室**:
   - `PARLOR`: `open piano` → `VIOLET-CARD`。
   - `GAME-ROOM` → `SHORT-HALL` → `SCREENING-ROOM` (`YELLOW-CARD`) → `PROJECTION-BOOTH` で映写機＋スライド映写機＋焦点合わせ（**+10 点**）で曲名確認。
   - `PARLOR` へ戻り `play <曲名>`。`push piano north` → `open crawl space door` → `d` → `s` → `take dirty pillar` → `n` → `u` → `push piano south`×2 → `d` → `n` → **#3 parking meter**。
4. **地下計算機＆電話**:
   - `PATIO` (`ORANGE-CARD`)、`CELLAR` 縦穴底 (`BLUE-CARD`)、2 階浴室マット下 (`RED-CARD`) を回収。
   - `UPSTAIRS-HALL-EAST`: `take sack` → `open window` → `open sack` → **#4 finch**。ついでに `UPSTAIRS-HALL-MIDDLE` で `turn newel`。
   - `CELLAR`: `turn on computer` → 7 枚すべて挿入 → `LIVING-ROOM` で `call 576-3190` → `CELLAR` の `HOPPER` から **#5 toupee**。
5. **屋根裏昇降機**:
   - 屋外の池でバケツに水を汲み、1 階 `FOYER` の `CLOSET` で `hang bucket on third peg`。2 階から `CLOSET-TOP` に乗り `wait` して `ATTIC` へ。`open panel` → `open trunk` → **#6 fire hydrant**。
6. **東京模型＆生垣迷路**:
   - `GAME-ROOM`: 緑/黒/白/青/赤の順で（赤は 10 マス目まで温存）**#7 ring**。
   - `WEST-GARDEN` で `SHOVEL` を取り、迷路 52 手＋`S` → `dig with shovel` → **#8 rubber stamp** → 逆順で脱出。
7. **大砲・スキー・防空壕**:
   - `CANNON-EMPLACEMENT` で導火線点火 → **#9 mask**。`CLIFF` で `open hatch`。
   - `TOP-LANDING` で `wear skis` → `d`（**+10 点**）。
   - 水中通路をロウ塗りマッチ持参で突破し、`BOMB-SHELTER` で `push down right end` → `stand on right end` → `light match` → `burn rope with match` → `wait` で `CLIFF` へ射出。梯子を穴に掛けて降り、金庫 `L4-R5-L7` → **#10 corpse line**（`PEG-0` と `NOTE` 出現）。
8. **クライマックス**:
   - `CLOSET` に戻り `put chipped peg in hole`（**+10 点**）→ 小道具庫で小道具を拾ってハーマンを 3 回殴り、`turn off saw`（**+20 点**、合計 **150/150 点**）。
