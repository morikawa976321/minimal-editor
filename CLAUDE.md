# minimal-editor

本人が「AIと独立して一人で文章を書く」ために自作するミニマルエディター。要件と設計の基準は [docs/design.md](docs/design.md)、使い方と構成は README.md と docs/DEVELOPMENT.md、いまの状態は docs/STATUS.md、判断の履歴は docs/decisions.md。

- 直す・足すのはブラウザ版(`prototypes/web/`・`scripts/`)だけ。ネイティブ版は 2026-12-12 に本人の指示で削除した(読み返すときは削除前の最終コミット `38e9c24`。例: `git show 38e9c24:docs/native-comparison.md`)。
- 設定画面・AI 機能・クラウド連携は足さない(要件。docs/design.md)。
- GUI の確認は、非表示デスクトップ・ヘッドレスなど本人の作業を邪魔しない方法で行い、本人の画面・キーボード・クリップボードを奪わない(窓の前面化・キー送出・クリップボード書き換えをしない)。レジストリ・サービス・環境変数を永続的に変えない。
- 公開リポジトリ(2026-12-07 時点)。原稿(`data/`)・個人情報・鍵をコミットしない。
