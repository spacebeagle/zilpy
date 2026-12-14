# Ballyhoo ゲームプレイ解説（LLM 攻略用リファレンス）

対象: `ballyhoo/`（Infocom *Ballyhoo* の ZIL ソース）および ZilPy で変換した `out/ballyhoo/m4.py`（Python 版、`out/ballyhoo` ディレクトリで `python m4.py` として実行）。

---

## 1. ゲームの目的と勝利条件

1. 閉園後の寂れたサーカス「Spangleland」に居残った一般客として、園長 **Munrab** の娘 **Chelsea** の誘拐事件の証拠をすべて集め、彼女を救出する。
2. 全 **20 個のイベント**（各 10 点、合計 **200 点**）を達成し、終盤のクライマックス（`END-GAME`）で安全ネットを張らせ、綱の上のゴリラ **Mahler** から Chelsea を救い出して生還すればクリア（`I-END-GAME`, `outside.zil:3716`）。

---

## 2. 得点の内訳（確認済み、全 20 × 10 点 = 200 点）

*Ballyhoo* には `VALUE`/`TVALUE` による拾得・収納点がなく、すべてイベント達成時に `SCORE + 10` が加算されます。

| # | タイミング / 条件 | 点 | 該当ルーチン |
|---|---|---:|---|
| 1 | `UNDER-STANDS` のゴミ (`GARBAGE`) を漁り `TICKET` を見つける | 10 | `GARBAGE-F` |
| 2 | 催眠術の観客席 (`STANDS-ROOM`) で売り子に `$1.85` 払い、現実で売り子と会話後、再度催眠で `LOST-MONEY-LOC` に到達する | 10 | `STANDS-ROOM-F` |
| 3 | `FAT-WEST`/`FAT-EAST` で太った女性から `RADIO` を入手する (`take radio`) | 10 | `V-TAKE` |
| 4 | `PROP-ROOM` からキャンバスのひだ (`CANVAS`) を通り抜けて `WEST-CAMP` へ出る | 10 | `CANVAS-F` |
| 5 | 解除したネズミ捕り＋チーズで誘い出した `MOUSE` を `BUCKET` で生け捕りにする | 10 | `MOUSE-F` |
| 6 | `MEN` で `MOUSE` を使って象 (`BULL`) を追い払う | 10 | `I-BULL` |
| 7 | 風船のヘリウムを吸った状態で警備員 (`GUARD`) に話しかける | 10 | `GUARD-F` |
| 8 | エレファントテント上 (`ON-TENT`) で電気プロッド (`PROD`) を押し返す | 10 | `PROD-F` |
| 9 | `WEST-CAMP` で `MASK` のみ着用し、`WARPED-DOOR` をノックして開けさせる | 10 | `WARPED-DOOR-F` |
| 10 | `NOOK` で `TICKET` を `BLUE-DOOR` の下に差し込む（`CLOWN-COUNTER == 7` 後） | 10 | `BLUE-DOOR-F` |
| 11 | `ROUST-ROOM`（または `NOOK`）で `POLE` を使い壁の鍵 (`KEY`) を取る | 10 | `TAKE-WITH-POLE?` |
| 12 | `RADIO` (1170kHz) をカセットに録音し、`APE-ROOM` で `HEADPHONES` をゴリラに渡す | 10 | `APE-F` |
| 13 | 綱渡り (`TIGHTROPE-ROOM`) で対岸の `PLATFORM-2` に初めて到達する | 10 | `PLATFORM-RETURN` |
| 14 | `OFFICE`（白いワゴン内部）に初めて入る | 10 | `OFFICE-F` |
| 15 | `EAST-CAMP` で 5 つの証拠＋本名 (`EDDIE`) を突きつけてチャックルズ (`JOEY`) を撃退する | 10 | `JOEY-SCARED?` |
| 16 | `DEN` でライオンを隔離後、ライオン台 (`STAND`) を持ち上げて `CASE` を取る | 10 | `STAND-F` |
| 17 | `BOUDOIR` で警備員が触れた後の `CASE` を使い、`ANDREW`/`JENNY` を問い詰める | 10 | `SPILL-BEANS?` |
| 18 | `TAMER-ROOM` で `THUMB` と協力して `GIRL` (Chelsea) を抱き上げる (`take girl`) | 10 | `GIRL-F` |
| 19 | 終盤の `RING` で拍手 (`clap`) して `JIM` に催眠をかけ、ネットを張らせる | 10 | `JIM-F` |
| 20 | 綱の上 (`ON-ROPE == 5`) で WPDL (1170kHz + 寄付電話後) を流してゴリラから少女を救う | 10 | `ACROSS-ROPE` |
| **合計** | | **200** | |

---

## 3. 基本システムと注意点

### 3.1 所持金と通貨パーサー
- 初期所持金は **$12.81** (`POCKET-CHANGE = 1281` セント)。
- `$1.85` や `185 cents` のような金額指定をパーサーが直接解釈できます。

### 3.2 マスクとヘリウムの特殊仕様
- `MASK` を着用中 (`wear mask`) は会話動詞（`ask`, `tell`, `hello` 等）がすべて「マスクで声がくぐもる」として無効になります (`PROTAGONIST-HACK-F`)。
- `BALLOON` の口を解き (`untie balloon`)、中のヘリウムを吸う (`inhale helium`) と短時間だけ `I-HELIUM` が有効になり、警備員 `GUARD` に話しかけると小人 Malcom と誤認して改札 (`TURNSTILE`) を開けてくれます。

### 3.3 絶対避けるべきソフトロック・即死
| 危険行為 | 結果・回避方法 |
|---|---|
| **ネズミ捕りをセットしたまま放置** | `TRAP` がセット状態 (`not RMUNGBIT`) でチーズを入れて `PROP-ROOM` に置くと、2 回目の入室時にネズミが圧死 (`DEAD-MOUSE`) し**クリア不能**になる。必ず `TRAP` を一度手で触って作動させ（解除状態 `RMUNGBIT` にし、軽い悪態 `hell` 等を 2 回言って痛みをやり過ごす）、その状態でチーズを入れて `PROP-ROOM` に置き、2 回出入りして生きている `MOUSE` を `BUCKET` で捕獲すること。 |
| **`CLOWN-ALLEY` で長居・マスク外し・ドア開けっ放し** | `WARPED-DOOR` を開けたまま 6 ターン経過、または `MASK` を外す等すると `UNMASK` が発動して永久に追い出される。入ったらすぐ `close door` し、`ash` を調べて `SCRAP` を取り、7 ターン目 (`CLOWN-COUNTER == 7`) の独り言を聞いてから出る。 |
| **ライオンの隔離ミス** | `ELSIE` が `CHUTE` にいる間に `GRATE` を開けると即死 (`JIGS-UP(2)`)。`MEAT` を `CHUTE` に投げ込んでライオン 2 頭が `CHUTE` に入った後、`GRATE` を閉じる。 |
| **テント上 (`ON-TENT`) での遅れ** | `I-POKE` 中に 3 回以上動かず突かれるか、`PROD` を掴んでぐずつくと感電死。`PROD` が出たらすぐ `push prod` 等で押し返す。 |
| **ゴリラの怒り** | `APE-ROOM` で 7 ターン経過、またはクラシック再生中に `HEADPHONES` を奪うと即死。 |

---

## 4. 攻略チャート（推奨手順）

### フェーズ 1: チケット入手と観客席の記憶（`WINGS` 〜 `UNDER-STANDS` 〜 `PARLOR`）
1. `WINGS` から `s` (`CON-AREA`) → `w` (`BESIDE-BIGTOP`) で `MASK` を拾う（まだ被らない）。`e` → `s` (`NEAR-WAGON`) で `POLE` を取る。
2. `n` → `n` → `n` (`MIDWEST`) → `n` (`UNDER-STANDS`) で `search garbage` → **`TICKET` 入手 (+10)**。
3. `s` → `e` (`MID`) → `n` (`PARLOR`) に入り、`give ticket to hyp` で 1 回目の催眠 (`DREAM`) へ。
4. `STANDS-ROOM` で `stand up` し、東・下方向へ移動して `TLOC == 12` で売り子に `$1.85` を払う（`give $1.85 to hawker`）。その後 `wake up`（または現実に戻る行動）で目覚める。
5. `s` → `w` → `s` (`WINGS`) へ行き、本物の `HAWKER` に話しかける (`ask hawker about granola`)。
6. 再び `PARLOR` へ戻り、`give ticket to hyp` で 2 回目の催眠に入り、先ほどお金を払った位置 (`TLOC == 12`) へ移動 → **記憶が蘇り覚醒 (+10)**。
7. `UNDER-STANDS` に戻り `search garbage` → **`GRANOLA` 入手**。

### フェーズ 2: ラジオ入手と小道具テントの盗聴
1. `MID` → `e` (`MIDEAST`) → `n` (`FAT-WEST`)。`give granola to fat` → `hello fat` で彼女が手を差し出す。
2. `shake hand`（または `take hand` → `shake hand`）すると彼女が反対側にラジオを落とす。`ne` (`FAT-EAST`) へ回り込み、`take radio` → **`RADIO` 入手 (+10)**。同部屋の `STOOL` も必要に応じて回収。
3. `BOUDOIR` (`MID` の南) や `CLOSET` (`MEN` 付近) 周辺も確認しつつ、`CON-AREA` → `sw` (`BACK-YARD`) → `w` (`PROP-ROOM`) へ入る。
4. `I-MEET` が始まるので、`hide behind taft` でタフト大統領像の陰に隠れ、**Munrab と探偵の密談が終わるまで `z` (wait) で最後まで聴く**（途中で動かない）。
5. 終了後、南の `CANVAS` のひだを通り抜ける (`walk through canvas` / `s`) → **`WEST-CAMP` へ到達 (+10)**。再び `PROP-ROOM` に戻ると `TRAP` が出現している。

### フェーズ 3: ネズミ生け捕りと象の撃退・改札突破
1. `PROP-ROOM` の `TRAP` を**素手で触って作動させ（解除状態にし）**、`I-CURSE` 中に `ouch` / `darn` 等を 2 回入力して痛みを収める。
2. `TRAP` に `CHEESE` が入った状態（解除済み）で `drop trap` し、部屋を 2 回出入りすると生きた `MOUSE` が現れる。
3. （先に `ROUST-ROOM` や `MEN` 方面で `BUCKET` を入手しておき）`catch mouse with bucket` → **`MOUSE` 生け捕り (+10)**。
4. `MEN` へ行き、`show mouse to bull` / `give mouse to bull` で象を怯えさせ、2 ターン後に象が南西のフェンスを破って逃走 → **(+10)**。
5. `RING` の `PLATFORM-1` から綱を渡って `PLATFORM-2` へ到達 → **(+10)** し、`BALLOON` を入手。
6. `BACK-YARD` で `untie balloon` → `inhale helium` → `ask guard about turnstile`（または話しかける）→ **警備員が改札を開ける (+10)**。

### フェーズ 4: ピエロのトレーラー潜入とブルー ルーム〜ゴリラ鎮静化
1. 持ち物から `DRESS` と `SHAWL` を脱いだ状態で **`wear mask` だけをして** `WEST-CAMP` の `WARPED-DOOR` を `knock on door` → **チャックルズが扉を開ける (+10)**。
2. `CLOWN-ALLEY` に入ったらすぐ **`close door`**。`LOWER` の `TRAY` にある `ASH` を調べて **`SCRAP` を入手**。そのまま `z` で 7 ターン目 (`CLOWN-COUNTER == 7`) の「NOOK の青い扉の下にチケットを通す」という独り言を聞いてから出る。
3. `NOOK` に戻り、`put ticket under blue door` → **(+10)**。裏口 (`BLUE-ROOM`) に入れるようになる。
4. （途中の `ON-CAGE` → `ON-TENT` で `PROD` を押し返して **(+10)**、`LADDER` 関連も回収。）
5. `ROUST-ROOM`（または `NOOK`）で `POLE` を使い、壁の **`KEY` を取る (+10)**。`HEADPHONES` と `BUCKET`（中の `MEAT`）も回収。
6. `RADIO` を ON (`turn on radio`) にして `tune radio to 1170`（WPDL 局のクラシック）。`HEADPHONES` を再生/録音位置に合わせて `record headphones` し、クラシック音楽を録音する。
7. `APE-ROOM` に入り、`play headphones` してから `give headphones to ape` → **ゴリラが鎮静化し (+10)**、中から探偵が逃げて **`NOTE` と `TRADE-CARD` を落とす**。

### フェーズ 5: 事務所・チャックルズ撃退・ライオン・少女救出
1. `NEAR-WAGON` の屋根 (`ON-WAGON`) 等から `OFFICE`（白いワゴン内）へ侵入 → **(+10)**。机 (`DESK`) から **`SHEET` を入手**し、メモ類を調べてチャックルズの本名（**Eddie Smaldone**）を把握する。
2. `EAST-CAMP` でチャックルズ (`JOEY`) に **`NOTE`, `SHEET`, `SCRAP`, `TRADE-CARD`, `RIBBON`（`APE-ROOM` で入手）の 5 点をすべて見せ、本名 `Eddie` で呼びかける** → **チャックルズ撃退 (+10)**。
3. `RING` / `DEN` で `MEAT` を `CHUTE` に投げ入れ、ライオン 2 頭が `CHUTE` に入ったら `GRATE` を閉じる。`STAND` を持ち上げて **`CASE` を入手 (+10)**。
4. `GUARD` に `CASE` を見せる/触れさせ (`GUARD-FELT-CASE = True`)、その後 `BOUDOIR` で `ANDREW` / `JENNY` に `CASE` を突きつける → **Andrew の悪事が露見 (+10)**。
5. `EAST-CAMP` の `TAMER-ROOM`（Katzenjammer のトレーラー）に入り、床下 (`CRAWL-SPACE`) から小人 `THUMB` が押し上げてくれた少女を `take girl` → **Chelsea 救出 (+10)**。

### フェーズ 6: クライマックス（綱渡り＆ WPDL 寄付電話）
1. 少女を連れて `NEAR-WAGON` へ戻ると `I-GIRL` が発動し、Munrab の誤認と銃声でゴリラが再び暴走して少女を綱の上へさらう（`END-GAME = True`）。
2. `RING` へ行き、`HEADPHONES` スロット 3〜4 のサブリミナル効果により **`clap`** を入力して `JIM` を催眠し、`jim, put net under tightrope` → **(+10)**。
3. `RADIO`（ON, `1170` kHz）を持って `PLATFORM-1` から綱 (`TIGHTROPE-ROOM`) へ進み、`I-TREMBLE` が出たら `lean north` / `lean south` で耐えつつ進む。
4. 途中（`ON-ROPE` 3〜4）で WPDL 局が寄付金募集のためクラシックを中断する。一度 `w` で `PLATFORM-1` へ引き返し、`OFFICE` へ行って **`phone WPDL`**（または `phone 1170`）で寄付を完了する (`CALLED-STATION = True`)。
5. 再び `PLATFORM-1` から綱を渡り、ゴリラの手前 (`ON-ROPE == 5`) に到達すると、音楽を聴いたゴリラが少女をネットへ落とし、主人公はワイヤーに宙吊り (`LEFT-HANGING`) となる → **(+10, 計 200/200 点)**。数ターン待つと団員全員の喝采の中でネットに受け止められ、ゲームクリアとなる。
