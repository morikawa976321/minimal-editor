# minimal-editor

AIから離れて、静かに文章を書くための軽量なエディターです。Windows 用で、Edge のアプリウィンドウ（タブもアドレスバーも無い独立した窓）で開きます。

![minimal-editor の画面](docs/images/readme-screen.jpg)

## 考え方

設定画面を持ちません。フォント、配色、保存のしかたはすべて決め打ちにして、書くこと以外に考えることを減らしています。AI 機能もクラウド同期もありません。

## できること

- **自動保存**：入力するたびに保存し、手動で保存する操作はありません。保存は裏で行うので、保存中も入力が止まりません。IME で変換している間は保存を待ち、確定してから保存します
- **複数のメモ**：名前は1行目から自動で付きます

| キー | 動作 |
|---|---|
| Ctrl+N | 新しいメモ |
| Ctrl+P | メモの一覧 |
| Ctrl+Shift+P | アーカイブの一覧 |
| Ctrl+M | 名前を変える |
| Delete（一覧で） | アーカイブする（8秒以内なら Ctrl+Z で戻せる） |

- **消えない仕組み**：保存の直前のバックアップ、60秒ごとの版の履歴、ほかのプログラムが同じファイルを書き換えたときの退避先を持つ
- **二重に開かない**：すでに開いていれば、そのウィンドウを前に出す
- 英字は Intel One Mono、日本語は BIZ UDGothic で表示します

![メモの一覧](docs/images/readme-picker.jpg)

## 使う

Windows と Node（`node.exe`）、PowerShell 7（`pwsh`）、Edge が必要です。外部のパッケージは使っていないので、構築の手順はありません。

```powershell
git clone https://github.com/morikawa976321/minimal-editor.git
cd minimal-editor
pwsh -ExecutionPolicy Bypass -File scripts/install-shortcut.ps1  # スタートメニューに登録（任意）
```

登録すると、Win キー → `minimal-editor` → Enter で開きます。登録しない場合は `ブラウザ版.vbs` を開きます。

Rust があれば `pwsh -ExecutionPolicy Bypass -File scripts/build-launcher.ps1` で小さなランチャー（`build/launcher.exe`）を作れます。起動が約1.7秒から約0.4秒（すでに開いている窓を前に出すだけなら約1.1秒から約0.1秒）になります。作らなくても動きます（PowerShell 経由で起動し、遅いだけ）。

メモは `data/memos/<ID>.txt`（最初の1件は `data/web.txt`）に UTF-8 のテキストで保存されます。`data/` は Git の管理外です。

## 更新する

`git pull` の後、開いているエディターを閉じてから開き直します。

## 構成

画面は1枚の HTML（`prototypes/web/editor.html`）、保存は 127.0.0.1 だけで待ち受ける小さな Node のサーバー（`scripts/server.mjs`）です。

試作の段階では複数の方式を並べて作り、使い比べました。比べた残りの版も残しています。

| 版 | 方式 |
|---|---|
| 既定 | ブラウザ（HTML の textarea を Edge のアプリウィンドウで開く） |
| ネイティブ（更新停止） | Rust + Win32 Rich Edit |
| B | Rust + Win32 EDIT |
| C | Python + Tk |

## 文書

- [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) — 再構築、試験の走らせ方、旧版の扱い
- [docs/shortcuts.md](docs/shortcuts.md) — キー操作の一覧
- [docs/native-comparison.md](docs/native-comparison.md) — 版の比較

## ライセンス

[MIT](LICENSE)
