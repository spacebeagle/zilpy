# Plundered Hearts ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `plunderedhearts/`（Infocom *Plundered Hearts* Release 88 / Serial 840726 の ZIL ソース）および ZilPy 変換版 `out/plunderedhearts/plundered.py`。

本ガイドは生成コード（`ship.py`・`hero.py`・`island.py`・`clothes.py`・`extras.py`・`globals.py`・`verbs.py`）の読解と、`out/plunderedhearts/plundered.py` での実機コマンド検証に基づいて作成しています。

- **ネタバレ注意:** 全謎解きの手順、即死・ソフトロック条件、全 4 種のエンディング分岐を含みます。

---

## 1. ゲームの目的と勝利条件

18 世紀の西インド諸島を舞台に、主人公（若き貴婦人）が海賊船 *Helena Louise* から St. Sinistra 島へ渡り、悪徳総督 **Jean Lafond** に囚われた父 **Ernest Dimsford** と、海賊船長 **Captain Nicholas Jamison (The Falcon)** を救出して脱出することが目的です。

### 4 種類のエンディング (`WINNING-RANKS` / `FINAL-RANK`)

クリア時（25 点到達または決着時）に以下の 4 段階の称号が得られます。**最良結末は Rank 4 (`Happily Ever After`)** です。

| Rank | 称号 | 到達条件 |
|---:|---|---|
| **4** | **Happily Ever After** | 浜辺 (`BEACH`) で Lafond が Jamison に討たれた後、**火薬を詰めたピストルで Crulley を撃つ**（父が生存していること） |
| **1** | **Orphan** | 浜辺でピストルの代わりに **ガーター (`GARTER`) ＋石 (`STONE`) で Crulley を狙う**（外れるが父が Crulley と相打ちになり転落死する） |
| **2** | **Love Transcending Death** | 浜辺で装填したピストルを **空へ向けて撃つ (`shoot air`)**（Crulley に撃たれ Jamison の腕の中で死亡） |
| **3** | **Pirate Queen** | 浜辺の最終決戦中 (`I-ENDGAME` 稼働後) に **小舟 (`SKIFF`) で海賊船へ逃げ帰る** (`SCORE = 25`) |

---

## 2. スコアとランク (`V-SCORE`)

満点は **25 点**（すべてイベント達成ごとの `+1` 点、および逃亡エンド時の `= 25`）。宝物点はありません。

- 0〜4 点: *Damsel in Distress*
- 5〜9 点: *Missish Minx*
- 10〜14 点: *Plucky Lass*
- 15〜19 点: *Daring Demoiselle*
- 20〜24 点: *Lady Leman*
- 25 点: 上記 4 種のエンディング称号

---

## 3. 基本システムと絶対に避けるべき罠

### 3.1 服装ルール（最重要）
- **船の甲板では男装必須**: `SLEEPING-CUPBOARD` で `PANTS` と `SHIRT` を着ないと (`BOY-DRESS? = True`)、甲板 (`POOP` 等) に出た瞬間に海賊に捕まりゲームオーバー (`FWTD`) になります。
- **舞踏会・執事の前では夜会服必須**: `BEDROOM` で `GOWN` を着ないと `BALLROOM` に入れません。
- **登攀時はドレス・ガウン禁止**: `DRESS` または `GOWN` を着たまま梯子・マスト・蔦を登り降りすることはできません（`CLIMBING`）。

### 3.2 船上の 2 つのタイムリミットと持ち出し必須品
船を離れる前に以下をすべて済ませないと、終盤で詰みます（再乗船不可）。
1. **`HOLD` の導火線 (`FUSE`) を消火する**: 放置すると約 100 ターン後 (`I-TEAR-RAG` 85t + `I-SHIP-EXPLODES` 15t) に船が爆発します。`MAIN-DECK` の `WATER-BARREL` で濡らした `RAG`（`DRESS` を `rip dress` で破いて入手）を `HOLD` の `GATE` 越しに投げます（`throw rag over gate`）。
2. **`FOCSLE` の `LEVER` を上げて投錨する (`raise lever`)**: 放置すると 15 ターンごとに船が暗礁へ流され (`SHIP-LOC == 10`) 難破します。
3. **必須アイテム回収**: `CREWS-QUARTERS` の **割れた鏡 (`MIRROR`)** と **ラウダナムの小瓶 (`BOTTLE`)**、`GALLEY` の **短剣 (`DAGGER`)**、`QUARTERDECK` の樽底の **塩漬け豚肉 (`PORK`)**。
   - **コマンド注意**: 小瓶を絞る動詞は `squeeze` ではなく **`wring`** を使います（例: `wring bottle on pork`）。

### 3.3 島・屋敷での注意点
- **Lafond の誘いには必ず `yes`**: 舞踏会で Lafond に `"Will you dance?"` と聞かれた際、`no` や無視をすると 2 ターン後に父が殺され、主人公も自害してゲームオーバー (`H-JIGS-UP`) になります。
- **隠し扉 (`PORTRAIT`) は必ず閉める**: `LIBRARY` の隠し扉を開けたまま `I-SUMMONS`（父に会ってから 15 ターン後）を迎えると、執事に見つかって即ゲームオーバー (`FWTD`) になります。
- **父は眠ったワニを起こす**: `ANTEROOM` のワニを薬入り豚肉で眠らせたりガーターで口を縛ったりしても、父を連れて通ると父がワニを撫でて起こしてしまいます。終盤に再び地下牢へ行く際は、海賊の襲撃 (`I-PIRATE-RESCUE`) で同行する **Cookie** にワニの相手をさせて通過します。
- **ブローチの呼称**: Jamison からもらう宝飾品は `jewel` ではなく **`brooch`**（または `pin` / `clasp`）と呼びます（例: `unlock manacles with brooch`）。

### 3.4 Python 変換版 (`out/plunderedhearts`) における既知の実装上の注意
`out/plunderedhearts/plundered.py` を実機テストした際、以下の 2 点の特異挙動を確認しています（原作 ZIL のバグおよび ZilPy テーブル生成仕様に起因）。
1. **`V?POUR` を呼ぶコマンドのクラッシュ**: `pour wine in blue glass` や `fill blue glass with wine`（内部で `V?POUR` を呼ぶ）を実行すると、`PREACTIONS` テーブルの範囲外参照 (`ZilError: table index 352 out of range`) で終了します。
2. **原作 ZIL の `LAFOND-LOOKING` バグ (`island.zil:1949`)**: Lafond の寝室で `LAFOND-CTR == 6`（`"Which glass was mine?"` の段階）まで進めると `ZG.LAFOND_LOOKING = True` が立ちますが、`SPICES-F` 側が `<SET LAFOND-LOOKING <>>`（`SETG` 漏れ）のため、胡椒を吹きかけても監視フラグが解除されず部屋から出られなくなります。

---

## 4. ステップ別攻略ウォークスルー（最良エンド Rank 4 ルート）

### Phase 1: プロローグ (*Lafond Deux* → *Helena Louise*)
1. `[Press RETURN or ENTER to begin.]` → `Enter`
2. `CABIN` 開始:
   ```text
   get up
   open coffer
   take invite
   ```
3. `z` を繰り返して Crulley の侵入と Jamison の救出を待つ（手紙 `LETTER` を受け取り、ドアが開く）。
4. `e` (`DEUX-DECK`) → `z` (`I-END-PROLOGUE`) → `Enter`。

### Phase 2: 海賊船の探索と脱出 (*Helena Louise*)
1. `CAPT-QUARTERS` 開始（2 日後）:
   ```text
   get up
   z / z / z          (Jamison が部屋を出て行くまで待つ)
   take coffer
   throw coffer through window   (+1 点: 窓が割れ、出窓 Ledge に乗れるようになる)
   ```
2. 男装と布切れの準備:
   ```text
   n                  (Landing)
   open cupboard
   in                 (Sleeping Cupboard)
   examine pile       (+1 点: pants と shirt が出現)
   remove dress
   wear pants
   wear shirt         (+1 点: 男装完了)
   rip dress          (rag を作る)
   take rag
   out                (Landing)
   s                  (Captain's Quarters)
   ```
3. 縄梯子から甲板へ:
   ```text
   enter ledge
   climb ladder       (On the Ladder)
   u / u / u / u      (4 回登ると Poop に出る)
   n                  (Quarterdeck)
   n                  (Main Deck)
   soak rag in water barrel
   open hatch
   d                  (Hold)
   throw rag over gate (+1 点: 導火線を消火)
   ```
4. 道具回収・投錨・樽での脱出:
   ```text
   n                  (Crew's Quarters)
   take mirror
   take bottle        (+1 点: ラウダナム入手)
   s                  (Hold)
   u                  (Main Deck)
   n                  (Forecastle)
   in                 (Galley)
   take dagger
   out                (Forecastle)
   raise lever        (+1 点: 錨を落とし座礁を防止)
   s                  (Main Deck)
   s                  (Quarterdeck)
   enter cask
   take pork
   wring bottle on pork   (豚肉にラウダナムを染み込ませる)
   cut line with dagger   (+1 点: 海へ落下)
   z / z / z          (海流で Shallows へ漂着)
   out                (Shallows)
   w                  (Beach)
   ```

### Phase 3: St. Sinistra 島と舞踏会への潜入
1. Lucy からガーターを受け取り、屋敷の寝室で着替える:
   ```text
   n                  (Lawn)
   w                  (Forest)
   n                  (Trade Entrance)
   in                 (Kitchen)
   z / z              (Lucy が話しかけ、garter が出現)
   take garter
   w                  (Trade Entrance)
   s                  (Forest)
   ne                 (Clearing)
   climb vine         (Bedroom)
   remove pants
   remove shirt
   wear gown          (+1 点: 夜会服着用)
   ```
2. 舞踏会で Jamison・Lafond と踊る:
   ```text
   n                  (Upstairs Hall)
   e                  (Stair Landing)
   d                  (Foyer)
   give banknote to butler   (+1 点: 執事を買収)
   s                  (Ballroom: Jamison とのダンスが始まる)
   z / z / z / z / z  (ダンス終了後、Lafond が "Will you dance?" と尋ねる)
   yes                (必須! 拒否すると父が殺される)
   z / z / z          (Lafond とのダンス終了、+1 点)
   ```

### Phase 4: 東翼の秘密通路と父との再会
1. テーブルの下を抜けて書斎へ:
   ```text
   e                  (Supper Room)
   n                  (East Hallway: ロングテーブルの下を通過)
   n                  (Library)
   read treatise      (+1 点: 本を傾ける)
   take hat
   push knob          (隠し機構を解除)
   press st. sinistra on globe   (+1 点: 肖像画が開く)
   ```
2. 地下牢の鍵・火薬・ワニ突破・父の救出:
   ```text
   n                  (Stairwell)
   d                  (Bottom of Stairwell)
   e                  (North Passage)
   e                  (Guard's Bunkroom)
   take large key     (+1 点)
   take horn          (火薬入れ)
   w / w              (Bottom of Stairwell)
   s                  (Anteroom)
   throw pork at croc
   z / z / z          (I-CROC-SLEEPS 発火、+1 点)
   put garter on croc (任意: 猿轡もできるが父が外す)
   s                  (Dungeon)
   w                  (Corner)
   unlock iron door with large key
   open iron door
   n                  (Cell: 父と再会 +1 点、I-SUMMONS 15 ターン開始)
   ```
3. 父を書斎の窓から逃がし、肖像画を閉める:
   ```text
   s / e / n / n / u / s   (Library へ戻る。父が窓から脱出)
   close portrait          (必須! 開けたままだと I-SUMMONS で即死)
   ```

### Phase 5: Lafond の寝室〜地下牢の Jamison 救出〜浜辺の決着
1. 執事の呼出し (`I-SUMMONS`) を受けて Lafond の寝室へ:
   - `Foyer` 等で数ターン待ち、`I-SUMMONS` 発火後に `u` → `e` → `open ornate door` → `n` (`Lafond's Bedroom`, +1 点)。
   - `z` (ワインが注がれる) → `drink from blue glass` (Jamison 乱入・捕縛イベント発生)。
   - 2 ターン待ち、執事がトレイ (`SPICES`) を運んできたら `take spices` → `blow spices at lafond` (+1 点: Lafond 退室)。
   - `point mirror at ship` (+1 点: 海賊船へ合図、`I-PIRATE-RESCUE` 6 ターン後)。
   - 執事を薬入りワインで眠らせる（+1 点、ZIL 仕様上は `blue glass` 等にワインとラウダナムを入れて執事に渡す）。
2. 地下牢で Jamison を救出:
   - 海賊の襲撃開始後、`Library` で `press st. sinistra on globe` → `n` → `d` → `s` (`Anteroom`: Cookie がワニと戦う) → `s` (`Dungeon`)。
   - `take rapier` → `hit crulley with rapier` (+1 点: Crulley を井戸へ落とす)。
   - `unlock manacles with brooch` (+1 点: Jamison 解放)。
   - `wave salts at hero` (+1 点: Jamison 蘇生、Lafond との決闘 `I-DUEL` へ)。
3. バルコニーからの体当たりと浜辺の決着:
   - `Gallery` へ戻り、`untie rope` → `swing on rope` (+1 点: Lafond を気絶させる)。
   - `s` (`Veranda`) → `d` (`Lawn`) → `d` (`Beach`) へ移動し、`I-ENDGAME` 進行を待つ。
   - Lafond が崖上から銃を落とし、Jamison が Lafond との決闘を申し出たら `yes`。
   - `take pistol` → `load pistol with powder` (+1 点)。
   - Jamison が Lafond を倒した後、Crulley がピストルを構えて狙う段階で **`shoot crulley`** (+1 点) → **Rank 4: "Happily Ever After" (25/25 点)** 達成！
