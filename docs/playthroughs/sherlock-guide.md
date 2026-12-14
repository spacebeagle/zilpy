# Sherlock ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `sherlock/`（Infocom *Sherlock: The Riddle of the Crown Jewels* の ZIL ソース、エントリ `gamesound.zil`）と、それを ZilPy で変換した `out/sherlock/gamesound.py`（Python 版）。

本リファレンスは `out/sherlock/*.py` および `hints.py`・`puzzles.py`・`bank.py`・`tower.py`・`charles.py`・`eliza.py`・`scope.py`・`cab.py`・`people.py` の実コード読解に基づいて作成しています。

---

## 1. ゲームの目的と勝利条件

1. ロンドン塔から盗まれた **王冠の宝石 (`TH-CROWN-JEWELS`)** を取り戻す。
2. 制限時間 **1887 年 6 月 20 日（月）午前 9:00**（ゲーム開始は 6 月 18 日（土）午前 5:00、計 **52 時間**）までに、バッキンガム宮殿前の **宮殿衛兵 (`CH-PALACE-GUARD`)** に王冠の宝石を `give crown jewels to guard`（または `show`）するとエンディング（`RT-AC-CH-PALACE-GUARD`、`people.zil:1686`）。

### 絶対に守るべきこと（コード検証済み）

| 事項 | 理由 |
|---|---|
| **6 月 18 日 6:30 までにホームズを起こす** | 開始 90 分以内にホームズを薬物トランスから覚醒させないと `RT-I-PM-QUITS` が発火し、首相が辞任して即ゲームオーバー |
| **イライザには必ず聴診器で心音を聴いてから薬を選ぶ** | 聴診器なしでオレンジ／黄色の錠剤を与えると 50% で死亡し、レストレード警部に拘束されて時間切れ敗北 (`RT-CURE-ELIZA`) |
| **サファイア・オパールを叩いたり撃ったり物を投げない** | 鐘の舌のサファイアは縦穴に落ちて砕け、ロンドン橋の苔は満潮時以外に刺激すると川底に沈み、どちらも永久消滅 (`REMOVE`) してクリア不能 |
| **6 月 19 日 18:01 にウェストミンスター寺院内にいない** | 閉門時刻に寺院内にいると `RT-I-LOCKED-IN-END-GAME` で閉じ込められゲームオーバー |
| **アヘン窟へ行くときは必ず帽子を被り、中にエーテル瓶を隠す** | アクバルは所持品をすべて没収するが、`TH-WATSONS-HAT` を被っている (`FL-WORN`) 場合のみ帽子の中を調べない (`RT-AC-CH-AKBAR`) |
| **アジトでエーテル瓶を割る前に必ず息を止める** | `hold breath` せずに割ると自分も気絶し、モリアーティに縛られて即敗北 (`RT-DOES-MORIARTY-WIN`) |

---

## 2. 得点の内訳（満点 100 点、`GL-SCORE-MAX = 100`）

### A. 物品の入手・拾得による得点（計 63 点）

| アイテム | 点 | 入手元・備考 |
|---|---:|---|
| `TH-STETHOSCOPE`（聴診器） | 1 | 初期所持品または医療バッグ内（装着で加算） |
| `TH-NEWSPAPER`（新聞） | 1 | ホームズの書斎 |
| `TH-PIPE`（パイプ） | 1 | 書斎の暖炉棚 |
| `TH-TOBACCO`（タバコ） | 1 | 書斎のペルシャ・スリッパの中 |
| `TH-MATCHBOOK`（マッチ箱） | 1 | 応接間 (`RM-PARLOUR`) |
| `TH-MAGNIFYING-GLASS`（拡大鏡） | 1 | ホームズの寝室のベッド脇テーブル |
| `TH-LAMP`（ランタン） | 3 | ホームズの寝室のベッド脇テーブル |
| `TH-CRAYON`（クレヨン） | 1 | ウェストミンスター寺院・北回廊 (`RM-NORTH-CLOISTER`) |
| `TH-PACKET-OF-PAPER`（紙束） | 1 | ウェストミンスター寺院・北回廊 (`RM-NORTH-CLOISTER`) |
| `TH-TELESCOPE`（望遠鏡） | 1 | バードケージ・ウォークの露天商（**2 回値切って** 19 シリングで買った場合のみ加算） |
| `TH-OAR-2`（ブライ船長のオール） | 1 | スコットランドヤード地下・ブラックミュージアム |
| `TH-PADDLE`（パドル） | 1 | ロンドン塔・反逆者の門内側 |
| `TH-MACE`（メイス） | 1 | ロンドン塔・宝石室 (`RM-JEWEL-ROOM`) |
| `TH-BOX-KEY`（貸金庫の鍵） | 1 | イングランド銀行前の警備員が落とした鍵を拾う |
| `TH-RING`（指輪） | 1 | 拡大鏡で宝石の傷を見た後、ホームズから入手 |
| `CH-TRAINED-PIGEON`（伝書鳩） | 1 | ピンチン通りのシャーマンから借りる |
| `TH-CARNATION`（カーネーション） | 5 | コヴェント・ガーデンでイライザを救う |
| `TH-SAPPHIRE`（サファイア） | 5 | ビッグベン（時計塔）の鐘の舌から入手 |
| `TH-RUBY`（ルビー） | 5 | トラファルガー広場のネルソン像から鳩で回収 |
| `TH-EMERALD`（エメラルド） | 5 | マダム・タッソー館・恐怖の部屋の蝋頭を溶かして入手 |
| `TH-OPAL`（オパール） | 5 | ロンドン橋の下の苔（満潮時にボートから取得） |
| `TH-TOPAZ`（トパーズ） | 5 | イングランド銀行・貸金庫 600 番 |
| `TH-GARNET`（ガーネット） | 5 | ロンドン塔・ボウヤー塔の酒樽からウィギンズに取らせる |
| `TH-CROWN-JEWELS`（王冠の宝石） | 10 | モリアーティのアジトの机の上 |
| **小計** | **63** | |

### B. イベント・行動による得点（計 37 点）

| 行動・イベント | 点 | 条件 |
|---|---:|---|
| ホームズを覚醒させる (`RT-WAKE-UP-HOLMES`) | 5 | 新聞・首相・塔の話をする |
| 最初の拓本を取って詩を解読 (`TH-PACKET-OF-PAPER`) | 5 | ウェストミンスター寺院で墓の拓本を取る |
| ハンサムキャブを呼ぶ (`RT-I-CAB-ARRIVE`) | 5 | 笛を 2 回吹いてハンサムキャブを召喚 |
| 松明に火をつける (`charles.py:286`) | 4 | 恐怖の部屋でタバコの火から松明に点火 |
| 火のついたタバコを持って館に入る (`places2.py:83`) | 1 | マダム・タッソー館への入場 |
| マイクロフトから塔の合言葉を聞く (`bank.py:921`) | 1 | ディオゲネスクラブの執事に `TH-RING` を渡す |
| 合言葉を言ってロンドン塔に入る (`RT-TOWER-PASSWORD`) | 3 | バイワード塔で衛兵に正しい合言葉を言う |
| 落とし格子を上げる (`tower.py:386`) | 1 | 鎧を着て鎖を引く |
| イングランド銀行の警備員を買収 (`bank.py:557`) | 3 | 4 つの宝石を渡して入行許可を得る |
| 銀行の金庫扉を開ける (`bank.py:454`) | 3 | 聴診器を着けてダイヤルを `R-R-L-R-R` に回す |
| アクバルにガーネットを見せる (`people.py:1286`) | 5 | アヘン窟 Bar of Gold で実行 |
| 宮殿衛兵に王冠の宝石を渡す (`people.py:1570`) | 1 | 勝利エンディング |
| **小計** | **37** | **合計 63 + 37 = 100 点** |

- **ランク (`RT-RANK-STR`)**: 100 = Consulting Detective / 91–99 = Patrolman / 81–90 = Private / 61–80 = Sergeant / 41–60 = Lieutenant / 21–40 = Detective / 1–20 = Inspector / 0 = Chief Superintendent of Scotland Yard。

---

## 3. 基本システム（コード確認済み）

### 時間・待機・昼夜
- 1 ターン = **1 分**。`wait <N> minutes` / `wait until <時刻>` が使え、重要イベント発生時には `Y/N` で待機継続を確認してくる。
- 屋外は日中のみ明るく、**日没後〜日の出前は暗闇**になるため、`TH-LAMP`（ランタン）が必要。

### 馬車 (`cab.py`)
- `blow whistle` を 1 回吹くと **Growler cab**（4 輪馬車・安価/無料）、2 回吹くと **Hansom cab**（2 輪馬車・初回 `+5` 点）。
- 乗車すると `"Where to, guv'nor?"` と聞かれるので、地名（例: `trafalgar square`, `tower of london`, `bank of england`, `baker street` 等）を入力して高速移動できる。

### テムズ川と満潮時刻 (`RT-THAMES-TIDE`)
- ロンドン橋の下の苔（オパール）は **満潮時のみ** 手が届く。主な満潮時間帯:
  - **6 月 18 日**: 8:32〜8:48 / 20:38〜20:54
  - **6 月 19 日**: 8:44〜9:00 / 20:50〜21:06
  - **6 月 20 日**: 8:56〜9:12（9:00 で時間切れ）

---

## 4. 主要パズルと解法一覧

| 対象 | 解法 |
|---|---|
| **ホームズ覚醒** | ベーカー街 221B の玄関を `knock on front door` → 2 階の書斎 (`RM-HOLMES-STUDY`) で `take newspaper`, `read newspaper to holmes`。首相が来るまで少し待ち、首相から第 1 の詩 (`TH-WESTMINSTER-CLUE`) を受け取る。 |
| **ウェストミンスター寺院** | 北回廊 (`RM-NORTH-CLOISTER`) で `crayon` と `packet of paper` を入手。エリザベス 1 世の墓 (`RM-NORTH-CHAPEL-AISLE`)・ニュートンの墓 (`RM-NAVE`)・ヴィアの墓 (`RM-EVANGELIST-CHAPEL`) などに `rub tomb with crayon` で拓本を取る。 |
| **サファイア (ビッグベン)** | 医療バッグ内の青い瓶から `cotton balls` を取り出し `put cotton in ears`。国会議事堂から時計塔 (`RM-CLOCK-TOWER`) へ登り、正時（例: `wait for 7:00`）に鐘が鳴り始めたら `take sapphire` を複数回連打して引き抜く。終わったら綿球を外す。 |
| **ルビー (トラファルガー広場)** | バードケージ・ウォークの露天商に **`haggle with vendor` を 2 回** 実行して 19 シリングに値切ってから `buy telescope with pound note`（1 シリングのお釣りと 1 点）。トラファルガー広場で `look at nelson through telescope` でルビーを確認。ピンチン通りのシャーマンの店で `ask sherman for pigeon` → 広場へ戻り `show ruby to pigeon`, `tell pigeon to get ruby`, `drop pigeon` → 店へ戻り `ask sherman about pigeon`。 |
| **エメラルド (蝋人形館)** | 事前に書斎の暖炉棚から `pipe` とスリッパ内の `tobacco`、応接間から `matchbook` を取り、`put tobacco in pipe`, `light pipe with match`。**マッチ箱とランタンは外の路上に置いて** マダム・タッソー館へ入る（タバコの火だけは犬に咎められない）。恐怖の部屋 (`RM-CHAMBER-OF-HORRORS`) でガイ・フォークス像から `take torch`、`light torch with pipe`、`take wax head`、`melt head with torch` でエメラルド入手。 |
| **オパール (ロンドン橋)** | テムズ川岸 (`RM-THE-EMBANKMENT`) のボートに `RM-THE-BLACK-MUSEUM` の `oar`（またはロンドン塔の `paddle`）を載せて漕ぎ出し、`RM-THAMES-THREE`（ロンドン橋の下）へ移動。**満潮時刻**（例: 6/18 20:40 や 6/19 8:45）を待ってから `take moss`（または `touch moss`）でオパールを入手。 |
| **イライザ (コヴェント・ガーデン)** | `wear stethoscope` → `listen to girl`（または `examine girl with stethoscope`）で心拍を確認。**速い (`fast`) → `give orange pill to girl` / 遅い (`slow`) → `give yellow pill to girl`**。カーネーション (+5 点) を得る。 |
| **トパーズ (イングランド銀行)** | 警備員が落とした `box key` を拾う（決して警備員に見せたり渡したりしない）。**4 つの宝石（サファイア・ルビー・エメラルド・オパール）** を警備員に渡して入行。金庫扉のダイヤルに対し、**綿球を外して `wear stethoscope`** した状態で `turn dial right`, `turn dial right`, `turn dial left`, `turn dial right`, `turn dial right` (**R-R-L-R-R**)。金庫内で `turn box 600`（1666 - 1066 = 600）→ `unlock box with key` → `open box` でトパーズ入手。帰りに警備員へ渡した 4 宝石は不要だが、手元に置いていても OK。 |
| **ロンドン塔 & ガーネット** | 6 つの宝石のどれかを `look at <gem> through magnifying glass` で見て傷を読み、ホームズから `TH-RING` を受け取る。トラファルガー広場西のディオゲネスクラブで執事に `give ring to butler` → マイクロフトからランダムな合言葉（6 人の妃名のいずれか）を聞く。バイワード塔でその合言葉を唱えて塔内へ。地下牢 (`RM-DUNGEON`) で `wear armour`、反逆者の門内側 (`RM-INSIDE-TRAITORS-GATE`) で `pull chain` して脱出路を開ける。宝石室で `take mace`、ボウヤー塔で `hit bung with mace` → `tell wiggins to get garnet` でガーネット入手。 |
| **アジト突入 & クリア** | 事前に 221B のホームズ寝室から `etherium ampoule` を取り、`put ampoule in hat`、`wear hat`。スワン・レーンのアヘン窟扉で `say swordfish` → `open door` → `west`。中で `give garnet to akbar` でアジト (`RM-LAIR`) へ連行される。帽子から `take ampoule from hat`、`hold breath`、`open ampoule`（または `break ampoule`）でモリアーティとアクバルを気絶させる。`tie moriarty with rope`, `tie akbar with rope`（1 本のロープで両者を縛れる）→ `take crown jewels`, `take key`, `unlock door with key`, `open door`, `out` → バッキンガム宮殿前の衛兵に `give crown jewels to guard` で勝利！ |

---

## 5. 検証済みクリア手順（最短ルート概要）

1. **序盤（221B ベーカー街）**: `knock on front door` → `in` → `up` → `in` → `take newspaper`, `take pipe`, `take tobacco from slipper`, `take matchbook`（1 階応接間）, `take lamp`, `take magnifying glass`, `take ampoule`（寝室）。書斎で `read newspaper to holmes` → 首相到着まで待機し詩を入手。
2. **市街探索①（ビッグベン・露天商・蝋人形館・イライザ）**: 望遠鏡を 2 回値切って購入 → トラファルガー広場でルビー確認 → シャーマンから鳩を借りてルビー回収 → コヴェント・ガーデンでイライザを治療 → ビッグベンで綿球を耳に詰めてサファイア回収 → タバコの火だけを持ってマダム・タッソー館でエメラルド回収。
3. **市街探索②（寺院・ロンドン橋・銀行）**: ウェストミンスター寺院で拓本を取る → ボートで満潮時にロンドン橋下のオパール回収 → スレッドニードル街で鍵を拾い 4 宝石で銀行警備員を買収 → 金庫 (`R-R-L-R-R`) と 600 番貸金庫からトパーズ回収。
4. **終盤（ロンドン塔〜アヘン窟〜宮殿）**: 拡大鏡で宝石の傷を見て指輪入手 → ディオゲネスクラブで合言葉聴取 → ロンドン塔で鎧＋鎖で脱出路確保、メイス＋ウィギンズでガーネット回収 → 帽子にエーテル瓶を隠して被り、Bar of Gold で `swordfish` → アクバルにガーネット提示 → アジトで `hold breath` → `open ampoule` → モリアーティとアクバルを縛り王冠の宝石回収 → 宮殿衛兵に提示して **100/100 点クリア**！
