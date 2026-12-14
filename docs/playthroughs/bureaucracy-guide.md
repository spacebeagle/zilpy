# Bureaucracy ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `bureaucracy/`（Infocom *Bureaucracy* の ZIL ソース）と、それを ZilPy で変換した `out/bureaucracy/b.py`（Python 版、`out/bureaucracy` ディレクトリで `python b.py` として実行）。

このファイルは生成コード（`out/bureaucracy/*.py`）の読解・解析を元に作成しています。プレイ中にゲーム出力と細部が食い違う場合は、実際のゲーム出力を正とすること。

---

## 1. ゲームの目的と勝利条件

1. 引っ越し直後の自宅から出発し、誤配郵便の回収・銀行取引・飛行機への搭乗・墜落脱出・ザラガサの部族との交渉・対数迷路の突破を経て、黒幕（オタク / `NERD`）が潜む秘密基地 (`IN-COMPLEX`) へ到達する。
2. 基地内の端子 (`MPLUG`) から Boysenberry コンピュータをメインフレーム **DVH2** に接続し、**`PLANE.EXE` を実行して帰還機を召喚** しつつ、ハッキング中のオタクに自己破壊プログラム **`DVH2.HAK`** を踏ませてメインフレームを破壊する (`COMPUTER-DEAD? = True`)。
3. 滑走路 (`LANDING-STRIP`) から DC-3 機で帰国し、自宅 (`FROOM`) に届いた銀行頭取からの謝罪の手紙 (`END-MAIL`) を読むとクリア（満点 **21 / 21 点**）。

### 絶対に守るべきこと（確認済み）

| 事項 | 理由 |
|---|---|
| **血圧 (`BP`) を上げすぎない** | 初期値 `120/80`。ミスや聞き返し失敗 (`P-OFLAG`) で上昇し、連続上昇すると加速度的に悪化する。**収縮期 `> 230` かつ 拡張期 `> 130` で脳出血により即死** (`UPDATE-BP`) |
| **こまめに `save`** | オタク (`I-NERD`) の出現やタクシー待ち、迷路、DVH2 ハッキングなど時間・確率・ミス即死が絡む場面が多い |
| **老婦人 (`MATRON`) の前に不用意に出ない** | `TROPHY-ROOM` で見つかると象撃ち銃で即死 (`I-ROBBERS`)。裏口 (`IN-ALLEY` → `BEHIND-MANSION` → `IN-PORCH`) を使う |
| **パラシュートの紐を切らない・未装着で飛び降りない** | 即死。墜落危機後に客室乗務員へ `ask attendant for stinglai` で正規取得・装着して飛び降りる |
| **`CARD-ROOM` の内側から `ODD-GATE` を閉めない** | 外から開けられなくなり脱出不能で死亡 (`ODD-GATE-F`) |
| **DVH2 でターゲットを単に `DELETE` しない** | `DVH2.HAK` をターゲット名へ `COPY` / `RENAME` して踏ませないと、フロンガス室送り (`SECURITY-COMES`) で即死する |
| **必ず `PLANE.EXE` 実行＆メインフレーム破壊の両方を済ませる** | `PLANE.EXE` 未実行だと滑走路で 7 ターン後に死亡。メインフレーム未破壊で乗ると航法装置が乗っ取られて墜落死 |

---

## 2. 得点の内訳（確認済み、満点 `MAX-GAME-SCORE` = 21）

| 条件 | 点 | 該当箇所 |
|---|---:|---|
| 銀行 (`BANK`) で初めて現金を引き出す (`BANK-SCORED?`) | 1 | `bank.py:1085` |
| 誤配郵便の束から `ENVELOPE`（と破損した `BOSS-CHECK`）を見つける | 1 | `verbs.py:4276` |
| 書店 (`BSTORE`) の店員とソフトウェアを交換する | 1 | `things.py:764` |
| 書店の店員から `RECIPE` カートリッジを受け取る | 1 | `people.py:224` |
| 食堂 (`DINER`) で食事を摂り空腹 (`I-HUNGER`) を解消する | 1 | `things.py:1706` |
| 旅行代理店 (`AGENCY`) で手紙を見せ `TICKET` を受け取る | 1 | `people.py:560` |
| 空港の Air Zalagasa 窓口で直行便 (`direct`) の `ZTICKET` に交換する | 1 | `nnairport.py:1323` または `1678` |
| 空港の柱の上で赤・黒の配線をショートさせ Muzak を止める | 1 | `nnairport.py:2230` |
| 管制塔 (`IN-TOWER`) のコンソールで 42 便を呼び戻す (`FLIGHT-RECALLED?`) | 1 | `nnairport.py:3074` |
| XXJet 機上でパラシュート (`CHUTE`) を装着する／着けて外へ出る | 1 | `xxjet.py:3576` または `3779` |
| パラシュートでザラガサの木 (`IN-TREE`) へ無事着地する | 1 | `xxjet.py:3604` |
| 鍋の中で `RECIPE` を実行し部族から `RANDOM-CARTRIDGE` を得る | 1 | `zalagasa.py:220` |
| `ODD-GATE` の 3 本ハンドルパズルを解いて開く | 1 | `zalagasa.py:374` |
| 対数迷路 (`MAZE-ROOM`) を突破し `IN-COMPLEX` に入る | 2 | `maze.py:239` |
| DVH2 メインフレームを自爆させる (`I-COMPUTER-DIES`) | 1 | `computer.py:1244` |
| 帰還機 DC-3 で無事帰国する (`I-PLANE-ARRIVES`) | 2 | `maze.py:776` |
| 自宅 (`FROOM`) で銀行からの謝罪状 (`END-MAIL`) を読む | 1 | `maze.py:829` |
| **合計** | **21** | |

※ 注: `nnairport.py:1323` と `1678` は同じ Air Zalagasa 窓口での交換ルート（一方は即答、一方はノンストップ価格提示後）であり、ゲーム内で到達する総和は 21 点となります。

---

## 3. 基本システム（確認済み）

### 冒頭の申請書 (`DO-FORM?` / `FILL-FORM`)
- 起動時に `RESTORE` 以外（改行のみ等）を入力すると「ソフトウェアライセンス申請書」(`LICENSE-FORM`, 全 14 項目) が始まる。
- 1 キー入力 (`INPUT(1)`) 方式で、`^` で前の項目に戻れる。ただし入力ミス (`FERROR`) をするたびに `FERROR-COUNT` が増え、ゲーム開始時の血圧がその分だけ上昇する。
- デバッグ・再走用に冒頭プロンプトで `quickly` または `q` と打つとフォームをスキップしてデフォルト値（`Random Q Chomper`, `69 Mandalay, Newton, MA`）で即開始できる。

### 血圧 (`BP`) と空腹 (`HUNGER`)
- 初期血圧 `120/80`。苛立つ出来事（銀行や窓口でのたらい回し、聞き返し失敗等）で上昇する。
- 何もせず `wait` すると `I-BLOOD-PRESSURE` により少しずつ `120/80` へ自然回復する。
- `I-HUNGER` は毎ターン進行し、銀行で出金すると一気に空腹度 `180` に跳ね上がる。食堂 (`DINER`) で食事をすると解消し `+1` 点。

### オタク (`I-NERD`)
- `NO-NERD` フラグのない屋外・部屋で毎ターン **6% の確率** で出現し、毎回ランダムなガラクタ（`universal accessory` 等）を売りつけてくる。基本は無視して移動してよい。

---

## 4. 重要パズル別メカニズム（確認済み）

### ① 4 か所の誤配郵便と `BOSS-CHECK`
- あなたの郵便物は近隣の 4 か所（`OUTSIDE-FARM` の餌桶 `TROUGH`、`IN-PORCH` の止まり木の下 `UNDER-PERCH`、`IN-FLAT` の `MOUSYMAIL`、`IN-FORT` の `PARAMAIL`）に誤配されている。
- 各所の郵便を調べると `MAILING-LIST`（`MAGAZINE`, `FLYER`, `COUPON`, `ENVELOPE`）から 1 つずつ回収でき、`ENVELOPE` を見つけた時点で `+1` 点（ただし給料小切手 `BOSS-CHECK` は常に破れたり濡れたりして使用不能）。
- **ハック**: `LEAFLET`（自宅郵便受け）を `IN-FLAT` の `MOUSY` に見せる/渡すと切手欲しさに交換で `MOUSYMAIL` を取れる。

### ② 銀行 (`BANK`) とタクシー (`CAB`)
- 銀行の出金窓口で出金伝票 (`WFORM`) を記入し、身分証 (`BEEZER` カードや `VISA` パスポート) と共に提示すると現金 (`MONEY`) を引き出せる（最低残高 $10 を残す必要あり）。
- タクシーは公衆電話や街中で呼び、`LAST-NAME`（申請書の姓）を名乗る。乗車の際に運転手へ身分証を見せ、空港着後に **最低 `$17.50`**（チップ込みで `$19.51` 以上だと好意的）を支払う。

### ③ 空港の配線ショートと管制塔 (`nnairport.py`)
1. Air Zalagasa 窓口 (`ZALAGASA-DESK`) で `TICKET` を見せ、`direct`（ザラガサ経由直行便）を選んで `ZTICKET` を受け取る（直後に 42 便は出発してしまう）。
2. `ZALAGASA-CONCOURSE` から `up` で柱 (`PILLAR-A` → `PILLAR-B`) へ登る。
3. スピーカー (`SPEAKER`) から `BWIRE`（黒線）と `RWIRE`（赤線）を外して互いに接触させる (`touch wires together` / `connect bwire to rwire`) と、全館の Muzak がショートして停止（`+1` 点）。
4. 格子 (`GRATE`) を開けて `DUCT` → `TOWER-DUCT` → `TOWER-GRATE` を開けて `IN-TOWER` へ入り、管制塔コンソール (`CONSOLE`) を操作して 42 便を呼び戻す（`+1` 点）。

### ④ XXJet 墜落脱出 (`xxjet.py`)
- 搭乗して席に着き、機体が異常事態 (`CRASH-COMING?`) に陥ったら、呼び出しボタン等から客室乗務員 (`FLIGHT-ATTENDANT`) に **`ask attendant for stinglai`**（機内誌等にある緊急暗号）と尋ねる。
- 仲間だと誤認した乗務員がパラシュート (`CHUTE`) を背中に装着してくれる（`+1` 点）。その後ハッチから外へ出て飛び降りると、ザラガサの木 (`IN-TREE`) へ着地する（`+1` 点）。

### ⑤ ザラガサの部族 (`zalagasa.py`)
- 木から降りて鍋 (`IN-POT`) に落ちたら、書店の店員から交換で手に入れておいた **`RECIPE`** カートリッジを `COMPUTER` に差し込んで実行する。
- 部族（実は全員 Z-BUG 会員）が熱狂して鍋から解放され、お礼に通信用 **`RANDOM-CARTRIDGE`** とオタクの住所録 (`ABOOK`) をくれる（`+1` 点）。

### ⑥ 3 本ハンドル扉 (`ODD-GATE`, `zalagasa.py:385`)
- `IN-CLEARING` の扉に貼られた看板には **`010 / 100 / 001 / 111`** と書かれている。
- 初期状態 `010` から、**2 本のハンドルを同時に動かす** 次の 3 手順で `111` にして解錠する（`+1` 点）：
  1. `pull left and middle handles` (`010` → `100`)
  2. `pull left and right handles` (`100` → `001`)
  3. `pull left and middle handles` (`001` → `111`)
  4. `open door`
- 奥の `CARD-ROOM` で磁気カードキー (`KEY`) を取る（**内側からドアを閉めないこと**）。

### ⑦ 対数迷路 (`MAZE-ROOM`, `maze.py:28-115`)
- `SAVE` しても部屋番号が毎回ランダム生成されるため無効。
- **解法**: 入室時に壁の数字 `N` をメモし、直前の部屋の数字 `N_prev` との差 **`(N - N_prev) % 10`**（下 1 桁）の方向へ進む：
  - `0`: `east`
  - `1`: `south`
  - `2`: `up`
  - `3`: `north`
  - `4`: `down`
  - `5`: `west`
- 初回ステップから数えて **`MAZE-STEPS = 6` 歩** すべて正解するとエアロック (`INNER-ROOM`) へ到達する（`KEY` で解錠して `IN-COMPLEX` へ、`+2` 点）。

### ⑧ DVH2 ハッキング (`computer.py`)
1. `IN-COMPLEX` にあるモジュラープラグ (`MPLUG`) を `COMPUTER` に繋ぐ (`plug mplug into computer`)。
2. ログイン入力：
   - `ID:` **`RANDOM-Q-HACKER`**
   - `PSSWD:` **`RAINBOW-TURTLE`**
3. まず **`RUN PLANE.EXE`** を実行して脱出用 DC-3 機を召喚する。
4. 画面上に `USER RQH ACCESSING <TARGET>` と表示される（あるいは `SETUP-NEXT-TARGET` で設定された現在ターゲットがある）間、**4 コマンド以内 (`COMMANDS-SINCE-START < 4`)** に **`COPY DVH2.HAK <TARGET>`**（または `RENAME`）で自己破壊ファイルをターゲット名に上書きする。
5. 5 コマンド目にオタクがそれを開いてメインフレームが自爆する (`I-COMPUTER-DIES`, `+1` 点)。
6. `UNDER-TRAP-DOOR` から `up` で `LANDING-STRIP` へ出て待機すると DC-3 機が到着し、帰国して自宅の `END-MAIL` を読めばクリア（`+2` 点 ＋ `+1` 点 ＝ **21 / 21 点**）。

---

## 5. ステップバイステップ攻略ルート（推奨手順）

1. **起動**: 申請書 (`LICENSE-FORM`) を記入（または `quickly` でスキップ）。
2. **自宅 (`FROOM` / `BROOM` / `OUTSIDE-HOUSE`)**:
   - `BROOM` の机 (`BTABLE`) から `VISA`（パスポート）、`LETTER`、`COMPUTER`、`ROMCASE`（中の `ECLIPSE`, `ADVENTURE`）、`HACKSAW` 等を回収。留守番電話 (`PLAYBACK-BUTTON`) を確認。
   - 外に出て `MAILBOX` から `LEAFLET` を取る。
3. **街の探索（郵便・書店・銀行・食堂・代理店）**:
   - **書店 (`BSTORE`)**: `ADVENTURE` を店員 (`CLERK`) に 2 回見せる/渡して `RECIPE` カートリッジに交換（計 `+2` 点）。
   - **アパート (`THALL` → `IN-FLAT`)**: `MOUSY` に `LEAFLET` を渡して `MOUSYMAIL` を回収。他 3 か所（`OUTSIDE-FARM`、`IN-PORCH`、`IN-FORT`）からも誤配郵便を回収し、`ENVELOPE`（`+1` 点）等を得る。
   - **銀行 (`BANK`)**: 窓口で出金フォーム (`WFORM`) と `BEEZER` / `VISA` を使い現金を引き出す（`+1` 点）。
   - **食堂 (`DINER`)**: `COUPON` や現金で食事を摂り空腹を解消（`+1` 点）。
   - **旅行代理店 (`AGENCY`)**: `AGENT` に `LETTER` を見せて `TICKET` を入手（`+1` 点）。
4. **空港へ移動 (`CAB`)**: タクシーを呼び、申請書の姓で名乗り `VISA` 等を見せて乗車。空港で `$17.50` 以上支払って降りる。
5. **空港 (`AIRPORT`)**:
   - `ZALAGASA-DESK` で `TICKET` を見せ、`direct` を選んで `ZTICKET` を入手（`+1` 点）。
   - 柱を登り (`PILLAR-A` → `PILLAR-B`)、赤・黒配線を外してショートさせ Muzak 停止（`+1` 点）。
   - `GRATE` → `DUCT` → `TOWER-DUCT` → `TOWER-GRATE` → `IN-TOWER` で管制塔コンソールを操作し 42 便を呼び戻す（`+1` 点）。
6. **XXJet 機内 (`xxjet.py`)**: 搭乗し、トラブル発生後に `ask attendant for stinglai` でパラシュート (`CHUTE`) を装着して外へ飛び降りる（`+2` 点）。
7. **ザラガサ (`zalagasa.py`)**: 木から鍋に落ちたら `RECIPE` を `COMPUTER` で実行（`+1` 点、`RANDOM-CARTRIDGE` 入手）。`IN-CLEARING` の `ODD-GATE` を 3 手順（`left+middle` → `left+right` → `left+middle`）で開け（`+1` 点）、`CARD-ROOM` で `KEY` を回収。
8. **対数迷路 (`MAZE-ROOM`)**: `(現在 - 前回) % 10` の法則で 6 歩突破し、`INNER-ROOM` → `IN-COMPLEX` へ（`+2` 点）。
9. **DVH2 ハッキング (`IN-COMPLEX`)**: `MPLUG` を `COMPUTER` に繋ぎ、`RANDOM-Q-HACKER` / `RAINBOW-TURTLE` でログイン。`RUN PLANE.EXE` 実行後、現ターゲットへ `DVH2.HAK` をコピーして自爆させる（`+1` 点）。
10. **帰還とエンディング**: `LANDING-STRIP` へ上がり DC-3 機で帰国（`+2` 点）。自宅 `FROOM` で `END-MAIL` を読んで勝利（`+1` 点、計 **21 / 21 点**）。

## 6. 実プレイで確かめた注意点（ZilPy、`ZILPY_RNG_SEED=1` で 21/21 点を確認）

通しのコマンド列は `tests/replay/bureaucracy.cmd`（`python tools/replay.py check bureaucracy` で再生できる）。

- **電話番号**: タクシーは `call 665-4436` で呼ぶ。元のソース（と同じフォルダの `b.z4`）の `DO-NUMBER?` は `-` を含む数を数と見なさず電話がつながらないため、ZilPy は変換時に補正する（`zilpy/compiletime/source_fixes.py` の `bureaucracy-do-number-phone`）。
- **タクシー**: 名前・行き先（`airport`）・通り（`main`）・番地（`12`）を答え、保留音が終わるまで待つ。家の前 (`12 Main`) で待ち、乗車時に `yes` → `show passport to driver` → 行き先確認に `yes`。空港で `give $20 to driver`（$17.50 以上）。
- **空港**: 入口は Omnia Gallia の入口（番号 N）から決まり、Air Zalagasa の入口は N が 3 以下なら 5、そうでなければ 1。案内板は当てにならない。入口で `east`/`west` で入口を移り `north` でコンコースに入る。窓口では列に並んで待ち（`@until clerk turns to you`）、`show ticket to clerk` → `direct`。
- **柱と配線**: コンコースで `up`、`up`、`pull black wire`、`pull red wire`、`touch black wire to red wire`。続けて `open grate`、`up`、`south`、`east`、`north`、`open grate`、`east` で管制塔。`controllers, deny request` で 42 便を呼び戻し、`west`、`down`、`west`、`north`、`down`×3 で搭乗。
- **機内**: 夕食は `chicken` → `yes` → `yes`（ザラガサ料理）。`take magazine`（機内誌）→ `stand up` → 8 列目へ `south`×5 → `show airline magazine to baby` → `sit in seat c` → `push light button`（ボタンの配線が入れ替わっていて、8C の照明ボタンが 2B の座席を倒し、3B の食事をつぶす）。電話に出て `yes`、`yes`、`no` で墜落を知る。後部で客室乗務員が来るのを待ち（`@until reluctant to leave`）、`attendant, stinglai ka'abi`。`lift handle`、`pull handle`、外に出たら `knock on hatch`、`pull ripcord`。木の上で `take off parachute`（鍋に落ちる）。
- **鍋**: `put recipe in computer`、`turn on computer`。
- **扉**: `out` → `turn left handle and middle handle`、`turn left handle and right handle`、`turn left handle and middle handle`、`open door`、`west`。持ち物が多いとカードを取れないので、不要品を捨ててから `take key-card`。
- **迷路**: 部屋の番号の差（今 − 前）の下 1 桁で方向が決まる（0 東・1 南・2 上・3 北・4 下・5 西）。最初の一歩はどちらでもよい。
- **エアロック**: `put key-card in airlock door` のあと、最高血圧が 140 以上になるまで `open airlock door` を繰り返す。
- **DVH2**: 西端で `plug plug into computer`、起動のキー入力（何でも）、`random-q-hacker`、`rainbow-turtle`、`run` → `plane.exe`（帰りの飛行機）。`dir` などで時間を送り、`USER RQH ABOUT TO USE xxx.HAK` が出たらすぐ `cop` → `dvh2.hak` → `xxx.hak` → `y`。その後数コマンドで DVH2 が止まる。
- **帰還**: `west`、`up` で滑走路、待つと DC-3 が来て帰国。`west`、`south`、`south`、`west` で家に入り `take letter`、`read letter`。