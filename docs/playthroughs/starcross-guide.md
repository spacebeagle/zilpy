# Starcross ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `starcross/`（Infocom STARCROSS の ZIL ソース）と、それを ZilPy で変換した `out/starcross/starcross.py`（Python 版、`out/starcross` ディレクトリで `python starcross.py` として実行）。

- 「確認済み」= `dungeon.zil` / `actions.zil` / `emerg.zil` / `verbs.zil` の該当ルーチンを読んで確かめた内容
- **ネタバレ注意:** 全 12 本のクリスタルロッド入手手順、ソフトロック回避、400/400 点クリア手順を記載しています。

---

## 1. ゲームの目的と勝利条件（確認済み）

1. 探査船 Starcross から未知の巨大人工物（Artifact）へ接舷し、内部へ侵入する。
2. 船内各地に散らばる **クリスタルロッド（全 12 本）** と各種アイテムを回収し、空気枯渇の危機（`I-BAD-AIR`）を修復する。
3. 円筒内部の無重力軸を渡って **Control Bubble** へ到達し、6 本のロッド（`CLEAR`・`BROWN`・`PINK`・`GREEN`・`BLUE`・`VIOLET`）で操縦系統を起動する。
4. 地球（`Earth`）への安全な周回軌道（楕円または円軌道）を設定して実行ボタンを押すと **`WON-FLAG` が立ち、400/400 点でクリア**（`WIN-GAME`、`actions.zil:4141`）。

### 絶対に守るべきこと（確認済み）

| 事項 | 理由 |
|---|---|
| **一度も死なない** | 死亡のたびに `SCORE-UPD -10`（400 点満点不能）。また **4 回目の死亡 (`DEATHS == 4`) でゲーム強制終了**。こまめに `save` すること |
| **噴射・接舷時は必ずシートベルトを着用** | 航法噴射 (`I-BURN`) と触手接舷 (`TENTACLE-APPEARS`) の両方で、シートベルト未着用だと即死する |
| **Ray Gun (`ZAP-GUN`) を撃つ前に中身を確認** | 銃身内に `silver rod` が入っている。抜かずに撃つと **暴発で `silver rod` が永久消滅** する。また弾数は **3 発** しかない |
| **環境コンピュータは電源を OFF にしてから `card` を挿す** | `SWITCH_ON?` が真のまま `SLOT` に `card` を挿すと 2 ターン後に焼損 (`I-MELTDOWN`) し **永久クリア不能** |
| **酸素修復は「2 番目 (`second red slot`)」** | `Repair Room` の 1 番目 (メタン)・3 番目 (アンモニア) に `red rod` を挿すと毒ガス (`I-POISON-AIR`) で詰む |
| **緑宇宙船へは転送ディスクを片方外に残して行く** | `violet rod` を出現させた後は `Green Three` へ戻ると即死 (`GREEN-THREE-FCN`)。転送ディスクで脱出する |

---

## 2. 得点の内訳（確認済み、合計 400 点）

| 項目 | 獲得源 | 点数 |
|---|---|---:|
| **場所到達 (2 箇所)** | `RED-DOCK` 到達 (25) + `CONTROL-BUBBLE-ROOM` 到達 (25) | 50 |
| **クリスタルロッド (12 本)** | 各 25 点 (`BLACK`, `YELLOW`, `PINK`, `CLEAR`, `BROWN`, `BLUE`, `GREEN`, `VIOLET`, `RED`, `GOLD`, `SILVER`, `WHITE`) | 300 |
| **操縦盤起動 (`CONTROL-SCORE`)** | `Control Bubble` で有効な軌道を設定し `blue spot` (`EXECUTE-BUTTON`) を押す | 25 |
| **地球帰還 (`WIN-GAME`)** | `TARGET == 4` (Earth) かつ `COURSE-SHAPE == 3` または `4` で実行 | 25 |
| **合計 (`SCORE-MAX`)** | | **400** |

ランク: `WON-FLAG`=Galactic Overlord / 361+=Cluster Admiral / 321+=System Captain / 241+=Planetary Commodore / 161+=Lieutenant / 81+=Ensign / 41+=Space Cadet / 0〜40=Beginner。

---

## 3. 基本システムと注意点（確認済み）

### 宇宙船と座標入力
- 毎回ランダムで 8 種類の未知質量（`UM08`, `UM12`, `UM24`, `UM28`, `UM31`, `UM52`, `UM70`, `UM91`）から 1 つが選ばれる。
- Bridge の `blue button` を押して `chart` を出し、`read chart` で現在の `UMxx` の `(R, THETA, PHI)` を確認する。
- `computer, r <値>` / `computer, theta <値>` / `computer, phi <値>` を入力後、`computer, yes` で承認する。

### 空気汚染タイマー (`I-BAD-AIR`)
- 接舷 (`TENTACLE-APPEARS`) から `75 + RANDOM(50)` ターン後に開始し、40 ターンごとに `AIR-COUNT` が 1→4 へ悪化する。
- `AIR-COUNT == 4` になると宇宙服を着ていても館内死亡する。早めに `Repair Room` で `red rod` を `second red slot` に挿して `I-FRESH-AIR` に切り替えること。

### メンテナンスマウス (`I-MOUSE`) とゴミ箱
- 接舷後からメンテナンスマウスが廊下を巡回し、**床に落ちているアイテムを片っ端から拾って `Garage` の `trash bin` に捨てる**。
- 大切な道具やロッドを床に放置しないこと（`metal basket` = `ROD-RACK` にロッドをまとめて入れると安全かつ所持数制限を圧迫しない）。
- `zap mouse` で破壊すると復旧しないため注意。

### 宇宙服・命綱・金属カゴ (`ROD-RACK`)
- `Yellow Lock` にある `metal basket` (`ROD-RACK`) には **何本でもロッドを収納可能**（入れると次の穴が開き、同時に `SCORE-OBJ` で 25 点が入る）。
- `Yellow Dock Edge` へ行くには `space suit` 着用＋`safety line` を `space suit` と `safety hook` の両方に結ぶ (`tie line to suit`, `tie line to hook`) 必要がある。
- **重要**: `Village` でイタチ酋長に `space suit` を渡す前に、`Yellow Dock Edge`（`pink rod` 回収）と宇宙空間の移動をすべて済ませておくこと。

### 転送ディスク (`red disk` / `blue disk`)
- `FF-Room` にある赤・青の 2 枚のディスクは、別々の部屋（床）に置いて片方に乗る (`stand on red disk`) と、もう片方のディスクの位置へ瞬時にワープできる。
- **禁忌**: ディスク同士を重ねる (`put red disk on blue disk`) と **両方爆発して永久消滅** する。また片方がフォースフィールド内にある状態で乗ると **即死** する。

### 無重力軸の移動 (`JATO` / `BOMBS-AWAY`)
- `Base of Tree` からは宇宙服を脱いで登る。`On Drive Bubble` 〜 `On Control Bubble` 間（4 区間: `On Drive Bubble` → `Axis 1` → `Axis 2` → `Axis 3` → `On Control Bubble`）は歩けない。
- `throw <不要品> at drive bubble`（反作用で前方へ移動）または `fire ray gun at drive bubble`（`JATO`）で前進できる。帰りは `control bubble` に向けて投げる／撃つ。

---

## 4. 全 12 本のクリスタルロッド入手一覧（確認済み）

| # | ロッド | 入手場所 | 入手方法と注意点 |
|---|---|---|---|
| 1 | `black rod` | `Red Dock` | レリーフを調べ、`push fourth bump`（または `push bump 4`）→ 出現した小突起を `push tiny bump`（**他を押すと永久消失**） |
| 2 | `yellow rod` | `Sphere Ship` | `Living Quarters` で取った `tape library` を `Spider` に渡す (`give tape library to spider`) |
| 3 | `pink rod` | `Yellow Dock Edge` | 宇宙服着用＋命綱をスーツとフックに結び `W` へ。`scorched alien` から `take pink rod` |
| 4 | `clear rod` | `Observatory` | `Cargo Room` で `smoked glass` を拾い、`look in projector with smoked glass`（または `black rod`）で可視化して取る（**素眼で覗くと即死**） |
| 5 | `red rod` | `Nest Cage` | `SIZE > 5` の物（例: `ray gun`）を `nest` に投げて壊し、15 ターン以内に `smashed nest` から `take red rod`（**`zap nest` は厳禁**） |
| 6 | `silver rod` | `Weapons Deck` | `ray gun` を拾い、`look in ray gun` で銃身から取り出す（**抜かずに撃つと消滅**） |
| 7 | `green rod` | `Garage` | `search trash bin` を何度か繰り返す（25%→50%→75%→100% で出現） |
| 8 | `blue rod` | `FF-Room` | `set dial to 4` にして `fire ray gun at globe`（**ダイヤル 1 で撃つと消滅**） |
| 9 | `gold rod` | `Computer Room` | `Repair Room` で `card` を拾い、`Computer Room` で **`turn off switch`** → `put card in slot` → `turn on switch` |
| 10 | `brown rod` | `Village` | `Yellow Dock Edge` 等を済ませた後、宇宙服を脱いで `give suit to chief` → `point at brown rod` |
| 11 | `violet rod` | `Throne Room` | 酋長を `follow chief` で追い `Green Three` → 緑宇宙船へ。骸骨に **1 回だけ** 触れる (`touch skeleton`)。帰還は **転送ディスク** を使う |
| 12 | `white rod` | `Drive Bubble` | 宇宙服を脱いで巨木を登り、`silver rod` を `silver slot` に挿して中へ。`take white rod` → `put white rod in white slot` |

---

## 5. 推奨クリア手順（ステップバイステップ）

### Phase 1: 発進と接舷
1. `Living Quarters`（開始地点）: `stand up` → `take tape library` → `E` (`Bridge`)。
2. `Bridge`: `push blue button` → `read chart`（`R`, `THETA`, `PHI` を確認）→ `computer, r <R>` / `computer, theta <THETA>` / `computer, phi <PHI>` → `computer, yes`。
3. `sit on couch` → `fasten seat belt` → `wait` を繰り返し、噴射 (`I-BURN`) と 5 回の接近描写後に触手で接舷 (`TENTACLE-APPEARS`) するまで待つ。
4. `unfasten belt` → `stand up` → `W` (`Living Quarters`) → `E` → `E` (`Storage`) で `take space suit` / `take safety line` → `W` → `S` (Airlock) へ（※Inner Door を開けて入る）。
5. `wear space suit` → `close inner door` → `open outer door` → `out` (`Red Dock`, **+25 点**)。

### Phase 2: 外殻・ドック周辺の攻略
6. `Red Dock`: `push bump 4` → `push tiny bump` → `take black rod` (**+25 点**)。
7. `open red outer door` → `in` (`Red Lock`) → `close red outer door` → `open red inner door` → `in` (`Red Three`)。
8. 周辺探索（順序は柔軟。`Yellow Lock` で `take metal basket` してロッドを収納すると便利）:
   - **Blue Dock / Sphere Ship**: `Blue Three` → `Blue Lock` (外気遮断手順) → `Blue Dock` → `S` → `S` (`Sphere Ship`) → `give tape library to spider` → `take yellow rod` (**+25 点**)。戻って `Blue Three` へ。
   - **Yellow Dock Edge**: `Yellow Three` → `Yellow Lock` → `Yellow Dock` → `tie line to suit` → `tie line to hook` → `W` (`Yellow Dock Edge`) → `take pink rod` (**+25 点**) → `E` → `untie line` → `Yellow Three` へ戻る。
   - **Green Spaceship (`smoked glass` のみ先行回収も可、または Phase 3 後)**: 後述の Phase 3 で `Violet Rod` と同時に行うのが効率的。ただし `Observatory` 用に `black rod` がそのまま使える（`look in projector with black rod` でも OK！）。
   - **Observatory**: `Blue One-Two` → `W` (`Observatory`) → `look in projector with black rod` → `take clear rod` (**+25 点**)。
   - **Weapons Deck & FF-Room**: `Blue-34` → `W` (`Weapons Deck`) → `take ray gun` → `look in ray gun` (`silver rod` **+25 点**)。次に `Yellow Four-Five` → `E` (`FF-Room`) → `set dial to 4` → `fire ray gun at globe` → `take blue rod` (**+25 点**)。`take red disk` / `take blue disk`。
   - **Garage**: `Blue-Red-Four` → `S` (`Garage`) → `search trash bin` を繰り返し `take green rod` (**+25 点**)。
   - **Zoo (Nest Cage)**: `Blue-Red-Two` → `N` (`Zoo`) → `E` (`Nest Cage`) → `throw ray gun at nest` → `take red rod` (**+25 点**) → `take ray gun`。

### Phase 3: 空気修復・環境コンピュータ・イタチ族・緑宇宙船
9. **Repair Room & 空気修復**:
   - `Blue Three` → `U` (`Grassland`) → `S` (`Scrub`) → `open metal door` → `D` (`Repair Room`)。
   - `take card` → `put red rod in second red slot`（**空気汚染解除**）。（任意: `put yellow rod in yellow slot` で Yellow Hall 点灯）。
10. **Computer Room (`gold rod`)**:
   - `Green-Yellow-One` → `S` (`Computer Room`)。
   - `turn off switch` → `open panel` → `put card in slot` → `turn on switch` → `take gold rod` (**+25 点**)。**電源は ON のままにしておく！**
11. **安全地帯に転送ディスクを片方置く**:
   - 例えば `Red Three`（または `Blue Three`）の床に `drop red disk` を置く（※マウスに拾われないよう直前に置くか、すぐ戻る）。
12. **Village & 緑宇宙船 (`brown rod` / `violet rod`)**:
   - `Village NW Edge` → `E` (`Village`) で酋長出現を待つ。
   - `take off space suit` → `give space suit to chief` → `point at brown rod` → `take brown rod` (**+25 点**)。
   - 酋長が迷路に入ったら `follow chief` を繰り返し、`Green Three` へ案内させる（**迷路内で物を落とさない**）。
   - `Green Three` → `D` (`Green Lock`) → `D` (`Green Dock`) → `W` (`Umbilical`) → `W` (`Cargo Room`) → `N` (`Throne Room`)。
   - `drop blue disk` → `touch skeleton`（**1 回だけ**）→ `take violet rod` (**+25 点**)。
   - **`stand on blue disk`** で外の `red disk` へワープ脱出！（`Green Three` へ歩いて戻ると即死）。

### Phase 4: Drive Bubble → Control Bubble → クリア
13. **Drive Bubble (`white rod`)**:
   - `Blue Three` → `U` (`Grassland`) → `S` → `S` → `S` (`Base of Tree`)。
   - （宇宙服は持っていない／脱いでいる状態で）`U` → `U` (`Treetop`) → `put silver rod in silver slot` → `open hatch` → `in` (`Drive Bubble`)。
   - `take white rod` (**+25 点**) → `put white rod in white slot`。（**`black slot` に `black rod` を入れないこと！**）
14. **無重力軸の横断 → Control Bubble**:
   - `open hatch` → `out` (`Drive Bubble Entrance`) → `U` (`On Drive Bubble`)。
   - `throw <不要品> at drive bubble`（例: `smoked glass`, `junk spacesuit`, `red disk`, `blue disk` 等）または `fire ray gun at drive bubble` を **4 回** 実行し、`Axis 1` → `Axis 2` → `Axis 3` → `On Control Bubble` へ到達。
   - `D` (`Control Bubble Entrance`) → `put gold rod in gold slot` → `open hatch` → `in` (`Control Bubble`, **+25 点**)。
15. **軌道設定と勝利 (`WIN-GAME`)**:
   - `put clear rod in clear slot`
   - `put brown rod in brown slot` / `put pink rod in pink slot` / `put green rod in green slot` / `put blue rod in blue slot` / `put violet rod in violet slot`
   - `push large pink square`（`VIEW-STATUS = 1`: inner solar system）
   - `push brown spot` × 4（`Earth`）
   - `push violet spot` × 3（または × 4：`ellipse` または `circle`）
   - `push green spot` × 1（`slowly`）
   - `push blue spot`（`EXECUTE-BUTTON`）→ **+25 点 + 25 点 = 400/400 点、Galactic Overlord でクリア！**
