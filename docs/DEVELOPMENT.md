# minimal-editor 開発ガイド

> 外から読む人向けの案内はリポジトリ直下の [README.md](../README.md)。この文書は開発を続けるための詳細。

2026-12-07: 本人の指示でネイティブ版を凍結し、ブラウザ版を既定にした（2026-10-18 から 12-07 まではネイティブ版が既定）。2026-12-12: 本人の指示でネイティブ版（ソース・試験・構築スクリプト・docs・`ネイティブ版.vbs`）を削除した。読み返すときは削除前の最終コミット `38e9c24` から（例: `git show 38e9c24:docs/native-comparison.md`、`git show 38e9c24:docs/native-memory-options.md`）。

AIと独立して一人で文章を書くための、設定機能すら持たないミニマルエディターを自作するプロジェクト(本人の構想 2026-10-14)。

- 作業ルール: [CLAUDE.md](../CLAUDE.md)。要件と設計の基準: [design.md](design.md)
- 最初の依頼(2026-10-14、経緯の記録): [parent-session-prompt.md](parent-session-prompt.md)
- 状態と再開の入口: STATUS.md(親セッションが作る)

## 使い方

この PC では **Win → minimal-editor → Enter**。本文が直接開き、自動で保存される。
Edge のアプリウィンドウ（タブ・アドレスバー無し）が開く。裏で小さな Node のサーバー（127.0.0.1 のみ）が動く。
すでに開いている場合は、そのウィンドウに戻る。設定画面はない。
窓は最大化で開く（Edge の `--start-maximized`。タイトルバー・タスクバーは残り、画面いっぱいに広がる通常の窓。`scripts/launcher.rs` と `scripts/server.mjs` の `openEdge` が渡す。前回通常サイズで閉じていても最大化で開く。すでに窓がある間の起動は前面に出すだけ）。
Edge は専用プロファイル `.work/edge-profile`（普段の Edge とは別フォルダ）を使う。ただし起動引数が無いと、Edge が Windows のアカウントで自動サインインし、同期で普段の Edge の拡張・パスワード・履歴・ブックマークをこのプロファイルへ持ってきて、さらに部品更新で機械学習モデルなどを取ってきて溜める（2026-12-12 に見たのは661MB。Ghostery の拡張も入っていた）。それを止めるため `--disable-component-update`（部品更新を止める）と `--disable-features=msImplicitSignin`（自動サインインを止める。サインインしなければ同期も始まらない）を付ける。付けると新品で約13MB・サインインなしで止まる（非表示 Edge で測った。長期の増え方は未測定）。付ける場所は `scripts/launcher.rs` の `open_edge` と `scripts/server.mjs` の `openEdge`。`tests/edge_desktop.py` が意図的に引数無しで開く「普通の窓」は、サインインされる側の対照になる。

起動の経路: スタートメニューの `minimal-editor.lnk` → `wscript.exe scripts\app.vbs` → `build\launcher.exe`（`scripts/launcher.rs`、`scripts/build-launcher.ps1` で作る）。窓の検出・サーバーの起動・Edge の起動を PowerShell 無しで行う。`build/launcher.exe` が無い環境（clone 直後）では `app.vbs` が `launch-editor.ps1`（→ `focus-editor.ps1`・`bootstrap.mjs`）を呼ぶ。同じ結果で、遅いだけ。ランチャーは、`server.json` が無い・古い protocol のサーバーが残っている等の例外を `launch-editor.ps1` に任せるので、サーバーの入れ替えの規則は `bootstrap.mjs` / `upgrade-server.ps1` だけが持つ。サーバーの protocol を上げるときは `launcher.rs`・`bootstrap.mjs`・`server.mjs` の3か所を合わせる（`tests/launcher-source.test.mjs` が検査する）。

本文は `data/web.txt` と `data/memos/<ID>.txt`（UTF-8）、一覧は `data/index.json`。バックアップ・履歴・保存失敗時の復元用コピーを保持する。
切替時にネイティブ版の14件を移した。移行前のブラウザ版の一式は `data/web-adoption/2026-12-07/web-before/`。ネイティブ版の原稿（`data/native-next/`、切替時点のもの）は Git 管理外のファイルとして手元に残してあり、どのコードからも読まれない。2台目の PC は 2026-12-12 に同じ移行をした（28件。[STATUS.md](STATUS.md) の同日の項）。

旧C は `pythonw prototypes/tk/editor.py` で直接開く（A と C の比較ページ・`比較を開く.cmd`・`scripts/launch.vbs` は 2026-12-12 に削除した。`/api/launch` はその比較ページ専用の入口だったが、サーバーに残っている）。

| V0 | 入力欄 | 本文 |
|---|---|---|
| 既定 · A · Edge | HTML textarea、Edge app window | `data/web.txt`、`data/memos/<ID>.txt` |
| C · Python | Python + Tk Text | `data/tk.txt` |

本文・バックアップ・ブラウザープロファイルは Git 対象外。設定画面、AI 機能、クラウド連携は無い。

## 再構築

既定のブラウザ版は構築が要らず、既存の Node 24・Edge・PowerShell で動く。追加の依存パッケージはない。Rust は任意のランチャー（`scripts/launcher.rs`）の構築用。PythonはGUI検証と旧Cに使う。

```powershell
pwsh -ExecutionPolicy Bypass -File scripts/install-shortcut.ps1
```

起動を速くするランチャーは任意: `pwsh -ExecutionPolicy Bypass -File scripts/build-launcher.ps1`（Rust が要る。`build/launcher.exe` は Git 対象外）。

`install-shortcut.ps1` はスタートメニューに `minimal-editor.lnk` を1個作る。旧比較用 `Minimal Editor.lnk` がこのリポジトリのものと確認できた場合だけ置き換える。
ブラウザ版と旧C の再現試験は `scripts/test.ps1`。起動時間の前後比較は `tests/launch_bench.py`（非表示デスクトップで `scripts/app.vbs` を実際に走らせ、冷えた状態・サーバー稼働中・最小化した窓の3状態を測る）。GUI は非表示、テスト本文は `.work` に隔離。`tests/gui_desktop.py` は非表示デスクトップの試験が共有する Win32 の補助関数。
測定条件と限界は [検証記録](verification.md)、判断は [判断ログ](decisions.md) を参照。
