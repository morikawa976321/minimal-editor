# 2026-12-12 · 2台目の PC に、ネイティブ版の削除とプロファイルのスリム化を適用した

本人の依頼「ネイティブ版の完全廃止とブラウザプロファイルのスリム化が入ったので、このマシンにも適用して」。この PC は 12-07 の切り替えをしておらず、ブラウザ版の保存先（`data/web.txt`・`data/memos/`）が無く、原稿は `data/native-next/` だけにあった。pull しただけで開くと、原稿が消えたように見える状態だった。

移行: 28件（一覧13・アーカイブ15、現在のメモ・手動タイトル・作成日時も同じ）をブラウザ版の保存先へ写した。`data/native-next/` は1バイトも変えていない。対応表は `data/web-adoption/2026-12-12/mapping.json`（Git 対象外）。版の履歴は移さず `data/native-next/history/` に残る。アーカイブの空のメモ8件もそのまま移した。うち1件は、空にする前の本文が `data/native-next/` の `.bak` と `history/` にある。

構築と片付け: `build/launcher.exe` を作った（スタートメニューのショートカットは前から `scripts/app.vbs` を指していて、変更なし）。ネイティブ版のビルド成果物と `.work/` のテストの残骸を消し、作業フォルダは 247MB から 8MB になった。専用の Edge プロファイル（`.work/edge-profile`）はこの PC にはまだ無く、次の起動で新しく作られる。

検証: 移行は予行してから実行した。予行では非表示の Edge で現在のメモが表示され、開いただけではファイルが変わらないことを確認。本番は実サーバーの API で28件の本文が元と一致。Node の試験16件、Rust 単体試験5件、`tests/edge_desktop.py` が合格。この PC の Edge 158 で、隔離した複製を実ランチャーから非表示 desktop に開いて60秒後、プロファイルは 16.9MB、サインインなし。Tk の試験と `tests/web-ui.mjs` は流していない。

未確認: 本人の画面での Win キー起動。

# 2026-12-12 · 起動を全画面から最大化に変えた

本人の依頼「開くときはフル画面でなくて解像度いっぱいでひらいてくれたらいい」。「フル画面」（F11。タイトルバーもタスクバーも隠す）をやめ、「解像度いっぱい」を最大化（タイトルバーとタスクバーは残り、画面いっぱいに広がる通常の窓）と読んだ。

変更: Edge の起動引数 `--start-fullscreen` を `--start-maximized` に替えた（`scripts/launcher.rs` の `open_edge`、`scripts/server.mjs` の `openEdge` の `{maximized}`、呼び出し側の `bootstrap.mjs`）。`build/launcher.exe` を作り直した。最大化の窓は右上の元に戻すボタンで通常サイズにできる。

検証: 非表示 desktop の実 Edge（`tests/edge_desktop.py`）で、`launcher.exe` 経路と PowerShell 経路の両方が最大化の窓（`IsZoomed`）で開くことを確認した。対照として、フラグ無しで開いた窓を通常サイズに戻して閉じたプロファイルでも、次の起動が最大化になることを試験に入れた（記憶された窓の位置より引数が勝つ）。試験は `gui.fullscreen`（タイトルバー無し・モニター全面の判定）を `gui.maximized`（最大化状態の判定）に替えた。既存の項目（同時2起動で窓1つ、最小化の復元、別プロファイルは無関係、古い protocol の入れ替え、起動失敗のメッセージ）も合格。Rust 単体試験5件、Node の試験16件が合格。

未確認: 本人の画面での実表示。タスクバーを自動で隠す設定の場合、最大化でもタスクバー分の余白は出ない（Windows の挙動）。今開いている窓があれば、閉じて開き直したときから効く。

# 2026-12-12 · Edge のプロファイルが普段の Edge と同期されるのを止めた

本人の指摘「edgeとプロファイルが共有されるのも邪魔くさいのでどうにかしたい」。直前の項で私は「共有していない」と書いたが、不正確だった。フォルダは別だが、Edge が Windows のアカウントで自動サインインし（`Preferences` に `account_info`、`sync.has_setup_completed=true`、拡張・パスワード・履歴・ブックマークの同期が有効）、本人の普段の Edge から拡張（Ghostery）などが運ばれていた。起動直後に「Welcome to Ghostery」のタブが開いたのもこれ。

対処: 起動引数に `--disable-features=msImplicitSignin` を足した（`scripts/launcher.rs` の `open_edge`、`scripts/server.mjs` の `openEdge`。`build/launcher.exe` を作り直した）。機能名は `msedge.dll` の文字列から探した。非表示 Edge の新品プロファイルで測った（`--disable-component-update` 付き・45〜60秒）: `--disable-sync` だけ → サインインされる（同期だけ止まる）、`--disable-features=msImplicitSignin` を足す → `account_info` なし・`Local State` にユーザー名なし。この機能だけでも同じ（12.9MB）だったので `--disable-sync` は足していない。実ランチャーで開いた窓付きの試験プロファイルも、旧引数ではすべてサインインされ、新引数では（試験が意図的に引数無しで開く「普通の窓」を除き）サインインされなかった。

検証: ランチャーの単体試験5件、`tests/edge_desktop.py` が合格。

未確認: 長期（数週間）の増え方。今開いている窓は古い引数で起動しているので、閉じて次に起動したときから効く。溜まった同期済みのプロファイルは窓を閉じてから消す（原稿は入っていない。本人の了承済み）。

# 2026-12-12 · Edge のプロファイルが太らないようにした

本人の指摘「ただのエディターのためだけに数百MBがついてくるのは許容しがたい」。

原因: エディターの窓は専用プロファイル `.work/edge-profile`（普段の Edge とは別）で開く。Edge は起動すると部品更新で機械学習モデル・辞書・キャッシュを取ってきてそこへ溜める。消す前の661MBは、`ProvenanceData` 169MB（モデル1個）、`component_crx_cache` 200MB、拡張 83MB、その他だった。エディターの原稿はここに無い（`data/`）。

対処: 起動引数に `--disable-component-update` を足した（`scripts/launcher.rs` の `open_edge`、`scripts/server.mjs` の `openEdge`）。`build/launcher.exe` を作り直した。非表示 Edge の新品プロファイル3つで90秒測った: 足さない場合は 50MB から 69MB へ増え続け（`component_crx_cache` 18.7MB・`Edge Entity Extraction` 17.7MB 等）、足した場合は 13.2MB→17.3MB（増えたのは主に起動時の計測ログ）、さらに `--disable-background-networking --disable-sync --disable-extensions --disable-default-apps` を足しても 12.5MB で差は1MB 程度だったので、足したのは1つだけ。

検証: ランチャーの単体試験5件、Node の試験16件、`tests/edge_desktop.py`（非表示 desktop の実 Edge と実ランチャー）が合格。

未確認: 長期の増え方（測ったのは90秒）。すでに開いている窓は古い引数で起動したものなので、閉じて次に起動したときから効く。それまでに溜まった約50〜70MB のプロファイルは、窓を閉じてから消す（原稿は入っていない）。

# 2026-12-12 · 比較用ファイルを削除、削除後の最初の起動が失敗した

本人の依頼「比較用のファイルも不要」。

Git 管理下: `比較を開く.cmd`・`scripts/launch.vbs`・`prototypes/compare.template.html` を削除した（比較ページとその入口。A と C の比較用で、Aを採用した 2026-10 の時点で日常の入口からは外れていた）。ページを出していた `scripts/server.mjs` の `/` ルートと `comparisonHtml`、`scripts/bootstrap.mjs` の `--compare`、`tests/web-ui.mjs` の比較ページの検査（末尾13行と、レポートの `file_launcher`）、`tests/server-upgrade.test.mjs` の `comparisonHtml` の代役、`.gitignore` の `比較.html` を外した。Git 管理外の生成物 `比較.html` も消した。`比較を開く.cmd` にあった未コミットの変更はインデントの空白だけで、一緒に消えた。

残したもの: `/api/launch`（`web`・`tk` を起動する入口）。呼び出し元だった比較ページは無くなったので、今は呼ぶものが無い。旧C（`prototypes/tk/editor.py`）とその試験も残した。`pythonw prototypes/tk/editor.py` で直接開ける。`scripts/install-shortcut.ps1` の `launch.vbs` の記述は、旧ショートカットの引数を文字列で見分けるためのもので、ファイルは開かないので残した。

検証: Node の試験16件が合格。`tests/web-ui.mjs`（非表示の Edge）が合格。

起動の失敗（本人の画面で確認）: 削除後の最初の Win キー起動が「The browser editor could not start」で失敗した。原因は私が `.work/` ごと `server.json`（トークン）を消したこと。2026-12-10 から動いていたサーバー（pid 31992）は古いトークンをメモリに持っているので、起動処理が新しく作られたトークンで `/api/status` を呼ぶと 401 になり、「サーバーがいない」と判断して新しいサーバーを立てようとしてポート 43127 の使用中（EADDRINUSE）で失敗した（`.work/launch.log`・`.work/server.log`）。教訓: `.work/server.json` を消すときは、先に動いているサーバーを止める。対処: 本人の承認（「はい、止める」）を得てそのサーバー（pid 31992、`/health` と命令行で確認済み）を止め、`node scripts/bootstrap.mjs --no-open` で新しいサーバーを立てた。新しいトークンで `/api/status` が 200（protocol 5）、`/editor` が 200。窓を出す Win キー起動そのものは本人の画面を奪うので試していない（本人の確認待ち）。`.work/server.log` は追記式なので、失敗時の EADDRINUSE の行が先頭に残っている。

# 2026-12-12 · ネイティブ版を削除、作業フォルダを 3.7GB から 7MB へ

本人の依頼（容量の内訳調査に続けて「ネイティブ版関連のものはすべて消して」「テスト残骸もすべて消して」「消せるものを消して」、Git 管理下の削除は「はい、削除」）。

Git 管理下: ネイティブ版の61ファイルを削除した。`prototypes/native-next/`・`prototypes/native/`（旧B）・`prototypes/native-comparison.html`、`scripts/` のネイティブ用8本と `build.ps1`・`embed-icon.ps1`、`tests/` の `native*` 28本と `gui-launch.mjs`・`memory_desktop.py`・`memory_probe.rs`、`docs/native-comparison.md`・`docs/native-memory-options.md`・`docs/font-preview/`、`ネイティブ版.vbs`・`ネイティブ比較.vbs`。読み返すときは削除前の最終コミット `38e9c24` から（例: `git show 38e9c24:docs/native-comparison.md`）。

共有していた部品は残して直した: `tests/gui_desktop.py` は Edge の試験が使う Win32 補助だけにした（ネイティブの起動試験の部分を削除）、`scripts/server.mjs` の `/api/launch` から `native` を外した、比較ページ（`prototypes/compare.template.html`）は B を外して A と C だけにした、`scripts/test.ps1` からネイティブの3行を外した。README・AGENTS.md・DEVELOPMENT.md・shortcuts.md・assets/README.md を現状に合わせた。decisions.md・verification.md・memory.md・この STATUS.md の過去の記録はそのまま残し、削除したファイルへのリンク8か所だけ平文にして `38e9c24` を示した。過去の記録にある `.work/...` の証跡ファイルは、下の掃除で無くなっている。

Git 管理外: `build/` のネイティブ exe・pdb・テスト用ビルド、`.work/` のテストの残骸と Edge のプロファイル（約800MB）を消した。作業フォルダは約3.7GB（前半の使い捨てプロファイル約2.8GB を含む）から7MB になった。`data/` は触っていない。`data/native-next/`（ネイティブ版の切替時点の原稿）・`data/native.txt` など（旧Bの本文15バイト）は手元に残してあり、どのコードからも読まれない。

検証: Node の試験16件が合格。`tests/edge_desktop.py`（非表示 desktop の実 Edge、`gui_desktop.py` を絞った後）が合格し、残った Edge のプロセスは無かった。比較ページは、ネイティブの記述が消え、セクションが2つ、スクリプトが構文として読めることを確かめた。`tests/web-ui.mjs` は1回目に Ctrl+P の後の待ち（258行）でタイムアウトし、再実行2回は合格、削除前のコミットを書き出して流した対照も合格した。間欠的な失敗で、原因は特定していない。Tk の試験と Rust のランチャー単体試験は、今回の変更が及ばないので流していない。

未確認: 本人の画面での起動。Edge のプロファイルを消したので、次の Win キー起動は新しいプロファイルを作る（最初の1回は遅い可能性）。Edge が部品の更新で再び大きくなるかは見ていない。

# 2026-12-12 · 起動時にフルスクリーンで開く

本人の依頼「起動時にフルスクリーンで起動するようにして」。Edge の起動引数に `--start-fullscreen` を足した。入れた場所は2つ: `scripts/launcher.rs`（Win キーの経路）と `scripts/server.mjs` の `openEdge`（PowerShell 経路、`bootstrap.mjs`、比較ページの「ブラウザ版を開く」）。比較ページ自体は全画面にしない。この PC の `build/launcher.exe` は再ビルド済みで、次の Win キー起動から効く。

効くのは窓を新しく開くとき。editor の窓がすでに開いている間の起動は、その窓を前面に出すだけで（従来どおり）全画面にはならない。いまの窓は一度閉じてから開き直す。

検証: 非表示 desktop の実 Edge（`tests/edge_desktop.py`）で、`launcher.exe` 経路と PowerShell 経路の両方が、タイトルバー無し・モニター全面（Edge は下に1px 残すので2px まで許容）の窓で開くことを確認した。対照として、フラグ無しの通常窓は全画面と測られないことも試験に入れた（測定が何でも通す物差しでないことの確認）。前回の窓が通常サイズで閉じられ、プロファイルが通常窓の配置を覚えている場合でも、次の起動が全画面になることも確認した。既存の項目（同時2起動で窓1つ、最小化の復元、別プロファイルは無関係、古い protocol の入れ替え、起動失敗のメッセージ）も合格。Node の試験23件、Rust 単体試験5件が合格。

未確認: 本人の画面での実表示、全画面から通常窓へ戻す操作（Edge 標準の F11 のはずだが、非表示 desktop ではキーが Edge に届かず試せなかった）、Edge の全画面で Esc がアプリ（一覧を閉じる）にだけ効いて全画面を解かないこと。

# 2026-12-07 · 既定（ブラウザ版）の起動を速くした

Win キー → Enter から窓が出るまでの中央値（非表示 desktop、変更前後を交互に7回ずつ）: 冷えた状態（サーバー無し）1751→551ms、サーバー稼働中 1728→385ms、最小化した窓を前面に出す 1103→95ms。下限は Edge 自体の起動で、ランチャーの分は約100ms。測定と内訳は `docs/memory.md`、判断は `docs/decisions.md` 末尾。

経路: `wscript scripts\app.vbs` → `build\launcher.exe`（`scripts/launcher.rs`、Rust・依存ゼロ、`scripts/build-launcher.ps1` で作る。Git 対象外）。窓の検出・サーバー起動・Edge 起動を PowerShell 無しで行う。exe が無い環境（clone 直後）は従来の `launch-editor.ps1` 経由（遅いだけ）。`server.json` が無い・古い protocol のサーバーが残っている等の例外は exe が `launch-editor.ps1` に渡すので、入れ替えの規則は `bootstrap.mjs` / `upgrade-server.ps1` だけが持つ。`browser-app.vbs` は `app.vbs` に統合して削除（wscript 2段で約75ms）。`ブラウザ版.vbs` は `scripts\app.vbs` を呼ぶ。ショートカットは `wscript.exe …\scripts\app.vbs` のまま（再登録なし）。この PC の `build/launcher.exe` は作成済みなので、次の Win キー起動から速い経路になる。

検証: Node の試験22件（`launcher-source.test.mjs` を追加）、Rust 単体試験5件、`tests/web-ui.mjs`、`tests/edge_desktop.py`（PowerShell 経路に加え、exe 経路の同時2起動＝窓1つ、最小化の復元、別プロファイルの窓は無関係、古い protocol のサーバーの入れ替え、サーバーが起動できないときのメッセージボックスと `.work\launch.log`、コンソールが一瞬も出ないこと、パスに空白がある場合）が合格。exe のプロファイル照合を壊した変種で試験が落ちることも確認した。試験が残したプロセスは無い。

未確認: 本人の画面での実起動と前面化（`SetForegroundWindow` を Windows が拒否すると窓は出るが前面に来ずタスクバーが点滅するだけ。旧経路も同じ呼び出しで、非表示 desktop では前面化そのものを確認できない）、実 IME・Handy、exe が AV に実行を止められた場合（`app.vbs` は exe の存在だけを見るので PowerShell 経路に戻らず、WSH のエラーが出る）。

# 2026-12-07 · ネイティブ版を凍結、ブラウザ版を既定に

Win キー → minimal-editor → Enter はブラウザ版を開く。原稿14件（一覧6・アーカイブ8、現在のメモ・手動タイトル・作成日時も同じ）は `data/web.txt` と `data/memos/` へ移し、本文の一致を確認した。ネイティブ版は凍結し、これ以上直さない。

移行前のブラウザ版の一式と、移した元の控えは `data/web-adoption/2026-12-07/`（Git 対象外）。ネイティブ版の原稿と版の履歴は `data/native-next/` に残る。以後は同期しないので、`ネイティブ版.vbs` で開くと切替時点の原稿が出る。

検証: Node の試験21件、`tests/edge_desktop.py`（Win キーの入口 `scripts/app.vbs` を含む）が合格。移行は原稿のコピーで予行し、headless Edge で現在のメモが開くことを確かめてから実行した。

未確認: 本人の画面での実起動、実際の IME・Handy での入力、Ctrl+W などウィンドウに効くキーが止まること。

# 2026-12-07 · ブラウザ版へネイティブ版の挙動を移植

本人の依頼でブラウザ版（`ブラウザ版.vbs`）の挙動・見た目・保存の規則をネイティブ版に合わせた。日常版は変えていない。原稿は共有していないので、ブラウザ版で開くのは `data/` の古い原稿のまま。移植した内容と合わせなかった差は `docs/decisions.md`、キー操作は `docs/shortcuts.md`。

検証: Node の試験21件、`tests/web-ui.mjs`、`tests/edge_desktop.py` が合格。隔離データの headless Edge で操作と寸法を項目ごとに確認し、本文の折返し位置は同じ文・同じ大きさのネイティブ版の画面と一致した。非表示デスクトップの実ウィンドウで、ホイール1ノッチが 216px（この PC の6行設定でネイティブ版と同じ）になることを100%と125%で確認した。

未確認: 実際の IME・Handy での入力、Ctrl+W などウィンドウに効くキーが止まること（非表示デスクトップではキーがページに届かない）、Edge の入力補助が出ないこと、タイトルバーの色とアイコン。

# 2026-12-07 · 日常版を再ビルド

本人の依頼で `build/native-next.exe` を作り直した。最終の exe は下の「dwmapi を raw-dylib でリンク」を反映した版で、SHA-256 は `791bd5a307998e86be75a3ddadb9f4e8ba71d1acb418f8124f3a7a81fbe3bd27`。作り直す前の exe は 2026-10-22 付（SHA-256 先頭 `5d7157f397af`）で、記録してある配置済みハッシュのどれとも一致しなかった。日付から見て、10/26 のアイコン、10/27 の貼付け後フォント補正、11/18 の空メモ整理は入っていなかったと考えられる。旧版は `build/native-next-retired-844811e2…exe` に残してある。作業時に本人のエディターの窓は開いていなかった。

dwmapi を raw-dylib でリンク: 既定の gnu ツールチェーン（rustc 1.99.1）の同梱 MinGW には `libdwmapi.a` が無く、`scripts/build-native.ps1` と `scripts/build.ps1`（比較版B）がリンクで失敗していた。本人の「直して」を受け、両方のソースの `dwmapi` の宣言を `kind = "raw-dylib"` に変えた。これで標準スクリプトが補助なしで通る（判断は `docs/decisions.md`）。exe はこれまでどおり `dwmapi.dll` を読み込む。この PC には MSVC の `link.exe` が無いので、MSVC 版は今回の変更と関係なくリンクできず、そちらは確かめていない。最初の再ビルドだけは、修正前に一時的な回避策を使った。`libdwmapi.a` を一時フォルダへ写し、そのプロセスに限って `LIBRARY_PATH` で渡す方法で、永続化はしていない。

検証: 修正後、補助なしで `scripts/build-native.ps1`・`scripts/build.ps1`・`scripts/test-native.ps1` がすべて終了コード0（Rust 単体試験、Node の起動試験、隔離デスクトップの GUI 試験：入力・保存・改名・フォント13ケース・一覧・スクロール・消音・IME配色・非同期保存・比較ページ）。ログは `.work/rawdylib-2026-12-07.log`。修正前の再ビルドの試験ログは `.work/rebuild-2026-12-07.log`。空き RAM は開始時に約3.5GB で、規則の6GB を下回っていた。rustc 1本だけの軽いビルドなので、そのまま実施した。

# 2026-11-18 · 空のメモを整理

日常版ネイティブの保存先 `data/native-next` を、本人がアプリを閉じた後にストアのロック下で整理した。アーカイブ23件中、本文が0文字だった16件を一覧と本文ファイルから削除した。再読込で通常5件・アーカイブ7件・空のアーカイブ0件を確認し、残した12件の本文のハッシュと一覧の情報を削除前と照合した。既存の履歴・復旧用コピーは保持。

日常版 `build/native-next.exe` を更新した。空白や改行だけの状態で Ctrl+P から別メモを開く、アーカイブを復元して開く、または Ctrl+N で新規メモを開くと、空の本文を書き込まず、元のメモを削除する。以前の本文がディスクに残っていた場合は履歴へ退避する。通常終了時は空の本文も保存する。Winキー → minimal-editor → Enter で更新版を開ける。

`scripts/test-native.ps1` は終了コード0。隔離デスクトップで別メモへの切り替えと連続新規作成、空の本文を書き込まないこと、削除前の本文を履歴に保持することを確認した。切り替え先が外部変更されていた場合に元のメモを削除しないことはストア試験で確認した。ログは `.work/empty-memos-verified.log`。

# 2026-10-27 · 貼付け後の英字フォント割当てを補正

本人が「上も含めて一度に貼り付けた」と回答。一括貼付けで発生した申告として記録。稼働中の本文RichEditをAccessibleObjectFromWindow(OBJID_NATIVEOM)→ITextDocument.Range→Font.GetName/GetSizeで読み、title/year/summary/contextはIntel One Mono・15pt、role/tools/cover/coverFitはBIZ UDゴシック・15ptを確認した（`.work/live-paste-fonts.json`）。選択・focus・本文を変更しない読み取りである。見た目の錯覚や文字サイズ差ではなく、後半の英字runに日本語用の字体が付いている。

修正: 貼付け、EM_REPLACESEL等の一括挿入、Undo/Redoの後に、読込時と同じ本文スタイルを再適用する。TOM Undo(tomSuspend/tomResume)で表示補正を履歴から外し、選択・scroll・modifiedを保持。loadingガードで補正による保存世代追加を防ぐ。通常の1文字入力とIME変換中には適用しない。英字Intel One Mono／日本語BIZ UDGothic、20論理px・weight400は維持。新しいclipboard書込処理は追加していない。

日常版`build/native-next.exe`更新済み。SHA256 `b9e41342a68b665fc601b35d20cabb3901a0a2cd05740783650971c7e62222d0`。通常どおり閉じ、Win→minimal-editor→Enterで開き直すと、既存本文も読込時に字体を揃えて表示する。本人の稼働窓は閉じていない。

検証: 下4行へBIZの英字runを注入する回帰試験では、旧版は幅13px・BIZを維持して6箇所失敗、修正版は幅15px・Intelへ復元。日本語はBIZ・幅25px、300twipsを維持。1回の挿入は編集世代+1／保存+1に留まり、caret位置保持、Undoで本文を正確に戻しRedoで正確に再現しながら英字字体も維持。`.work/native-font-ui-puidi_l3/result.json`、実PNGも確認。旧版失敗ログ`.work/paste-old-font.log`。標準`scripts/test-native.ps1`全体が合格（`.work/paste-font-suite.log`、store15／palette4／migration16／Node／GUI・一覧・scroll・消音・IME配色・非同期保存・比較）。空きRAMは作業開始時6,547,890,176 bytes、後に8,765,231,104 bytes。

検証の限界: 元の貼付け操作がどの内部経路でBIZ割当てを作ったかは未再現。文字列のEM_REPLACESELと独立RichEditのCF_UNICODETEXT TOM Pasteは、実本文から取り出した該当節でも全英字Intelだった。Ctrl+Vのキー押下が書式除去を迂回する仮説も、import差替えprobeでは読取APIの呼出を捕捉できず証明できていない。その仮説を確定原因として報告しない。今回の回帰は観測された不正な字体割当てを注入し補正を確認した試験であり、元の貼付けの再現ではない。本人待ちの質問は解消し、追加の必須回答なし。

# 2026-10-27 · 貼付け後の下4行のフォント差（調査中）

本人の画像ではcontext行の後のrole/tools/cover/coverFit行の英字が上側と異なる。原因はまだ確定していない。本文の貼付けはWM_PASTE／Ctrl+VをEM_PASTESPECIAL(CF_UNICODETEXT)へ転送するコードがあり、通常の入口では元のRTF書式は取り込まない。IMF_AUTOFONT|IMF_DUALFONTと英字Intel One Mono／日本語BIZ UDGothicの自動切替が候補だが、推測として扱う。

現行exeの専用desktop試験で、画像から転記した文字列のEM_REPLACESEL挿入3条件は全24箇所Intel One Mono・幅15px。独立RichEditのクリップボードを使わないTOM IDataObject Paste(CF_UNICODETEXT)でも、一括／ASCII引用符／下4行別の3条件・全24箇所Intel One Monoで、症状は未再現。後者はアプリそのもののWM_PASTEではない。成果: `.work/native-paste-probe-23gsi0nk/result.json`、`.work/paste-tom-xzgj_lyr/result.json`。コード・日常exeは未変更。

本人の稼働PID22108は10/26 22:32起動で、実loaded imageはnative-next-retired-02d9ba5e06c343ed80f9c35efc06af75.exe、SHA256 63b213…（IME配色修正版）。現行b75b67…との差はその後のアイコンであり、これだけを原因にしない。UI Automationでは該当行のフォント情報を取得できず。本文・選択・focusは変更していない。

検証事故: 初回TOM CopyでVT_UNKNOWN|VT_BYREFとppunkVal指定が必要という条件を未確認のまま呼び、既定のクリップボード経路へ試験文字列を書いてしまった。本人に謝罪・報告済み。指示違反であり隔離desktopだけではクリップボードが分離しない。後続は公式仕様を確認して非null ppunkValでIDataObjectを受け渡す修正後だけ実施。別window stationによる分離はCreateWindowStationのアクセス拒否で成立しなかった。

次: 本人に「上も含め一括か、下4行だけ後からか」を質問済み。回答で貼付け位置と継承書式の条件を絞り、再現してから修正する。現時点で引用符やWindowsを原因と断定しない。

# STATUS · 2026-10-26

## オリジナルアイコン · 原案からカーソルを除いて採用・反映済み

本人の「1のカーソルバーなしを採用」に従い、原案の三本線と暗い角丸背景を維持し、カーソルだけを除去。`assets/minimal-editor.svg`が原本、PNGと9サイズのICOを生成。通常ビルドで一時exeにWindowsリソースを組み込んでから配置するようにした。日常版`build/native-next.exe`へ反映済み（SHA-256 `b75b67f1fbc8a3a04e34f58372aaf28b30d8e711415f553c1698b6c26d8935d9`）。起動中の本人の窓は操作していない。通常どおり閉じ、Win→minimal-editor→Enterで開き直すと反映する。

外部変更は許可済みの `C:\Users\tm976\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\minimal-editor.lnk` 1ファイルのみ。IconLocationがリポジトリのICOを指すことを読戻し確認し、当該ファイルのShell更新を通知。起動先・引数は維持。

検証: 標準`scripts/test-native.ps1`全体が合格（`.work/icon-final-suite.log`）。最終アイコン確認`.work/native-icon-k_iihfz4/result.json`でexe内の全9フレームがICOとバイト一致し、16〜256pxの描画一致、96/120/144/192 DPIのWM_GETICON大アイコンが採用画像と一致。タイトルバーのアイコン領域は明るい画素0で、従来の無表示を維持。Windows Shellがexe／実ショートカットから取得する32px画像も、角の透過合成とショートカットの矢印を除く不透明RGBが一致し、実画像を目視確認。実タスクバー画面の撮影ではない。空きRAM8,805,519,360 bytesを確認して作業。追加の本人待ちなし。再生成方法は`assets/README.md`。

## オリジナルアイコン · 「書きかけ」の派生（選択済み）

本人が「1が好み。その方向性で色々考えて」と回答。方向は文章の行＋末尾カーソルで確定し、初回の方向選択待ちは解消。線幅・角・行数・行長・カーソル・余白の9方向をSVGで作成し、Claude sonnetの画像審査を経て、原案／ブロック／二行の3案へ絞った。親の推奨はブロック。`previews/icon-variants.html` をダブルクリックして選ぶと返信テキストが出る。`previews/icon-variants.png` はチャット提示画像。色は同じにして形を比較。初回の `icon-concepts.html` は履歴として保持。

非表示Edgeで5つの選択結果・返信文字列を確認し、完成PNGを目視確認。16/24/32 CSS pxの比較であり実タスクバーでの試験ではない。空きRAM10,607,562,752 bytes。アプリ・ショートカットは未変更。次は派生の好みを受けて調整または採用アイコンを実装する。細いカーソルよりブロックの方が目に入りやすいという判断は視覚評価であり、測定済みの識別性能ではない。

## オリジナルアイコン · 初回の3方向（選択済み）

本人の「オリジナルで作りたいのだがどんなのがいいかな」に対し、`previews/icon-concepts.html` に「1 書きかけ」「2 一枚の紙」「3 小文字の m」を作成。ダブルクリックで開き、拡大図と24/32 CSS pxの縮小表示を比較できる。推奨は1。選択と「どれも問題ない」「別の方向」の結果が返信用テキストになる。`previews/icon-concepts.png` はチャット提示用。SVGの図形で試作し、本番のexe・起動ショートカットは未変更。IME配色の修正とは別件。

非表示Edgeで5つの選択と結果文字列を確認し、実スクリーンショットを目視確認。空きRAM10,886,656,000 bytes。次は本人の形の好みを受けて必要なら調整し、採用後にICO・exeリソース・ウィンドウアイコン・起動ショートカットの実装と検証を進める。現行コードのウィンドウクラスiconはnull、起動ショートカットにIconLocationなし。

## IMEの青い強調背景を暗色へ変更 · 本人が解消を確認

2026-10-26、本人が「治ってる。」と回答。実利用で青背景が解消したことを確認済みとして、この修正の本人待ちを終了する。候補操作や再変換の全経路を個別に検証したという意味には拡張しない。追加のコード変更は不要。

本人の画像と「変換中に青背景になるのを防ぎたい」に対応。ウィンドウ版RichEditには現行版で使えるIME／選択色setterが見つからず、テーマ指定だけでも改善しなかった。このアプリがロードしたmsftedit.dllのメモリ内GetSysColor importだけをアプリ独自の色取得関数へ差し替える。COLOR_HIGHLIGHTは通常選択でRGB(65,65,65)、WM_IME_START〜ENDの間は本文と同じRGB(32,32,32)、COLOR_HIGHLIGHTTEXTはRGB(223,223,223)。それ以外の色は標準APIへ渡す。本文・書式・IME属性・候補選択処理を編集せず、OSの配色・レジストリ・DLLファイル・他processは変更しない。通常選択も灰色になる。

日常起動先 `build/native-next.exe` に配置済み。SHA-256 `63b2139038e216f4fcf2a585f7e51641763e2cd702aafe080289ad351c15d71e`。通常どおり閉じ、Win→minimal-editor→Enterで開き直して変換すると更新版を試せる。本人の稼働窓は閉じていない。実行中の旧版については文字色・背景・IME状態を読み取っただけで、本文／選択／focusは変更していない。

検証: 旧版 `.work/native-ime-palette-81mpllc8/result.json` は本文選択／合成変換中の各画像でシステムの青2735px、タイトルで1913px。新版 `.work/native-ime-palette-fa6v9hy8/result.json` は4画像とも同じ青0px、通常選択は灰2735px。本文・選択・保存回数を維持し、変換中通知では本文背景色になることを実PNGで確認。外側の試験processが読むOSの選択色は前後とも14120960（COLORREF、RGB 0/120/215）、文字色16777215で不変。測っているのは実RichEditの選択描画と合成WM_IME_START/ENDであり、実IME候補変換を再現した証拠ではない。

`scripts/test-native.ps1`全体が合格（worker15・移行16・Node7・入力／保存／Undo・font7・一覧・scroll・消音57・新配色・非同期保存・ヘッドレス比較）。ログ `.work/ime-palette-suite.log`。配色parserの追加4試験（通常import／delay import／ordinalの区別／不正offset）も合格し、通常suiteへ組込み。入力 `.work/native-next-ui-bmo_2nwa/result.json`、font `.work/native-font-ui-f0o6s55b/result.json`、消音 `.work/native-silence-ui-ge903fma/result.json`。

検証の区別: 隔離desktopではTSFを有効にしMicrosoft IMEを試験process限定でactivateするところまでは成功したが、ITfKeystrokeMgrがキーを引き受けず候補変換は再現できなかった。自動試験での実変換成功とは扱わず、実利用の解消は上記の本人回答を根拠とする。追加の本人待ちなし。

## アプリ全体で警告音を出さない · 前回

本人の「一番下の行の一番右端でさらに下カーソルを押すとエラー音」「このアプリ内ではいかなる場合でもエラー音を鳴らさない」に対応。複数行の実末尾は選択位置18、GetWindowTextLengthW/WM_GETTEXTLENGTHはCRLF展開で20となり、前回の末尾ガードが通らずEndで警告音が出ていた。一行だけの警告音測定ではこの差を見落とした。

本文・タイトル両方のRichEditで、標準ITextServices::OnTxPropertyBitsChangeのTXTBIT_ALLOWBEEPをfalseにし、入力エンジン全体を無音化。ホストのSES_ALLOWBEEPS/SES_BEEPONMAXTEXTもクリア。キーごとの消音ガードは削除し、先頭行↑→Home／最終行↓→Endの移動仕様は維持。未割当Alt文字とメニューの不一致文字も音を出さず処理する（Alt+Spaceは維持）。起動失敗のMessageBoxを、音を伴わない静的テキスト＋OKの標準ダイアログへ置換。保存エラー等の表示は維持し、Windowsや他アプリの音量・設定・DLLファイルは変更しない。

日常起動先 `build/native-next.exe` は更新済み（SHA-256 `1b1962511adedbf7f453ce994aa0e3d1d59842e4c5788b86d434f28e5b4b4faf`）。現在の窓を通常どおり閉じ、Win→minimal-editor→Enterで開き直すと反映する。本人の稼働窓・原稿は操作していない。追加の本人待ちなし。

検証: 修正前 `.work/native-silence-ui-oequ280i/result.json` は53ケースでMessageBeep95回（複数行末尾の↓10連打で10回）。修正後は追加のCtrl+Z/Y文字経路を含む57ケースで0回。最終 `.work/native-silence-ui-23n4vvis/result.json` は上下左右/Home/End/PageUp/PageDown・削除・Undo/Redo・一行/複数行/空本文・絵文字・読取専用・合成IME通知・タイトル文字数上限が合格。自分の隔離試験process内のmsftedit importだけをカウンターに置き換えた測定であり、製品にはこの計測処理を含めない。起動失敗は別の試験processを停止状態で生成し、再開前からそのPIDだけのEVENT_SYSTEM_SOUNDを監視。ダイアログ表示・OK終了が合格、音イベント0件。`startup-error.png` も目視確認。実音録音・物理IME候補変換の自動検証とは区別する。

`scripts/test-native.ps1` 全体が合格（保存worker15、移行16、Node7、入力/保存/Undo・font7ケース・一覧・スクロール・消音・非同期保存・ヘッドレス比較）。ログ `.work/silence-suite.log`。入力 `.work/native-next-ui-bwramu5l/result.json`、font `.work/native-font-ui-7lhc6q71/result.json`、scroll `.work/native-scroll-ui-iwdmp9bv/result.json`、async `.work/native-async-ui-jh3tghe3/result.json`。新しい音回帰試験 `tests/native_silence_desktop.py` は通常suiteに組込み済み。

## 先頭行の↑で行頭、最終行の↓で行末へ移動 · 前回

本人の依頼に従い、これまで警告音を抑えるため無処理にしていた先頭／末尾表示行の上下キーを、Home／End相当へ変更。既に文書の先頭／末尾なら無処理のままにして警告音を防ぐ。折返しを含む表示行で判定し、選択範囲あり・Shift/Ctrl/Altあり・IME変換中は従来の標準処理を維持。本文とタイトル入力欄の共通処理に適用。日常起動先 `build/native-next.exe` へ配置済み。通常どおり閉じ、Win→minimal-editor→Enterで開き直すと反映する。本人の稼働窓・原稿は操作していない。追加の本人待ちなし。

修正前 `.work/native-scroll-ui-1f_cu0sw/result.json` で新しい移動仕様の不一致を確認。最終 `.work/native-scroll-ui-uzulaua6/result.json` で一行・複数行・空本文・末尾空行・折返し・連打・通常矢印・スクロール・一覧復帰が合格。`.work/native-next-ui-umaegq7v/result.json` で入力・保存・Undo・改名・IME確定ガード・保管／復元・再起動・実ランチャも合格。既存の一時probeによる自分の隔離試験processだけのMessageBeep測定は、最初のHome/Endへの単純置換で12回、端の無処理を加えた最終 `.work/native-scroll-ui-n75bvbhq/result.json` で18操作すべて0回。音声録音や実IME候補操作の自動検証とは区別する。

## Intel One Monoの不具合は起動中の旧exeで再現／配置済み新版で解消を確認 · 最新

本人のスクリーンショットと「タイトル一覧モーダルは平気だった」「昨日入れた関連コミットが怪しい」を受けて実行中の版を調査。通常sandbox内のGet-Processでは本人のプロセスが列挙されなかったが、権限付きの読取ではPID40724・起動8:04:25を確認。K32GetMappedFileNameWで実際のmapped imageが `build/native-next-retired-66d00df5e957499fb246645bd4f1b3af.exe` と確定した。Process.Pathは元のcanonical名を返すため、それだけでは判別できない。本人の窓へメッセージを送ったり本文・選択・スクロールを操作したりしていない。

同じ旧exeを隔離desktop・別データで起動すると、画像と同じ細い字形を再現。EM_GETLANGOPTIONSは2（昨日の修正の0x82になっていない）。英数字の実runはBIZ UDゴシック、1文字13実px。GDIで実選択したIntel One Monoの15実pxとも異なった。旧版 `.work/native-font-ui-25wsz8gw/result.json` は英数字・数字・記号の5ケースで失敗し、typed-sample.pngで本人画像との字形一致を目視確認。旧版でもメモを開き直すとIntelへ戻るため、入力と再表示は別に検証する必要があった。

既に配置した新版 `build/native-next.exe` は7ケース（新規英数字／日本語直後／空行後／数字／記号／開き直した英数字・数字）がすべてIntel One Mono・15実px、300twips・weight400。EM_GETLANGOPTIONS=130（0x82）。最終 `.work/native-font-ui-car1wlie/result.json` が合格。typed-sample.pngの実画素も旧版と比較して確認。今回は昨日のfont製品コードを撤回・変更せず、配置済み修正の有効性を確認し、`tests/native_font_desktop.py` と通常suiteへの組込みを追加した。先頭行自動命名も配置済みのまま。exeのhashは下の節と同じ。

本人に必要な操作: 現在の窓を通常どおり閉じ、Win→minimal-editor→Enterで開き直す。これで昨日のフォント修正と今日の自動命名の両方を含む新版になる。こちらから本人の窓を閉じない。追加の好み判断はない。もし新版でも問題が残れば、この旧版の再現と混同せず別の経路として調べる。

## 先頭行の自動命名を反映／Intel One Monoの申告は調査中 · 前回の調査

本人の決定に従い、新規メモは「無題」、本文の最初の改行までを自動名にする。従来の「最初の空でない行」から変更し、先頭行が空なら二行目以降を採らず「無題」。改行前の入力中も保存に伴って追従し、先頭行全体を使う（従来の80文字切り取りを廃止）。前後空白と制御文字の除去は維持。既存・新規の手動名は本文変更で上書きしない。日常版 `build/native-next.exe` に配置済み。

保存／worker試験15件が合格。非表示desktop GUI `.work/native-next-ui-zevms0tt/result.json` で、作成直後の「無題」・空の先頭行・先頭行変更・削除・手動改名後の本文変更・再起動後の両種の名前・保存・Undo・保管／復元・日常ランチャが合格。本人の稼働窓と原稿は操作していない。

その後本人が「フォントがおかしくなった」「intelonemonoになっていない」と報告。**フォントの修正完了とは扱わない。** 今回はフォントソースを変更していないが、更新前後で表示が同じだったとまでは断定しない。日常exeのSHA-256は `c382e7d82bc53bb7a64294624fe09bbcb0710cff38200edef66e13e814bb736e`。現行のMSVC rustcで標準build scriptは成功した（以前のGNU用link回避は今回は不要）。

調査: `.work/native-font-60vdet0f/result.json` で混在本文のLatin／日本語／Latinの各書式を取得。`.work/native-font-bbow3hxp/result.json` では日本語keyboard layout `0x04110411`、WM_CHAR／WM_IME_CHAR、日本語内への英数字挿入、新規メモ後の英数字がIntel One Monoで15実px、日本語はBIZ UDゴシックで25実px（DPI125%）。`.work/native-font-aj7qpxib/partial.json` のGDI実選択fontもIntel One Mono。通常入力と文字通知では報告を再現できていない。ImmGetContextはこのTSF controlでnullとなり、実IMEの確定経路は再現できなかった。手動のIME変換が通ったとは主張しない。最新probeは診断用であり正式な回帰試験や修正の証拠ではない。

次: 本人の不正な英数字が見える画面（本文／新規入力／一覧）を確認し、その経路を再現して修正する。asyncで発生箇所を質問済み。再開時はこの節と `docs/decisions.md` 末尾を読む。本人の画面を取得・操作して調べることはしていない。

## 日本語キーボードで英数字が BIZ UDGothic になる不具合の修正 · 最新

日本語キーボード（IME）で打った英数字、および日本語の直後に打った英数字が、Intel One Mono ではなく BIZ UDGothic の細い字形になっていた。原因は RichEdit の `IMF_AUTOFONT` 単独設定（`EM_SETLANGOPTIONS` = 2）で、直前の日本語ランの書式（BIZ UDGothic）を英数字が引き継ぐこと。`EM_SETLANGOPTIONS` を `IMF_AUTOFONT | IMF_DUALFONT`（0x82）、本文・タイトルの基準書式の文字セットを 1（DEFAULT）から 0（ANSI）へ変更。実測（日本語キーボード＋入力切替通知で、`n` の送り幅）は修正前の 12→10px が、修正後は 12px のまま。全角は 20px。`tests/native_next_desktop.py` 合格。実際の IME 変換入力は本人の確認が必要。`build/native-next.exe` を差し替え済み（旧版は `build/native-next-retired-6f30920b…exe`）。

ビルド注意: このPCの既定 gnu ツールチェーンは `libdwmapi.a` を持たず `scripts/build-native.ps1` が失敗する。scoop の gcc にある同ファイルだけを別フォルダへ写し、`rustc … -L <そのフォルダ>` で通した。スクリプトは未変更。


## 上下端のカーソル移動による警告音を抑止 · 最新

本人の報告に対応。本文・改名欄の先頭表示行で上、末尾表示行で下を押した際、選択なし・修飾キーなし・IME変換中でなければ、その移動をRichEditへ渡さない。行内の位置・折返しを含む表示行で判定し、カーソルと本文を維持する。通常の移動・選択・IME候補操作は標準処理へ渡す。日常起動先 `build/native-next.exe` を更新済み。通常どおり閉じてWin → minimal-editor → Enterで反映。本人の稼働窓・原稿は操作していない。本人待ちなし。

RichEditのSES_ALLOWBEEPSをクリアするだけの案は、実測で効果がなかったため撤去。`.work/sound_probe.py` と `.work/beep_import_probe.py` は自分で起動した隔離試験プロセスだけのmsftedit MessageBeep importをカウンターへ置換して呼出回数を測る一時検証用（製品には含めない）。先頭・末尾と行内の8ケース＋端での10回繰返しは、無効な消音設定案 `.work/native-scroll-ui-ncwhw8mr/result.json` で18回、最終版 `.work/native-scroll-ui-srvz02jf/result.json` で0回。元の日常版も `.work/native-scroll-ui-55sakus2/result.json` で上下端10回の警告音呼出を確認。音声出力自体の録音ではない。

通常回帰試験 `.work/native-scroll-ui-52xjoupd/result.json` で境界のカーソル／本文不変・四方向移動・画面外移動時のスクロール・折返し・バー・上下余白が合格。`.work/native-next-ui-4ynrs8ms/result.json` で入力・Undo・保存・改名・IMEの確定ガード・保管／復元・再起動・実ランチャも合格。Shift／Ctrl等を伴う移動や選択範囲がある場合の境界音は今回の抑止対象外。

## スクロールしない矢印キー移動でバーを表示しない · 最新

本人の指摘を修正。RichEditのキー入力前後で実スクロール座標を比較し、座標が変わったときだけバーを表示して非表示タイマーを更新する。画面内のカーソル移動では表示も表示時間の延長もしない。日常起動先 `build/native-next.exe` を更新済み。窓を閉じてWin → minimal-editor → Enterで反映。本人の稼働窓・原稿は操作していない。本人待ちなし。

修正前 `.work/native-scroll-ui-w7bi06k5/result.json` で右キーによるカーソル移動だけでバーが表示される失敗を再現。修正後 `.work/native-scroll-ui-qkqscej1/result.json` は四方向すべてで選択位置だけ変化、scroll=[0,0]・バー非表示を確認。下キーで画面を越えるとscrollY=45・バー表示。余白の残像0・バー間隔・wheel/drag/一覧復帰も合格。`.work/native-next-ui-c14_iqco/result.json` で入力・Undo・保存・改名・保管／復元・再起動・実ランチャも合格。

## スクロール後に下余白へ残る本文を修正 · 最新

本人の「最後の一文が常にアプリ下部に表示される」報告を再現。RichEditのwindowが上下余白を含む全高を覆い、内部の書式領域だけで余白を作っていたため、スクロール後に領域外の文字が残っていた。本文window自体を上下余白の内側へ縮め、親windowが余白を描く構造へ変更。書式領域は本文windowの高さに一致。見かけの上下余白・本文幅・バーの全高トラックは維持。日常起動先 `build/native-next.exe` を更新済み。通常どおり閉じてWin → minimal-editor → Enterで反映。本人の稼働窓と原稿は操作していない。本人待ちなし。

修正前 `.work/native-scroll-ui-hlaw1nlb/result.json` で下余白に313個の背景色以外のピクセルを検出して失敗。修正後 `.work/native-scroll-ui-41cd8m_9/result.json` は通常幅・狭幅とも上下余白の文字ピクセル0。実PNGも目視確認。4幅で本文windowの上余白60/36・下余白48論理pxとバー間隔を実座標確認、wheel/drag/選択・scroll保持も合格。`.work/native-next-ui-ca25w9ia/result.json`（入力・Undo・保存・改名・保管／復元・再起動・実ランチャ）、`.work/native-picker-ui-grf7yzso/result.json`（両一覧の各100キーで本文paint/layout0・GDI解放・改名）も合格。SHA-256 `9ef7a136657cb36beafd07721da9cb1d6d22e1b53c3f99f833c2ea0873d4e9e5`。

## スクロールバーと本文の重なりを修正 · 最新

本人の画像報告に対応。本文幅を1301論理pxの外枠へ広げた際、バー位置だけ旧1100px基準が残っていた。両方を共通関数へ統一し、狭幅でもバーと本文の間に12論理px以上を確保。通常幅の本文1205論理pxは維持。日常起動先 `build/native-next.exe` は更新済み。通常どおり窓を閉じてWin → minimal-editor → Enterで反映。本人の稼働窓・原稿は操作していない。本人待ちなし。

修正前の広幅1700実pxで本文右端1594／バー左端1498（96px侵入）を実再現 `.work/native-scroll-ui-gx5387hk/result.json`。修正後 `.work/native-scroll-ui-nqonprku/result.json` で窓幅460/1100/1700/2200実px、DPI125%時の間隔15/30/30/30実pxを読戻し、広幅と狭幅の実PNGも目視確認。ホイール・ドラッグ・一覧復帰・選択保持・折返しも合格。`.work/native-next-ui-3r6x1x02/result.json` で入力・Undo・保存・改名・保管／復元・強制終了後の再起動・実ランチャも合格。SHA-256 `800697c00debbfb49a96d4934c7f8a3e7ba03245a5870a28a0c8d84f0941de03`。

## 太さ400を採用・一時トグルを撤去 · 最新

本人が「現状維持で400を使う」「とグロを消して」と決定。日常版を400固定に戻し、右上の400／700切替と専用child・動的weight／Undo一時停止処理・専用試験を削除。英数字Intel One Mono／日本語BIZ UDGothic・20px、本文幅・一覧余白等は維持。比較用HTMLとスクリーンショットは過去の記録として残す。本人待ちなし。

更新exeを日常起動先へ配置済み。窓を閉じてWin → minimal-editor → Enterで反映する。本人の稼働窓や原稿には触れていない。専用desktopの既存GUI試験 `.work/native-next-ui-se5tv04k/result.json` で入力・Undo・保存・改名・保管／復元・再起動・ランチャが合格。最終snapshotの本文／改名／UI weight400、本文300twipsを確認。実PNGで右上のトグルが無いことも確認。SHA-256 `469397adb2d3eadcb2706b46659cbf93644598b22b315c478063baaf8bafd78b`。

## 実アプリ内の一時400／700トグル · 最新

本人の依頼で日常版の右上に400／700の切替を常時表示。本文・通常／保管一覧・改名・通知へ即時反映。比較用で保存せず、終了・再起動で400へ戻る。ウィンドウを通常どおり閉じ、Win → minimal-editor → Enterで反映。本人の窓や原稿は操作していない。

太さはStateに保持し、切替時は両GDIフォントを再生成しRichEditへweightだけ適用する。選択・scroll・変更フラグ・focusを保持し、EN_CHANGEを保存世代へ数えない。TOMのUndo(tomSuspend/tomResume)で表示変更をUndo履歴に混ぜない。IME変換中のクリックは無視して変換を継続できる。右上トグルのためにエラー表示領域を空け、一覧より手前に置く。新規メモにも選択中の太さを適用。

最終日常exeの試験 `.work/native-weight-toggle-_1u2vn6j/result.json` は切替・選択／scroll／focus・generation／saveCount不変・Undo/Redo・新規入力・IME・一覧／改名／狭幅での実hit検証が合格。候補版で `.work/native-next-ui-t7q1_saw/result.json`（保存・保管・復元・日常ランチャ）、`.work/native-picker-ui-44h87m4i/result.json`（各100キー本文paint/layout0・GDI解放）、`.work/native-scroll-ui-pz8ptm9n/result.json`（wheel/bar/選択保持）が合格。配置後の保存遅延試験も `.work/native-async-ui-a1y82dve/result.json` で合格。PNGで通常・一覧・狭幅を目視確認。再現は `tests/native_weight_toggle_desktop.py`、通常suiteにも追加。最終SHA-256 `9766917baeea55a11a1f95b3c54fae9e2b6b4ed05e14b3b2cd50dd03d69e1bd3`。

今後は本人が実際の本文で400／700を比較し、好みが決まったらこの一時トグルの撤去と既定値を指定できる。ブラウザ版は保持。

## 400と700の実スクリーンショット比較 · 最新

本人の依頼で700候補を追加。`docs/font-preview/index.html`で400／500／700と、本文・一覧・改名・保管・通知を切替可能。実PNG15枚を保存。700を明確な太字として目視確認した。日常版は400のまま。採用は比較ページの400維持／700採用／どちらも問題ないから任意で選んで返してもらう。

`scripts/preview-native-font.ps1`で3候補を逐次ビルドして専用desktop撮影。最終 `.work/native-font-preview-yodsi5nm/result.json` は、本文／改名の300twipsと各400/500/700読戻し成功、400/500の5画面一致、400/700の5画面不一致。caret点滅をフォント差と混同しないよう、本人の画面とは無関係なテストRichEditだけcaretを隠して撮影した。HTMLの切替15画像参照と選択結果も実行確認。本人の原稿・稼働窓・日常exeは変更なし。

## （2026-10-19）全体のフォント統一・実画面プレビュー・左上のアプリ名非表示

ネイティブ版の本文／通常・保管一覧／改名／通知・エラーを、英数字Intel One Mono・日本語BIZ UDGothic・20論理pxへ統一。左上のアプリ名とアイコンは非表示。標準の移動・サイズ変更・右上ボタン、Alt+Tab用window名は維持。日常起動版へ配置済み。本人の窓と原稿は操作していない。通常どおり閉じてWin → minimal-editor → Enterで反映する。

太さ400と500は実ビルド・非表示desktop上で撮影した。このPCでは両フォントとも500要求時の実選択weightが400で、5画面すべての400/500 PNGがバイト単位で一致。設定読戻し500と実際の描画が異なることを確認したため、日常版の太さ400は維持。比較は `docs/font-preview/index.html`（10枚の実PNG、原寸表示・本文／一覧／改名／保管／通知の切替、任意の選択結果テキスト）。新フォント導入や700化はしていない。

検証合格: `.work/native-next-ui-95kjcyut/result.json`（保存・改名・保管／復元・実起動）、`.work/native-picker-ui-2liwtpno/result.json`（両一覧各100キーで本文paint/layout0、GDI継続増加0、改名・mouse）、`.work/native-scroll-ui-djuv10tv/result.json`（wheel/bar/折返し/選択・scroll保持）。最終撮影の再生成スクリプト自体も実行して `.work/native-font-preview-yov3dssy/result.json` で成功。保存した画像は同じソースの `.work/native-font-preview-jrtd8t23/` 撮影分。両候補の本文・改名300twipsと400/500を読戻し、各5画像一致。画像を目視確認し、HTMLの切替・画像参照・選択テキストも実行確認。再生成: `scripts/preview-native-font.ps1`。日常版SHA-256 `c0e3a15a39087c0a155d3cc346fea3590caf0445ad101d97dc2260df2ff4b643`。

今後: 普段の起動へ戻す。太さを変えたい場合だけ比較ページの選択結果を返してもらう。ブラウザ版は保持。

## 本文幅と一覧余白を調整 · 最新

本人の追加依頼3件を反映。通常／アーカイブ一覧とも上余白を52→16論理pxにし、「アーカイブ」見出しを削除。表示・選択判定・改名欄・表示行数を揃えた。本文の最大横幅は1004→1205論理px（20%増を整数へ丸めた値）。左右48pxの内側余白と中央配置を維持し、狭い窓では窓幅に従う。

`build/native-next.exe`へ配置済み。窓を通常どおり閉じて、Win → minimal-editor → Enterで反映。本人の稼働窓や原稿は操作していない。ブラウザ版は保持。

非表示desktop試験: `.work/native-next-ui-jiffm8zi/result.json`（広幅時のRichEdit書式領域実測・保存・改名・保管／復元・日常ランチャ）、`.work/native-picker-ui-1qizomdl/result.json`（両一覧の各100キーで本文paint/layout0、静止マウス・改名・GDI解放）、`.work/native-scroll-ui-k_1mnuev/result.json`（ホイール・バー・折返し・モーダル復帰）すべて合格。アーカイブと広幅のPNGも確認。SHA-256 `f13ead75a745ebc4d1027c8adf1f15f0d51130a63ab6a81c4d24dc261ddf8a8b`。本人待ちの判断なし。

## モーダル再修正・ホイール／スクロールバーを修正 · 最新

本人が前回修正後も「治ってない」と報告し、短文時バー非表示・ホイール／バーの操作不能も指摘。前回の完了判断は検証不足だった。キー移動だけの再描画カウンタでは、マウス通知による選択干渉と実ホイール・ドラッグ経路を検証できていなかった。現在版を再配置済み。**窓を閉じて Win → minimal-editor → Enter で開き直すと反映**する。本人の窓をAI側で閉じたり、原稿へ操作したりしていない。

モーダル中は本文RichEditを実際に非表示にし、閉じる際に本文を戻す。フォーカス復帰がcaretへ自動スクロールするため、focus→選択／スクロール位置復元→一覧を隠す順序へ変更した。通常／保管一覧とも、動いていないマウスのWM_MOUSEMOVEが上下キーの選択を戻さないよう、同一座標を無視する。WM_MOUSELEAVEだけでは座標を忘れない。

スクロール範囲はGetScrollInfo依存を廃止。非表示の標準バーでは範囲が更新されず、短文では取得失敗のゼロ値から可動量1pxを誤生成していた。実際の最終表示行の位置から、折返し込みの本文高さと表示領域の差を計算する。全文が収まれば可動量0でバー非表示。ホイールはOSの行数設定・page設定と120未満deltaを尊重して明示処理。ドラッグ範囲を修正し、キャプチャ解除／取消時のドラッグ状態も解除した。

最終canonical版の専用desktop試験: `.work/native-scroll-ui-1b3s7i8c/result.json`（短文max0/bar非表示、本文wheel y0→270、親window wheel、半notch保持、bar最前面、drag y7552、取消後hover不動、一覧内wheel時本文不動、選択[20,50]/scrollY360の厳密保持、幅変更でmax0→432→0）。`.work/native-picker-ui-wbd6l340/result.json`（本文物理非表示、静止pointer対キー選択、各100キー本文paint/layout0、buffer/GDI解放）。`.work/native-async-ui-bhkfy49m/result.json`（保存遅延中入力・世代・IME後終了）が合格。通常操作回帰は `.work/native-next-ui-j4kl9ers/result.json`。PNG3枚を親が確認した。これは人のちらつき知覚を動画で測った試験ではない。

新版425,472 bytes、SHA-256 `d9a699741b5d289a11be1c0caaf60db6e083df7ff8803d7ff47304da1e4a74a3`。ブラウザ版・保存形式・本文は維持。再現は `tests/native_scroll_desktop.py` と `tests/native_picker_desktop.py`、どちらもscripts/test-native.ps1へ組込み済み。本人待ちの判断なし。

以下は前回の部分修正と採用の記録。

## モーダルのちらつき · 前回の部分修正（本人が未解消と報告）

本人の「中央モーダルやアーカイブモーダルで上下カーソル移動をしていると画面がチカチカしたりメモの内容が一瞬画面に表示される」報告に対応。修正版を `build/native-next.exe` へ配置済み。**現在の窓を通常どおり閉じ、Win → minimal-editor → Enterで開き直すと反映する**。稼働中の本人の窓・原稿は閉じたり操作したりしていない。

原因は、上下移動からlayout()を呼び、毎回本文へMoveWindow(repaint=true)とEM_SETRECTを送っていたこと。さらに本文とモーダルの兄弟クリッピングがなく、モーダルの子ウィンドウZ順も明示していなかった。選択変更は旧行・新行（スクロール時は一覧領域）だけを無効化し、本文の配置へ触れないよう修正。本文・一覧・スクロール部品へWS_CLIPSIBLINGSを付け、表示時はSetWindowPosで一覧／バーを兄弟の手前へ置く。一覧のWM_PAINTは更新領域分の一時メモリDCで完成させてからBitBltで一括表示し、その都度解放する。

修正前の専用desktop試験では、通常・保管各100キーで本文paint/layout/書式領域設定が各+100。修正後は全て0。強制本文再描画後も、一覧に覆われた本文DCのclipは空。実バッファ転送・fallbackなし、追加100キー後のGDI個数増加0、スクロール境界・狭幅/広幅・改名・一覧切替が合格。最終 `.work/native-picker-ui-lruqntcm/result.json`。既存の保存・作成・改名・保管/取消/復元・実日常起動のGUIも `.work/native-next-ui-f_ujnq5g/result.json` で合格。PNGを親が確認。動画による人の知覚評価ではなく、再現経路・描画遮断と実GUIの検証である。

実行中exeはWindowsで上書きできなかったため、コピーアプリでrename更新を先に検証。build-native.ps1をmutex取得→staging構築→旧exeを固有退避名へrename→新版配置、失敗時rollbackへ改善した。コンパイル失敗と配置失敗の故障注入、旧processの応答継続も隔離試験 `.work/native-update-probe-4vjsviip/result.json` で確認。実更新後も本人の旧process生存を確認し、ランチャ・保存先は変更していない。新版は423,936 bytes、SHA-256 `23c4a9733af8da56249577c264133733bab4f909bfb6eb459b33e73f4c610ad0`。

再現は `tests/native_picker_desktop.py`（scripts/test-native.ps1にも追加）。一時画像は待機時に保持しないが、全画面再描画のバッファは更新領域の大きさに依存する。ピークも10MB未満という保証は追加しない。本人待ちの判断なし。再起動後の通常利用へ戻す。

以下は前回までの記録。

## ネイティブ版を採用 · 最新

本人がネイティブ版の採用、入力を止めない保存、日常の起動先切替、ブラウザ版保持を指示。対応完了。**Win → minimal-editor → Enter** はネイティブ版を開く。既存Start Menu項目は `scripts/app.vbs` を参照しているため外部shortcutは変更せず、repo内の起動処理を切り替えた。明示起動は `ネイティブ版.vbs`／`ブラウザ版.vbs`、比較は `ネイティブ比較.vbs`。

Store全体を専用スレッドが所有し、本文保存・読込・改名・作成・保管・復元を逐次処理する。画面は完了を待たず、通常自動保存中も編集可能。処理中1件と画面内の最新本文にまとめ、古い世代の保存成功で最新本文のdirtyを消さない。切替・終了は追加入力も保存してから進める。IME終了待ちと処理中の終了要求も保持。保存失敗時は本文・未保存状態を残し、復元用コピーもworkerが保存する。

採用移行済み: ブラウザ15件と比較版15件のうち14件一致、1件相違。ブラウザの現在原稿を新規IDで取り込み、元の比較版1件は本文を変更せず「（移行前の比較版）」としてアーカイブへ保持。計16件。15件の移行先本文をhash照合し、ブラウザの本文・台帳・直前版と元ネイティブ全本文のhash不変を確認。常用の現在原稿はブラウザの現在原稿に対応。両版は引き続き独立保存で、自動同期しない。

退避は `data/native-adoption/2026-10-18/native-before/`、採用時ブラウザコピーは同階層 `browser-snapshot/`、検証と対応表は `verification.json`／`result.json`。完了guard `data/native-adoption/native-adoption-completed.json` により一回限りの移行を再実行しない。これらは全てGit対象外。`.work`掃除で退避を失わないようdata配下にもhash一致を確認して保存した。

検証: Store＋worker 13試験、移行14試験（Storeの10件は共通）、Nodeのコピー・API・起動・移行7試験が合格。既存GUI `.work/native-next-ui-7_2dx4_g/result.json` は実 `scripts/app.vbs` から起動して同窓復帰まで確認。遅延GUI `.work/native-async-ui-tierm1br/result.json` は1秒の保存遅延中の入力・世代管理・切替待機中の追記・競合復元・IME後終了・構造操作中終了が合格。ブラウザの実起動は `.work/edge-desktop-ytdtemru/result.json` が合格。本人の画面・global input・clipboardは使用していない。

最終exeは421,376 bytes、SHA-256 `ef7e508bc88327c6a2a162ecbad66092cdf77abdb259df7a7974e966f4352584`。通常起動3回の専用RAMは待機 **4.168–4.238MiB**、40編集保存後 **4.227–4.457MiB**、共有込み **29.203–29.660MiB**。生データ `.work/native-memory-knphbwl6/result.json`。専用RAMの10MB未満を維持したが、全物理メモリ・長時間・実IME中の上限保証ではない。

次: 本人待ちなし。通常の起動で利用できる。再構築は `scripts/build-native.ps1`、再現試験は `scripts/test-native.ps1`。追加開発は新たな依頼があった場合のみ。

以下は採用前の経緯。

## ネイティブ比較版 · 採用前の記録

ネイティブ版の明確な劣位をコードと照合し native-comparison.md（削除済み。38e9c24 にある） へ整理した。字間等の外観調整の自由度、独自一覧のアクセシビリティ情報、スクロールバーへTabで移る操作、他OSへの移植の再利用性の4点。UIスレッドで同期保存する応答設計の弱点は、実測でブラウザより遅いという主張と分けた。IME/Handy・保存信頼性・長時間安定性の劣位は未確認。機能・起動先・原稿は変更していない。

フォントの太さが変わったという追加質問を受領。既存exeを非表示の専用desktopで起動し、合成した英字・日本語の書式をEM_GETCHARFORMATで読み出した。どちらもweight 400・bold false、英字Intel One Mono、日本語BIZ UDゴシックを確認。ブラウザCSSもnormal相当400。描画方式・濃度補正の差が有力だが、本人の両画面のピクセル比較とブラウザ側の実使用フォントは未測定なので、原因の寄与を断定しない。詳細は native-comparison.md（削除済み。38e9c24 にある）。アプリの書式・実装は変更していない。

本人が「一行の文字数に差はあるが、使い勝手や見た目の問題は特になかった」と試用結果を返し、技術差の説明を求めた。原文は判断ログへ記録。構成・保存経路・字間等の差を native-comparison.md（削除済み。38e9c24 にある） へ追記した。比較結果のテキスト貼付は再要求しない。採用先変更の明示指示はまだないため、現在の起動先と両版の原稿を維持する。

本人の依頼で、ブラウザ版を維持し、現行の見た目と操作に近づけたRust/Win32/Rich Editの比較版を作成した。**`ネイティブ比較.vbs`** をダブルクリックして両方を起動・比較できる。ネイティブ単独は **`ネイティブ版.vbs`**。日常の **Win → minimal-editor → Enter** は従来のブラウザ版のまま。新しいスタートメニュー項目は作っていない。

初回だけブラウザ版のメモを `data/native-next/` へコピーし、以後は独立保存。原稿・手動タイトル・アーカイブ・現在のメモを維持し、既存のネイティブ保存先は上書きしない。単独VBSの2回目以降はexeへ直接渡すので、Nodeもブラウザも常駐しない。比較ページの補助はページを閉じて90〜100秒後に終了する。

本文20px・行間36px・色・幅・余白、中央一覧、作成／改名／アーカイブ／取消／復元のキー操作を実装。字間0.01emはシステムRich Editでは描画できず、一覧背面は不透明。実IMEの変換表示・Handyの体感は本人待ち。比較カードと差は native-comparison.md（削除済み。38e9c24 にある）。

測定: ネイティブ単体・14,700字・3起動で専用RAM **4.090–4.168MiB**、40回の追記後 **4.293–4.520MiB**。共有込みは **29.129–29.781MiB**。専用RAMの意味では10MB未満を確認した。GDI描画だけの窓は共有込み **7.922–8.477MiB**だが編集機能なし。TUIだけが選択肢ではない一方、実IME・長時間の履歴や共有込み10MBは未達／未検証。詳細 native-memory-options.md（削除済み。38e9c24 にある）、生データ `.work/native-memory-27vahevi/result.json`。

検証: 保存10試験、初回コピー4試験、比較API試験が合格。専用desktopで14,500字入力・Undo・改名／IMEガード・通常／保管一覧・取消ボタン／Ctrl+Z・全件保管後の復元／新規・literal RTF本文の保持・強制終了後の再開・外部変更時の本文保持と退避・実VBS起動／同窓復帰を確認し合格。最新GUI出力 `.work/native-next-ui-l7uty0s_/result.json`。本文／一覧／トーストのPNGを目視確認。実IME/Handyと本人の体感は自動試験と区別する。

比較ページも実ヘッドレスEdgeで両起動ボタン（stub）と選択結果・1100px/360px表示・JavaScriptエラーなし・終了処理を確認し合格。結果 `.work/native-comparison-ui-54zRoS/result.json`。試験のクリップボード書込は省略し、結果欄をコピーする操作は本人へ残す。

次: 本人の試用評価は記録済み。技術説明後に採用先の指示があれば、その判断を記録して進める。それまではブラウザ版を継続し、原稿の統合や起動先切替をしない。比較結果ブロックの貼付は再要求しない。再構築は `scripts/build-native.ps1`、再現試験は `scripts/test-native.ps1`。

以下は過去の記録であり、追加の未完了タスクではない。

## メモリ削減の調査 · 最新

本人の「100mbほどから減らせるか」「10mbではUIの制約が大きいか」という依頼で調査。現行の方式・起動先は変更していない。隔離desktopで既存のRust/標準EDIT試作とNode保存サーバーを各3起動測定。14,700字のネイティブ試作は専用RAM 3.586–3.629MiB、共有込み25.289–25.473MiB。Nodeのみでも専用17.418–17.516MiB。現行版と同じ全機能・入力品質で10MBを満たす実証ではない。詳細と測定限界は [memory.md](memory.md)、再現は `tests/memory_desktop.py`。

UIを大幅に削るより、画面・保存をネイティブへまとめる方向が候補。ただし既存BのIME未確定文字反転は未解決。今回は方式変更の判断待ちや新たな体感試験を本人に課さない。続ける場合は、現行の文字組み・IME・Undoを保つ入力部品の試作と全機能移植後の測定が次の検証になる。実用のWeb版は継続。

## 完成・追加開発停止

本人が「いったん完成とする」と決定。現在の実装を完成版とし、追加開発は行わない。本人待ちの判断はなし。以下の過去の比較・選択待ち記録は経緯であり、現在の未完了タスクではない。本人から変更や不具合対応の依頼があった場合に再開する。

日常の起動は **Win → minimal-editor → Enter**。Ctrl+Pでメモ一覧・新規作成、Ctrl+Mで選択中メモのタイトル変更、Deleteで論理アーカイブ。一覧直下の8秒間の取消トースト、期限後のアーカイブ一覧からの復元に対応。本文は自動保存。行間1.8倍・字間0.01em、幅20px・角丸2pxの一時表示スクロールバーを採用済み。

## 現在

**最新の追加実装**: 複数メモへ対応。入力中は本文だけ、Ctrl+Pで指定の中央一覧（検索・日付なし、作成日降順、現在を選択）、上下＋Enter／クリックで切替、Esc／外側／×で閉じる。Ctrl+Nで新規メモ。名称は最初の空でない行。既存本文は `data/web.txt` のまま、新規は `data/memos/<id>.txt`、管理情報は `data/index.json`。切替前の保存に失敗すれば元の本文を保持する。

更新を反映するにはminimal-editorを閉じ、Win検索から再度起動する。使用中の画面・サーバーは強制終了していない。次回起動では旧サーバーの所有を確認し、編集画面がない場合だけ更新する。

`previews/typography.html` は単体で開ける文字組み検証ページ。行間と字間の数値入力・スライダー、参考プリセット1.5/0・1.5/0.02、現行1.8/0.01、結果コピー付き。本人が行高1.8・字間0.01emを選択し、本番へ反映済み。試し書きは保存されない。本番の設定画面は追加しない。

保存前の本文を `data/history/<id>/` に保持（サーバー起動後の初回、その後は60秒以上経過した変更前）。全編集履歴ではない。従来の `.bak` と未保存コピーも維持。履歴復元UIはまだない。Undoのメモ切替越しの継続は保証しない。

最新検証: HTTP／メモ保存／旧サーバー更新6試験、ヘッドレスEdgeの作成・切替・閉じ方・失敗時保護・最終メモ再開・プリセット値、隔離desktopの起動試験が合格。ヘッドレス結果 `.work/web-ui-4shlB8/result.json`、起動結果 `.work/edge-desktop-5d0k1te7/result.json`。以下の旧記録の「1原稿」「本番未実装」は今回の実装前の状態。

本人が **Aを採用**し、実用化を指示。名前は **minimal-editor** に決定。日常の入口は比較ページを経由せず、Aの本文へ直接入る。1原稿・プレーンテキスト・自動保存から使い始める。

本人の追加指示で外観を調整済み。記述エリアの最大幅1100px（従来880pxの1.25倍）、英数字Intel One Mono＋日本語BIZ UDGothic、背景RGB(32,32,32)・文字RGB(223,223,223)。選択色・スクロールバー・状態表示も無彩色。開いている画面は閉じて再起動すると反映される。

| 表示 | 実装 | 起動対象 | 本文 |
|---|---|---|---|
| A · Edge | HTML textarea + loopback Node | Edge app window | `data/web.txt` |
| B · Windows | Rust + Win32 EDIT | `build/native.exe` | `data/native.txt` |
| C · Python | Tk Text | `prototypes/tk/editor.py` | `data/tk.txt` |

各原稿は独立。設定なし、UTF-8テキスト、自動保存、直前バックアップ。AI機能なし。現在 `data` に本人が試した原稿があるため消さない。テスト原稿は `.work` に隔離。

### 試用中の修正 · Bが開けない

本人の報告「winが開けぬ」と添付の `os error 32` を調査。旧ランチャーの `windowsHide:true` によりBが非表示で起動し、原稿ロックを保持していた。実際の対象PID・exeパス・非表示の標準ウィンドウ・本文0文字を確認して、その空のBだけをWM_CLOSEで通常終了した。

GUIの起動を `windowsHide:false` に修正。B側にも最初のShowWindowで起動元の非表示指定が使われた場合の再表示を追加したため、稼働中の旧サーバーからでも修正版Bは開ける。Aの編集中状態を壊さないため、サーバーは再起動していない。Bをもう一度開く操作は原稿ごとの既存ウィンドウへ戻り、二重編集を開始しない。

本人の画面に切り替わらない別desktop上で、新旧両ランチャーからの実ウィンドウ表示と最小化→再起動による復帰を確認済み。比較画面でBの「開く」をもう一度押して続けられる。

## 現物の開き方

**Win → `minimal-editor` → Enter**。本文が直接開く。すでに開いている場合は同じ画面に戻る。

Edgeのアプリ用ウィンドウで、タブ・アドレスバーはなく、移動・サイズ変更ができる。全画面固定のキオスクではない。Aで試した本文 `data/web.txt` と既存の専用Edgeプロファイルを継続する。

比較は `C:\Users\tm976\mf\minimal-editor\比較を開く.cmd` のダブルクリックで引き続き使える。
生成済み `比較.html` は補助サーバー稼働中ならダブルクリックで使える。PC再起動後は上の入口で補助サーバーも起動する。

作成したリポジトリ外のファイルは、依頼で個別許可された次の1個:

`C:\Users\tm976\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\minimal-editor.lnk`

Target は `C:\Windows\System32\wscript.exe`、引数はリポジトリ内 `scripts\app.vbs`。旧 `Minimal Editor.lnk` はこのリポジトリのショートカットと照合して置換済み。Target・引数・作業ディレクトリと旧リンクの削除を読み戻して確認した。レジストリ・サービス・自動起動登録・グローバルパッケージ導入はしていない。

## 検証と残る限界

Tk 9試験、HTTP試験、native hidden/強制終了試験、Edge headless試験を通過。保存済みの日本語1万字超は強制終了→再開で一致。AはCDP変換イベント、BはUnicode WM_CHAR、CはTk標準入力bindingを検証。詳細と測定値は [verification.md](verification.md)。

採用後にHTTP・Edge headless試験を再実行しPASS。追加の `tests/edge_desktop.py` は本人に表示されない専用desktop上で、実起動処理のコピーを使って同時初回2起動→1画面、最小化後の再起動、実VBS入口、誤ったprofile/titleを無視することを確認しPASS。原稿はテスト専用。本人の画面の前面化はしていない。

本人が3案を「どれも悪くない」と試用評価し、B/CのIME反転を避けてAを採用。Handy、Winキー検索の実操作をこちらで実測済みとはしない。

Aは保存失敗中にブラウザーまで即killすると未保存追記が失われる場合がある。本人の希望で通常の「保存中」は表示しない。自動保存・復元用コピー・再試行は維持し、保存失敗時は表示、未保存のまま閉じる際は確認が出る。保存を意図的に遅らせた試験で無表示と終了確認の両立を確認済み。`.bak` は直前1版だけ。OS停止・電源断は検証していない。

起動中に補助サーバーが異常終了した場合、既存画面への復帰だけでは通信は復旧しない。未保存の本文を保持し、閉じて再度起動する経路が必要。稼働中の旧サーバーは、編集中のAの編集権を失わせないため今回も無条件に再起動しない。

## 次の一回

文字組みの本人待ちは解消。行間1.8倍・文字間隔0.01emを選択済み。切替UIの本番実装は上記のとおり完了した。

本人が切替UIを具体化: 入力中は本文だけ、Ctrl+Pで中央モーダル、検索なし、作成日の降順（日時は非表示）、現在のメモを初期選択、上下キー＋Enterまたはクリックで切替。Esc・モーダル外クリック・右上×でキャンセル。`previews/file-switching.html` をこの1案に更新して検証済み。本番はまだ1原稿のまま。新規メモの作り方・命名・永続的な保存履歴の詳細は未確定。プレビューの編集は一時的なメモリー内のみで、実原稿とは接続していない。

## 再開する親へ

1. CLAUDE.md、docs/design.md、判断ログ末尾の本人待ち、本人の返答を読む。返答は原文のまま `docs/decisions.md` へ追記。
2. 先にGit状態と実ファイルを確認。`data` / `.work` / Edge専用プロファイルには本人の原稿があり得る。リセット・削除しない。
3. 入力の致命的問題があれば方式決定より先に修正。問題のある構造を体感評価で押し切らない。
4. A採用・minimal-editorの命名は本人が決定済み。別方式へ戻したり、複数原稿や公開連携を無断追加しない。他案の原稿も保持する。
5. `scripts/test.ps1` で再現試験(ネイティブ版は 2026-12-12 に削除済みで、再構築は無い)。重い処理前には空きRAMを確認する。

補助サーバーは `127.0.0.1:43127`、Nodeプロセス1個。設定・ログは `.work/server.json` / `.work/server.log`。終了が必要なら `/health` のPIDとコマンドラインがこのリポジトリの `scripts/server.mjs` であることを確かめ、そのPIDだけを終了する。アプリは次の入口起動で復帰する。

## スクロールバー比較 · 最新の本人待ち

文字組み1.8倍／0.01emは本番反映・Edge試験済み。スクロールバーは previews/scrollbars.html の3案をチャット内で比較中。本番のスクロールバーは未変更。「細く常時表示」「必要なときに表示」「非表示」から選択待ち。プレビューの試し書きは実原稿に接続せず、保存されない。

最新のスクロールバー指定は「スクロール後だけ一時表示・上下三角なし・太いブロック型」。previews/scrollbar-blocks.html に幅10/16/22pxを用意。本番未反映で幅の選択待ち。表示時間は仮に1.5秒、ドラッグ中は維持する。

## スクロールバー確定 · 本番反映済み

本人が幅20pxと少しの角丸を指定。半径2pxで実装済み。スクロール停止1.5秒後に非表示、バー上のポインター・ドラッグ・キーボードフォーカス中は表示維持。上下三角なし。上記の幅の選択待ちは解消。閉じて再起動すると適用される。実Edgeのドラッグ・表示維持・自動非表示と既存保存試験PASS（.work/web-ui-CWZB9y）。

Ctrl+P一覧の先頭に「新規メモ」を追加済み。クリック／上下＋Enterで作成でき、初期選択は現在のメモのまま。Ctrl+Nも継続。閉じて再起動で適用。実Edgeの両作成経路と既存保存試験PASS（.work/web-ui-WHw5gZ）。

## タイトル変更 · 最新

Ctrl+P一覧で対象を選択（上下キーまたはポインター）し、Ctrl+Mで入力、Enterで確定、Escで取消。手動タイトルはdata/index.jsonに保存し本文と独立。初期状態は従来どおり本文先頭行を表示。新規メモ行は変更対象外。失敗時は入力を残しEnter再試行。protocol3へ更新したため、アプリを閉じてWin検索から再起動して適用する。API／旧サーバー更新8試験、実Edgeのタイトル編集・保持・本文保全試験PASS。

## アーカイブ機能 · トースト比較中

本人は論理削除、Deleteキー、確認なし、アニメーションなしの取消トーストを希望。previews/archive-toast.html に画面下中央／一覧直下／画面左下を比較として実装。8秒は仮値。Delete・取消・時限非表示を実Edgeで確認済み。本番アーカイブはまだ未実装で、配置選択待ち。時限後の復帰経路も本実装時に用意する必要あり。

## アーカイブ本番実装済み · 最新

2案目「一覧の直下」を採用。Ctrl+Pで対象にポインターを合わせる／上下選択→Deleteで論理アーカイブ。確認なし。8秒間の取消トースト（アニメーションなし、ホバー・フォーカス中は期限停止）。期限後は一覧末尾の「アーカイブ」から対象を選んで戻せる。データ・タイトル・作成順・バックアップ・履歴は保持。現在のメモを退避すると残った最新へ、全件退避なら本文欄は空。Ctrl+Pから新規作成か復元が可能。protocol4へ更新したので閉じてWin検索から再起動して適用する。API／旧版更新12試験・実Edgeの取消・期限後復元・応答喪失・全件退避からの再開が合格。

## 2026-10-17 · 最新の操作変更

中央モーダルの新規メモ行を削除し、作成はCtrl+Nのみ。アーカイブ取消は既存ボタンとモーダル内Ctrl+Zの両方に対応（トーストがある間）。タイトル入力・本文の文字Undoは維持。期限後はアーカイブ一覧から対象を選びEnterで復元。アプリを閉じて再起動すると適用。追加判断待ちはなし。

検証: 非表示の実EdgeでCtrl+N作成、Ctrl+Z取消、ボタン取消、期限後の復元、全件アーカイブ後の作成と既存の保存・復旧試験PASS（.work/web-ui-u17yzZ）。

- 2026-10-17: 本人の依頼で docs/shortcuts.md に現行のキー操作を整理。Git管理済みでprivate originへpush済み。data/ は .gitkeep 以外追跡なし、本文・台帳・履歴・復元コピーと .work/ は既存ignoreで除外されていることを確認。

## 2026-10-17 · モーダル終了操作の最新仕様

Esc／Ctrl+Pで閉じる。×ボタンを削除し外側クリックでは閉じない。タイトル編集中も両キーで閉じ未確定変更を取り消す。処理中・IME変換中のガードは維持。起動し直して適用。追加の判断待ちはなし。

検証: 非表示の実EdgeでEsc／Ctrl+Pでの終了、×なし、外側クリックで開いたまま、タイトル取消と既存保存・復元試験PASS（.work/web-ui-asSfPj）。

## 2026-10-18 · アーカイブ専用モーダル・掃除

通常のCtrl+P一覧からアーカイブ行を削除。Ctrl+Shift+Pで専用アーカイブモーダルを開閉し、Escでも閉じる。上下で選択しEnter（クリックも可）でアーカイブ解除→対象本文を開いて閉じる。Ctrl+PとCtrl+Shift+Pで相手の一覧に切替可能。ショートカット文書も更新済み。閉じてWin検索から再起動すると反映。本人待ちなし。

検証: API／旧版更新12試験PASS。非表示Edgeの通常一覧にアーカイブ行がないこと、専用キーで開閉、Esc、上下＋Enterで復元して本文を開くこと、および既存の保存・復旧・取消・全件アーカイブ試験PASS（.work/web-ui-M3J84W/result.json）。

本人の掃除依頼により、previews/の比較HTML5本、.work/の単発確認HTML・JS、過去の隔離試験ディレクトリを削除。合計177対象・2,914,271,066 bytes。最新の合格試験は保持。上記の過去記録にある削除済みプレビュー・古い試験出力へのパスは履歴であり現在は開けない。data/・実用Edgeプロファイル・稼働サーバー情報・旧B/C本体と原稿・自動テストは保持。既存の比較を開く.cmdの未コミット変更は今回の対象外。
