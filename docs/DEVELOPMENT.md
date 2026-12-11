# minimal-editor 開発ガイド

> 外から読む人向けの案内はリポジトリ直下の [README.md](../README.md)。この文書は開発を続けるための詳細。

2026-12-07: 本人の指示でネイティブ版を凍結し、ブラウザ版を既定にした（2026-10-18 から 12-07 まではネイティブ版が既定）。凍結した版の詳細は [両版の案内](native-comparison.md)、[メモリの検討](native-memory-options.md)。

AIと独立して一人で文章を書くための、設定機能すら持たないミニマルエディターを自作するプロジェクト(本人の構想 2026-10-14)。

- 常時の規則: [AGENTS.md](../AGENTS.md)(権限・委譲先・判断の扱い・本人の基準)
- 依頼: [docs/parent-session-prompt.md](parent-session-prompt.md)
- 状態と再開の入口: docs/STATUS.md(親セッションが作る)

## 使い方

この PC では **Win → minimal-editor → Enter**。本文が直接開き、自動で保存される。
Edge のアプリウィンドウ（タブ・アドレスバー無し）が開く。裏で小さな Node のサーバー（127.0.0.1 のみ）が動く。
すでに開いている場合は、そのウィンドウに戻る。設定画面はない。
窓は全画面で開く（Edge の `--start-fullscreen`。`scripts/launcher.rs` と `scripts/server.mjs` の `openEdge` が渡す。すでに窓がある間の起動は前面に出すだけ）。

起動の経路: スタートメニューの `minimal-editor.lnk` → `wscript.exe scripts\app.vbs` → `build\launcher.exe`（`scripts/launcher.rs`、`scripts/build-launcher.ps1` で作る）。窓の検出・サーバーの起動・Edge の起動を PowerShell 無しで行う。`build/launcher.exe` が無い環境（clone 直後）では `app.vbs` が `launch-editor.ps1`（→ `focus-editor.ps1`・`bootstrap.mjs`）を呼ぶ。同じ結果で、遅いだけ。ランチャーは、`server.json` が無い・古い protocol のサーバーが残っている等の例外を `launch-editor.ps1` に任せるので、サーバーの入れ替えの規則は `bootstrap.mjs` / `upgrade-server.ps1` だけが持つ。サーバーの protocol を上げるときは `launcher.rs`・`bootstrap.mjs`・`server.mjs` の3か所を合わせる（`tests/launcher-source.test.mjs` が検査する）。

本文は `data/web.txt` と `data/memos/<ID>.txt`（UTF-8）、一覧は `data/index.json`。バックアップ・履歴・保存失敗時の復元用コピーを保持する。
切替時にネイティブ版の14件を移した。移行前のブラウザ版の一式は `data/web-adoption/2026-12-07/web-before/`。

凍結したネイティブ版は `ネイティブ版.vbs` で開ける。原稿は `data/native-next/` にある切替時点のもので、ブラウザ版とは同期しない。旧B/Cも保持している。旧比較ページは `比較を開く.cmd`。

| V0 | 入力欄 | 本文 |
|---|---|---|
| 既定 · A · Edge | HTML textarea、Edge app window | `data/web.txt`、`data/memos/<ID>.txt` |
| 凍結 · Native | Rust + Win32 Rich Edit | `data/native-next/memos/<ID>.txt` |
| B · Windows | Rust + Win32 EDIT | `data/native.txt` |
| C · Python | Python + Tk Text | `data/tk.txt` |

本文・バックアップ・ブラウザープロファイルは Git 対象外。設定画面、AI 機能、クラウド連携は無い。

## 再構築

既定のブラウザ版は構築が要らず、既存の Node 24・Edge・PowerShell で動く。追加の依存パッケージはない。Rust は凍結したネイティブ版と旧Bの構築用。PythonはGUI検証と旧Cに使う。

```powershell
pwsh -ExecutionPolicy Bypass -File scripts/install-shortcut.ps1
```

起動を速くするランチャーは任意: `pwsh -ExecutionPolicy Bypass -File scripts/build-launcher.ps1`（Rust が要る。`build/launcher.exe` は Git 対象外）。

`install-shortcut.ps1` はスタートメニューに `minimal-editor.lnk` を1個作る。旧比較用 `Minimal Editor.lnk` がこのリポジトリのものと確認できた場合だけ置き換える。
比較版を再構築する場合は `pwsh -ExecutionPolicy Bypass -File scripts/build.ps1`。比較ページは `node scripts/bootstrap.mjs --compare`。
ブラウザ版と旧試作の再現試験は `scripts/test.ps1`。起動時間の前後比較は `tests/launch_bench.py`（非表示デスクトップで `scripts/app.vbs` を実際に走らせ、冷えた状態・サーバー稼働中・最小化した窓の3状態を測る）。凍結したネイティブ版の構築は `scripts/build-native.ps1`、試験は `scripts/test-native.ps1`。GUI は非表示、テスト本文は `.work` に隔離。
測定条件と限界は [検証記録](verification.md)、判断は [判断ログ](decisions.md) を参照。
