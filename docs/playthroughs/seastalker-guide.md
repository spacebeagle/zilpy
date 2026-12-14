# Seastalker ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `seastalker/`（Infocom SEASTALKER の ZIL ソース）と、それを ZilPy で変換した `out/seastalker/seastalker.py`（Python 版、`out/seastalker` ディレクトリで `python seastalker.py` として実行）。

- 本ドキュメントは `out/seastalker/` の生成コードおよび ZIL ソースの読解に基づいて作成しています。

---

## 1. ゲームの目的と勝利条件

1. 研究所のテレビ電話で海底基地 **Aquadome** の Zoe Bly 司令官から SOS を受け取る。
2. 新型潜水艦 **SCIMITAR** (`SUB`) を起動し、Frobton Bay と外洋を抜けて Aquadome に到達する。
3. Aquadome で発生する空気供給停止の危機を解決し、基地内の裏切り者（Bill Greenup）の陰謀を暴いて逮捕する。
4. 巨大生物 **Snark** 対策の装備（`FINE-GRID`・`DART`・`BAZOOKA`）を整えて再出航し、黒幕 **Jerome Thorpe** の潜水艇 **Sea Cat** (`THORPE-SUB`) の動力ポッドを `BAZOOKA` で撃破する（`MUNG-TARGET`、`battle.zil:358`）。

---

## 2. 得点の内訳（満点 100 点、`SCORE-MAX = 100`）

オブジェクトの `VALUE` 合計は 98 点（24 個）、戦闘勝利時の `SCORE-UPD(5)` が +5 点です。
ただし `CIRCUIT-BREAKER` (+3 点) は、シャロンがブレーカーを破壊したとき (`SCORE-UPD(-3)`) の相殺用であるため、破壊されなかった場合もされた場合も **最大到達点はちょうど 100 点** になります。

| フェーズ | 対象 (`VALUE` / イベント) | 点数 | 条件 |
|---|---|---:|---|
| **研究所** | `VIDEOPHONE` | 1 | テレビ電話を ON にする |
| | `VIDEOPHONE-2` | 1 | テレビ電話の映像・音声を調整 (`adjust videophone`) |
| | `MICROPHONE` | 1 | 作業台のマイクを取る |
| | `CIRCUIT-BREAKER` | (+3) | シャロンが落とした (-3) 後に復旧すると +3（純増減 0） |
| **出航準備** | `CATALYST-CAPSULE` | 5 | テストタンク西で触媒カプセルを取る |
| | `SUB` | 1 | SCIMITAR に乗る |
| | `REACTOR` | 5 | 原子炉にカプセルを入れて閉じ、起動する |
| | `ENGINE` | 5 | タンク満水・ゲート開放後にハイドロジェットエンジンを起動 |
| **航行・到着** | `BAY` | 5 | Frobton Bay へ出航する |
| | `SEA-WALL` | 5 | 防波堤の開口部を抜けて外洋へ出る |
| | `AUTO-PILOT` | 5 | オートパイロットを起動する |
| | `AQUADOME` | 5 | Aquadome のドッキングタンクに到着する |
| **Aquadome** | `ACCESS-PLATE` | 5 | 空気供給装置のアクセスパネルを見る/開ける |
| | `AIR-SUPPLY-SYSTEM` | 5 | 特殊工具でパネルを開けて中を確認する |
| | `ESCAPE-POD-UNIT` | 5 | 脱出ポッド装置（サバイバルユニット）を設置させる |
| | `DART` | 5 | 雑誌記事を Horvak に見せて麻酔銃を作らせる |
| | `HORVAK` | 5 | 麻酔銃をアームにマウントさせる |
| | `BAZOOKA` | 5 | バズーカを入手/マウントする |
| | `BLY` | 5 | バズーカをアームにマウントする |
| | `GREENUP` | 5 | 証拠を揃えて `ARREST GREENUP` を実行する |
| | `GLOBAL-GREENUP` | 5 | `BLY-OFFICE` で電源を切って拘束 (`GREENUP-CUFF`) |
| **決戦** | `AIRLOCK` | 1 | 準備完了状態で Aquadome から出航する |
| | `SNARK` | 5 | Snark および Sea Cat に遭遇する |
| | `THORPE-SUB` | 5 | バズーカを `THORPE-SUB` に照準 (`AIM`) する |
| | `MUNG-TARGET` (`SCORE-UPD`) | 5 | バズーカを `THORPE-SUB` に発射して撃破する |
| **合計** | | **100** | *(シャロンによる -3 と修理 +3 は相殺)* |

ランク: `0`–`19`: beginning / `20`–`39`: fair / `40`–`59`: good / `60`–`79`: very good / `80`–`99`: master / `100`: famous adventurer。

---

## 3. 基本システムと注意点

- **冒頭の名前入力 (`INTRO`)**: ゲーム開始直後にファーストネームとラストネームの入力を求められ、最後に `Is <First> <Last> right?` に `yes` と答えると本編が始まります。
- **Yes/No 応答 (`YES?`)**: 登場人物からの質問には `yes` / `no` で答えます。通常コマンドではなく専用プロンプトで受け付けます。
- **潜水艦の操縦**:
  - 進行方向は `north`, `east`, `se` 等の通常の方角コマンド、速度は `set throttle to slow` / `medium` / `fast` / `off`（または単に `fast` 等）。
  - 深度は `dive to <N> meters` / `up <N> meters` / `down <N> meters`（1 深度単位 = 5 メートル、外洋底は 30 = 150m、Aquadome 入口は 29 = 145m）。
- **副詞 `CAREFULLY`**: `CRAWL-SPACE`（機関室）での作業時は必ず `fix voltage regulator carefully` のように `carefully` を付けてください。

---

## 4. 絶対に避けるべき即死・詰みパターン

| 行為・事象 | 結果と回避策 |
|---|---|
| **`CRAWL-SPACE` で `carefully` なしで行動** | 20% で軸受を蹴り外して即任務中止、20% で腕を負傷し修理不能になる (`CRAWL-SPACE-F`)。必ず `carefully` を付けるか、そもそも修理せず低速で進む。 |
| **Frobton Bay で貨物船 (`FREIGHTER`) と同座標かつ深度 < 3** | 衝突して即終了 (`FREIGHTER-COLLIDED`)。深度を下げるかソナーを確認して回避する。 |
| **海底・岸・岩礁 `(29, 26)`・Aquadome 本体への衝突** | 深度警告 (`DEPTH-WARNING`) を無視して突っ込むと破損・即終了。 |
| **Aquadome の空気枯渇放置 (`I-DOME-AIR`)** | 発症から 17 ターンで酸素ボンベ未装着の Bly らが窒息する（Horvak による自動修理分岐はあるが、すぐ `BLY-DESK` 下の `SPECIAL-TOOL` で修理すること）。 |
| **脱出ポッド (`ESCAPE-POD-UNIT`) 設置後の放置 (`I-POISON-JAB`)** | 設置後に `SUB` の操縦席に座ると 9 ターン後に毒針で即死する。設置後は必ず `examine unit` → `take syringe` → Horvak に渡して `analyze syringe` を行うこと。 |
| **`SNARK` に `DART` または `BAZOOKA` を撃つ** | Snark が眠るか無力化されると遮蔽物がなくなり、Thorpe のロケット砲で撃沈される (`WEAPON-F`)。**Snark には絶対に撃たない。** |
| **Thorpe の前方・右舷範囲 (`THORPE-SHOOT?`) に留まる** | Thorpe 覚醒後、射界に入るとロケット砲で即死する。素早く `THORPE-SUB` の右舷（Snark の反対側）へ回り込んでバズーカを撃つ。 |

---

## 5. ステップバイステップ攻略手順

### Phase 1: 研究所とテレビ電話
1. 冒頭で名前を入力し、`yes` で確定する。
2. `turn on videophone` → `adjust videophone`（Zoe Bly が画面に現れ、Snark の危機を伝える）。
3. `take microphone` → `turn on microphone` → `answer bly` / `ask bly about problem` 等で話を聞く（`yes` を適宜返す）。
4. もしシャロンがブレーカーを落として画面が消えたら、`east` → `east` で `HALLWAY` に行き、`close circuit breaker` で復旧させる。

### Phase 2: SCIMITAR の起動と出航
1. `SOUTH-WALL` → `south` でテストタンク北 (`NORTH-TANK-AREA`) へ出て、`west` で `WEST-TANK-AREA` へ。
2. `take catalyst capsule`（作業カウンター上）。
3. `north` で `NORTH-TANK-AREA` に戻り、`in` (または `down`) で `SUB` (SCIMITAR) に入る。
4. `put catalyst capsule in reactor` → `close reactor` → `turn on reactor`。
5. （任意・安全に修理する場合）`open access panel` → `in` → `fix voltage regulator carefully` → `out` → `close access panel`。
6. `push tank control`（タンクを満水にする）→ `push gate control`（ゲートを開く）。
7. `close entry hatch` → `turn on engine`（または `start hydrojet`）。

### Phase 3: Frobton Bay 〜 外洋 〜 Aquadome 到着
1. ゲートに向けて `east`（または `north` 等、開口部 `X=6` 方向）へ進み、貨物船に気をつけながら防波堤 (`SEA-WALL`) を抜ける。
2. 外洋に出たら `turn on autopilot`（`AUTO-PILOT` 起動）。`set throttle to fast` にして `wait` を繰り返すと Aquadome に到着する。
3. ドッキングタンクの排水（1 ターン `wait`）後、`open entry hatch` → `out` → `in`（`FOOT-OF-RAMP` へ）。

### Phase 4: Aquadome 危機解決・武装・裏切り者逮捕
1. **空気供給系の修理**:
   - `se` → `east` で `BLY-OFFICE` へ行き、`look under desk` → `take special wrench`。
   - `out` → `nw` で `CENTER-OF-DOME` へ行き、`open access door with special wrench` → `look inside air supply` → `fix relay`（または `put relay in space`）。
2. **武装と高精度ソナー**:
   - `se` → `south` で `DOME-STORAGE` へ行き、`take bazooka` と `take survival unit`。
   - `north` → `nw` → `nw` → `north` で `DOME-LAB` へ行き、`ask horvak about magazine`（Tip が持っている雑誌記事の件。持っていなければ `tip, give me magazine` してから `give magazine to horvak`）→ 質問に `yes` と答え、Horvak に麻酔銃 (`DART`) を作らせる。
   - できたら `mount dart on claw` / `mount bazooka on claw`（または「mount it」と指示）。
   - Tip に `FINE-GRID` の設置を頼む／会話の流れで `FINE-GRID` がソナーに組み込まれる。
3. **暗殺罠の発見と Greenup 逮捕**:
   - クルー（Lowell/Greenup）に `install survival unit` を頼む（または `give survival unit to lowell`）。設置完了報告を受ける。
   - `SUB` に戻り、`examine survival unit` で砒素入りの `SYRINGE` を発見する。**そのまま座り続けないこと！**
   - `take syringe` で抜き取り、Aquadome 内の Horvak のもとへ行って `give syringe to horvak` → `yes`（数ターン待つと分析結果が出て `GREENUP-GUILT = True` になる）。
   - `arrest greenup` を実行すると Greenup が逃走し、自動的に `BLY-OFFICE` へ移動する。
   - 即座に `turn off electricity`（または `cut docking tank electricity`）を実行し、ドッキングタンクの電源を切って Greenup を拘束する。

### Phase 5: 最終決戦（Thorpe & Snark）
1. 準備が整ったら `SUB` に戻り、Bly に出航確認されたら `yes` と答える。
2. ドッキングタンクを満水にしてゲート/ハッチ操作後に外洋へ出航し、深度を **145 メートル (`dive to 145 meters`)** に合わせ、南東 (`se`) へ進んで座標 `LON >= 17`, `LAT <= -17` に到達する。
3. Thorpe の Sea Cat と Snark に遭遇したら、Sharon の通信に `yes` と応答して説明を聞く。
4. Thorpe が目を覚ます前後に、**Snark には絶対に攻撃せず**、Sea Cat (`THORPE-SUB`) の右舷側（Snark の反対側）へ回り込むように操縦する。
5. `aim bazooka at sea cat` → `shoot sea cat` を実行して動力ポッドを撃破すればミッション完了（エンディング）。
