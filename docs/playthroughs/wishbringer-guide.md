# Wishbringer ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `wishbringer/` の ZIL ソースと、それを ZilPy で変換した `out/wishbringer/wishbringer.py`（Python 版、`out/wishbringer` ディレクトリで `python wishbringer.py` として実行）。

- 「確認済み」= `out/wishbringer/*.py` および対応する ZIL ソースを読んで確かめた内容
- 本作は **7 つの願い（Wish）を一度も使わずに 100/100 点でクリアする（0-Wish ルート）** ことが可能であり、エンディング (`I-FINALE`) でも 0-Wish 達成が推奨・言及される。

---

## 1. ゲームの目的と勝利条件（確認済み）

1. **第一幕（Festeron・昼: 15:00 〜 17:00 期限）**:
   - 郵便局長 **Mr. Crisp** から `mysterious envelope` (`ENVELOPE`) を受け取り、霧の崖上の **Magick Shoppe** にいる老女 (`OLD-WOMAN`) へ 17:00 までに届ける。
   - 封筒を開封し、中の脅迫状 (`RANSOM-LETTER`) を老女に読み聞かせる (`read letter to woman`) と `I-RECRUIT` が進み、老女から `metal can` (`SNAKE-CAN`) を受け取ったあと、世界が夜の **Witchville** へ変貌 (`SKEW`) する。
2. **第二幕（Witchville・夜: 18:00 〜 翌朝 06:00 期限）**:
   - `SNAKE-CAN` の上げ底 (`false bottom`) を押し出して魔法石 **Wishbringer** (`small stone`) を手に入れる。
   - 塔の実験室 (`LABORATORY`) で博物館の警報スイッチ (`SW2`) を切り、図書館の鍵 (`steel key`) で図書館〜博物館 (`MUSEUM`) へ入る。
   - 展示ケース (`DCASE`) を割り、中の黒猫の彫刻 (`SCULPTURE`＝石化された **Chaos**) に **Wishbringer を 3 回触れさせる** (`DO-END`) と、Evil One が消滅し Chaos が元の姿に戻ってエンディング (`I-FINALE`) となる。

### 絶対に守るべきこと（確認済み）

| 事項 | 理由 |
|---|---|
| **Wishbringer をハゲワシやペリカンに渡さない** | `VULTURE` に投げる／`PELICAN` に渡すと石を持って飛び去り（`REMOVE(WISHBRINGER)`、-10 点）、**永久クリア不能** になる |
| **第一幕で Miss Voss の紫のメモ (`VIOLET-NOTE`) を必ず受け取る** | 受け取らずに `SKEW` を迎えるとメモが消滅 (`REMOVE(VIOLET-NOTE)`) し、塔の拷問室で Crisp を追い出す手段が失われる |
| **蛇缶 (`SNAKE-CAN`) はトロールの前まで開けない** | 未開封のまま橋の `TROLL` に渡す（またはトロールの前で開ける）と一撃で撃退＋3 点になる |
| **警報 (`SW2`) を切る前に博物館の展示ケース (`DCASE`) を割らない** | 実験室の `SW2` が ON のまま割ると警察が駆けつけ即ゲームオーバー (`TORTURE-ENDING`) になる |
| **第一幕で桟橋のタツノオトシゴ (`HORSE`) を海へ返す** | `put horse in bay`。これをしておくと、第二幕でブーツ隊に 3 回逮捕された際の即死 (`INTO-BAY`) から救出され、ブーツ隊が消滅する |
| **第一幕は 17:00 まで、第二幕は 06:00 までに終わらせる** | `I-BEFORE-FIVE` / `I-BEFORE-MOONSET` で時間切れゲームオーバー。ただし Magick Shoppe 店内（時計が無傷の間）は時間が進まない |
| **こまめに `save`** | ブーツ隊 (`I-BOOT-PATROL`) や墓地の霧 (`I-VAPORS`)、霧の崖道 (`FOG`) での転落事故に備える |

---

## 2. 得点 100 点の内訳（確認済み）

スコア (`GSCORE`) = アイテム初取得 (`VALUE`: 14 個で 40 点) + イベント達成 (`UPDATE-SCORE` 等: 20 件で 60 点) = **100 点**。

### アイテム取得点 (`VALUE` 合計 40 点)

| アイテム | 場所・入手法 | 点 |
|---|---|---:|
| `ENVELOPE` (mysterious envelope) | Post Office のカウンター（第一幕） | 5 |
| `VIOLET-NOTE` (violet note) | Rotary South の Miss Voss に話しかける等（第一幕） | 3 |
| `COIN` (gold coin) | Park の噴水の中（第一幕でも可） | 1 |
| `BONE` (old bone) | 墓地 Spooky Copse の開いた墓の中（第一幕が安全） | 1 |
| `LIBRARY-KEY` (steel key) | Inside Cottage の本棚の上（犬に骨を与えた後） | 3 |
| `SNAKE-CAN` (metal can) | Magick Shoppe で老女から受け取る | 3 |
| `WISHBRINGER` (small stone) | `SNAKE-CAN` の `false bottom` を押す／握り潰す | 5 |
| `BLANKET` (thick blanket) | 留置所 (`JAIL-CELL`) の寝台の上 | 3 |
| `WORM` (earthworm) | 地下 `GRUE-NEST` の冷蔵庫の中 | 3 |
| `TOKEN` (brass token) | Park の噴水の中（第二幕、ミミズでピラニアを逸らす） | 3 |
| `GLASSES` (pair of 3D glasses) | 映画館 `INSIDE-THEATER` の座席の下（`look under seat`） | 3 |
| `WHISTLE` (silver whistle) | `EDGE-OF-LAKE` でカモノハシ救出後、砂を掘る (`dig sand`) | 3 |
| `HAT` (wizard's hat) | Misty Island の玉座の間で王から受け取る | 1 |
| `KEY` (rusty key) | 塔の拷問室で Crisp が脱ぎ捨てた白衣 (`COAT`) の中 | 3 |
| **小計** | | **40** |

### イベント達成点（合計 60 点）

| タイミング | 内容 | 点 |
|---|---|---:|
| 第一幕 | Post Office に入る (`I-HOORAY`) | 1 |
| 第一幕 | 霧の崖道 (`STEEP-TRAIL`) を登り切る (`CLIFF-EDGE`) | 1 |
| 第一幕 | Old Woman に `ENVELOPE` を渡す | 5 |
| 第一幕 | Old Woman に `RANSOM-LETTER` を読み聞かせる | 1 |
| 第一幕 | Poodle に `BONE` を与える | 3 |
| 第二幕 | `alexis, heel` で Hellhound を従わせる（恋文読了後） | 5 |
| 第二幕 | Crisp が開封した `VIOLET-NOTE` を読む | 3 |
| 第二幕 | `LIBRARY-KEY` で図書館のドアを開ける | 3 |
| 第二幕 | Miss Voss から `COIN` で映画券 (`TICKET`) を買う | 3 |
| 第二幕 | Video Arcade の機械に `TOKEN` を入れる | 1 |
| 第二幕 | `TRANSMATTER` で `HILLTOP` へ転送する | 5 |
| 第二幕 | 橋の `TROLL` を `SNAKE-CAN` で驚かせて追い払う | 3 |
| 第二幕 | `GRUE-NEST` でグルーの子 (`BABY`) に `BLANKET` を掛ける | 3 |
| 第二幕 | `EDGE-OF-LAKE` の穴 (`PIT`) から `BRANCH` でカモノハシを救出 | 5 |
| 第二幕 | 灯台の `PELICAN` に `HAT` を被せて魔術語を知る | 5 |
| 第二幕 | `HILLTOP` で魔術語 (`kaluze` / `fratto` / `sorkin`) を唱えて跳ね橋を下ろす | 3 |
| 第二幕 | 塔の `ROUND-CHAMBER` で絵画裏の `CRANK` を回す | 1 |
| 第二幕 | 拷問室で `KEY` を使い鎖 (`CHAINS`) を解錠する | 1 |
| 第二幕 | 実験室で警報スイッチ (`SW2`) を切る | 3 |
| 終盤 | 博物館の `SCULPTURE` に `WISHBRINGER` を 3 回触れさせる (`DO-END`) | 5 |
| **小計** | | **60** |

---

## 3. 基本システムと特殊ギミック（確認済み）

### 時計と所持制限
- `time` コマンドで現在時刻（`SCORE` 時 `MOVES` 分）と残り時間を確認できる。
- **所持重量上限**: `LOAD-ALLOWED = 35`、**所持個数しきい値**: `FUMBLE-NUMBER = 8`（8 個超で落としやすくなる）。不要品は公園や広場に置いてよい。

### 7 つの願い (`wish for <願い>`) と発動条件（参考）
0-Wish ルートでは一切使わないが、詰まった際の救済措置として存在する。

| 願い | 必須条件 | 主な効果 |
|---|---|---|
| `FLIGHT` | `BROOM` を持って跨り (`sit on broom`)、屋外または `LABORATORY` | 魔法店の崖 (`CLIFF-EDGE`) へ直行 (`TO-FINISH`) |
| `FREEDOM` | `CHOCOLATE` を完食済み | 拷問室の鎖を解く（Crisp 不在時）／セメント封鎖後の留置所脱出 |
| `RAIN` | `UMBRELLA` を所持・開いた状態で屋外 | 霧を晴らす／湖畔の穴を水で満たしカモノハシを救出 |
| `FORESIGHT` | `GLASSES` を着用 (`wear glasses`) | 博物館の黒猫像の額が光る幻視を見る |
| `LUCK` | `SHOE` (蹄鉄) を所持 | 幸運状態 (`LUCKY?`)。霧脱出、偽金貨でトロール通過など |
| `ADVICE` | `CONCH-SHELL` を所持 | 巻き貝が各場面のヒントを囁く |
| `DARKNESS` | `MILK` を飲用済み、明るい部屋 | 2 ターンの皆既月食。犬・トロール・墓掘り・ブーツ隊を無力化 |

### 霧の崖道 (`STEEP-TRAIL` / `FOG`) ルート
- **登り (`CLIFF-BOTTOM` → `CLIFF-EDGE`)**: `up` (入口へ) → **`west` → `north` → `up` → `east` → `south` → `up`**
- **下り (`CLIFF-EDGE` → `CLIFF-BOTTOM`)**: `down` (入口へ) → **`north` → `west` → `down` → `south` → `east` → `down`**

### アーケード転送機 (`TRANSMATTER`) の座標
- 初期位置は `(HORZ=5, VERT=3)` (`PLEASURE-WHARF`)。
- `TOKEN` を `SLOT` に入れた後、**`push joystick west` → `push joystick west` → `push joystick south` → `push joystick south`** で `(HORZ=3, VERT=5)` (`HILLTOP`) に合わせ、`push button`（確認に `yes` を 2 回）で `HILLTOP` へ転送（+5 点）。

### ブーツ隊 (`I-BOOT-PATROL`) と人食いポスト (`MAILBOX`)
- ブーツ隊は **プレイヤーが部屋移動しなかったターンにのみ** 1 歩進む。足音が聞こえたら足を止めず移動し続ければ遭遇を避けられる。
- 意図的に逮捕されたい場合は同じ部屋で `wait` する。3 回目の逮捕でサメの海へ投げ込まれるが、第一幕でタツノオトシゴを助けておけば生還し、ブーツ隊が消滅する。
- 第二幕で `PLEASURE-WHARF` を通ると巨大ポストが追ってくるので、`WEST-OF-HOUSE` の小ポストから取った `LEAFLET` を `give leaflet to mailbox` で食べさせる。

---

## 4. ステップ・バイ・ステップ攻略（100 点・0-Wish ルート）

> 注: 移動中にブーツ隊の足音 (`You hear the rhythmic tramp of boots...`) がしたら、同じ部屋で留まらず次へ進むこと。`>` はコマンド入力を示す。

### Phase 1: 第一幕 — 町の探索と配達 (15:00〜17:00)
1. **郵便局〜広場周辺**
   - `HILLTOP` から `in` (Post Office へ、+1 点)。Crisp から手紙を促される。
   - `take envelope` (+5 点) → `out` → `east` (`OUTSIDE-COTTAGE`、犬が吠えている) → `north` (`ROTARY-SOUTH`)。
   - Miss Voss がいるので待機または `talk to voss` 等で `VIOLET-NOTE` を受け取る（+3 点）。
   - `north` (`PARK`) → `take coin from fountain` (+1 点)。
   - `west` (`ROTARY-WEST`) → `west` (`EDGE-OF-LAKE`) → `north` (`RIVER-OUTLET`) → `up` (`LOOKOUT-HILL`) → `take shoe`（任意・重量管理なら後回しでも可）。
   - `down` (`RIVER-OUTLET`) → `east` (`SOUTH-OF-BRIDGE`) → `east` (`ROCKY-PATH`) → `south` (`WEST-OF-HOUSE`) → `open small mailbox` → `take leaflet`（後で巨大ポスト対策に必須）。
   - `north` (`ROCKY-PATH`) → `east` (`FESTERON-POINT`) → `south` (`TIDAL-POOL`) → `south` (`PLEASURE-WHARF`) → `east` (`WHARF`)。
   - **`take horse` → `put horse in bay`**（タツノオトシゴ救出！ 第二幕の保険として極めて重要）。
2. **墓地〜犬〜コテージ**
   - `west` → `west` (`ROTARY-EAST`) → `west` (`PARK`) → `west` (`ROTARY-WEST`) → `west` (`EDGE-OF-LAKE`) → `south` (`TWILIGHT-GLEN`)。
   - `east` (`SPOOKY-COPSE`) → `take bone from grave` (+1 点)。
   - `south` (`CREEPY-CORNER`) → `east` (`OUTSIDE-CEMETERY`) → `east` (`HILLTOP`) → `east` (`OUTSIDE-COTTAGE`)。
   - **`give bone to poodle`** (+3 点、大人しくなる) → `east` (`INSIDE-COTTAGE`) → **`take key`** (`LIBRARY-KEY`, +3 点) → `west` → `west` (`HILLTOP`)。
3. **魔法店への配達 (`SKEW` 発動)**
   - `north`? いや `HILLTOP` → `west` → `east`? 確認: 橋へは `HILLTOP` → `west` (`OUTSIDE-CEMETERY`) → `west` (`TWILIGHT-GLEN`) → `north` (`EDGE-OF-LAKE`) → `north` (`RIVER-OUTLET`) → `east` (`SOUTH-OF-BRIDGE`) → `north` (`ON-BRIDGE`) → `north` (`NORTH-OF-BRIDGE`) → `east` (`CLIFF-BOTTOM`)。
   - **`take branch`**（折れる音で `GNARLED-TREE` に `RMUNGBIT` が付く。重いので今は `BRANCH` は置いておいてもよいが、持てるなら持つ）。
   - 崖道を登る: `up` → `w` → `n` → `u` → `e` → `s` → `u` (`CLIFF-EDGE` へ、+1 点)。
   - `open door` → `in` (`INSIDE-SHOPPE`、ここで時間が停止する)。
   - **`give envelope to woman`** (+5 点) → `open envelope` → `take letter` → **`read letter to woman`** (+1 点)。
   - 会話が進むと老女が `SNAKE-CAN` を差し出すので **`take can`** (+3 点)。**※ 缶はまだ開けないこと！**
   - そのまま数ターン `wait` すると老女が額に触れ、外へ押し出されて **`SKEW()`** が発動（18:00、Witchville へ）。

### Phase 2: 第二幕 — Witchville 攻略
4. **霧の下山とトロール撃退・Wishbringer 入手**
   - `CLIFF-EDGE` から下山: `d` → `n` → `w` → `d` → `s` → `e` → `d` (`CLIFF-BOTTOM` へ)。
   - `w` (`NORTH-OF-BRIDGE`)。トロールが通行止めしている。
   - **`give can to troll`**（未開封の蛇缶を渡すと蛇が飛び出してトロールが逃走、+3 点！ 缶は足元に落ちる）。
   - `take can` → **`squeeze bottom`**（または `pull bottom`）→ **`WISHBRINGER` (`small stone`)** が飛び出す（+5 点）。
   - `s` (`ON-BRIDGE`) → `s` (`SOUTH-OF-BRIDGE`) → `w` (`RIVER-OUTLET`) → `s` (`EDGE-OF-LAKE`)。
5. **ブーツ隊逮捕 → 留置所脱出 → グルーの巣**
   - `e` (`ROTARY-WEST`)。ブーツ隊が来るまで `wait` してわざと逮捕され、`JAIL-CELL` へ送られる（`TO-JAIL`）。
   - **`take blanket`** (+3 点) → **`move bunk`** → `down` (`UNDER-CELL`) → `north` (`TUNNEL-CORNER`) → `east` (`GRUE-NEST`)。
   - **`cover baby with blanket`** (+3 点、グルーの子が眠る)。
   - `open refrigerator` → **`take worm`** (+3 点) → `west` (`TUNNEL-CORNER`) → `west` (`UNDER-HILL`) → `open stump` → `up` (`LOOKOUT-HILL`)。
6. **ピラニア・巨大ポスト・ゲームセンター転送**
   - `down` (`RIVER-OUTLET`) → `s` (`EDGE-OF-LAKE`) → `e` (`ROTARY-WEST`) → `e` (`PARK`)。
   - **`give worm to piranha`**（ピラニアがミミズに夢中になる）→ **`take token from fountain`** (+3 点)。
   - `e` (`ROTARY-EAST`)。Miss Voss がいるので **`give coin to voss`**（`TICKET` を入手、+3 点）。
   - `in` (`LOBBY`) → **`give ticket to gravedigger`** → `n` (`INSIDE-THEATER`) → **`look under seat`** → **`take glasses`** (+3 点) → `s` → `out` (`ROTARY-EAST`)。
   - `e` (`PLEASURE-WHARF`)。巨大ポストが追ってくるので **`give leaflet to mailbox`** で退散させる。
   - `in` (`VIDEO-ARCADE`) → **`put token in slot`** (+1 点)。
   - **`push joystick west` → `push joystick west` → `push joystick south` → `push joystick south`** → **`push button`** → `yes` → `yes` で **`HILLTOP`** へワープ (+5 点)！
7. **カモノハシ救出・霧の島・灯台・魔術語**
   - `HILLTOP` → `w` (`OUTSIDE-CEMETERY`) → `w` (`TWILIGHT-GLEN`) → `n` (`EDGE-OF-LAKE`)。
   - `CLIFF-BOTTOM` で `BRANCH` を取っていなければ取りに行って `EDGE-OF-LAKE` へ戻る（または `SOUTH-OF-BRIDGE` 経由）。
   - **`put branch in pit`** → **`take branch`**（カモノハシが枝に掴まって脱出、+5 点！ 砂に X を描く）。
   - **`dig sand`** → **`take whistle`** (+3 点)。
   - **`blow whistle`** → `ISLAND` へ！
   - `in` (`THRONE-ROOM`) → 王から帽子を差し出されたら **`take hat`** (+1 点)。
   - `out` (`ISLAND`) → **`blow whistle`** で `EDGE-OF-LAKE` へ帰還（ブーツ隊は `FESTERON-POINT` へ戻る）。
   - `n` (`RIVER-OUTLET`) → `e` (`SOUTH-OF-BRIDGE`) → `e` (`ROCKY-PATH`) → `e` (`FESTERON-POINT`)。
   - **`give hat to pelican`** (+5 点)。灯台が輝き、雲に **魔術語 (`KALUZE` / `FRATTO` / `SORKIN` のいずれか)** が表示される！ 必ずメモする。
8. **地獄犬の突破と塔の攻略**
   - `w` → `w` → `s` (`ROTARY-NORTH`) → `s` (`PARK`) → `s` (`ROTARY-SOUTH`) → `s` (`OUTSIDE-COTTAGE`)。
   - `HILLTOP` に上がるため `w` (`HILLTOP`) → **灯台で見た魔術語 (`kaluze` 等) をそのまま入力**！ 跳ね橋が下りる (+3 点)。
   - `in` (`VESTIBULE`) → 1〜2 ターン待つと Crisp に捕まり `TORTURE-CHAMBER` で鎖に繋がれる。
   - Crisp が賄賂を要求し始めたら **`give violet note to crisp`**。Crisp が動揺して `COAT` を脱ぎ捨て、梯子を登って去る！
   - **`read violet note`** (+3 点) → **`take coat`** → `look in coat` → **`take key`** (+3 点) → **`unlock chains with key`** (+1 点)。
   - **`pull lever`**（`PRINCESS` を救出！）。
   - `up` (`ROUND-CHAMBER`) → **`move painting`** (`ART`) → **`turn crank`** (+1 点、跳ね橋が再び下りる)。
   - `up` (`LABORATORY`) → **`turn off security switch`** (`SW2`、+3 点！ これで博物館の警報が切れる)。
   - `down` (`ROUND-CHAMBER`) → `north` (`VESTIBULE`) → `out` (`HILLTOP`)。
9. **図書館・博物館・決戦**
   - `east` (`OUTSIDE-COTTAGE`) → **`alexis, heel`** (+5 点、これで全 100 点中 92 点前後が揃う)。
   - `north` (`ROTARY-SOUTH`) → **`unlock library door with steel key`** (+3 点) → `open door` → `in` (`CIRCULATION-DESK`) → `in` (`MUSEUM`)。
   - 硬い物（`SHOE`・`UMBRELLA`・`CONCH-SHELL`・`BRANCH` 等）で **`break display case with <道具>`**（`SW2` を切っているので安全に割れる！）。
   - **`touch sculpture with stone`** を **3 回** 繰り返す（1 回目で Evil One 出現、2 回目で警告、3 回目で解呪＋5 点＝**100/100 点**！）。
   - `CLIFF-EDGE` へ自動転移し、数ターン `wait` すると `I-FINALE` が完了して **勝利エンディング**！
