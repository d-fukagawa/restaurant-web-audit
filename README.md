# restaurant-web-audit

AI時代の検索最適化を検証するプロダクトです。レストラン検索・予約サイトの技術的SEO、情報品質、AI検索の実測を分離して扱います。

## オフラインMVP（v0.2）
Python 3.11以上。追加ライブラリや認証情報は不要です。リポジトリのルートで実行してください。

```sh
python3 -m unittest discover -s tests -v
python3 -m restaurant_web_audit tests/fixtures/restaurant.json
python3 -m restaurant_web_audit tests/fixtures/restaurant_profile.json
```

架空の観測JSONが入力例です。利用者が安全に取得・秘匿化したJSONをローカルで用意する場合は、リポジトリ外に置いてそのパスを指定してください。出力はJSON（標準出力）、終了コード0は評価処理成功（不合格を含む）、2は入力・処理エラーです。

## 評価範囲
HTTP状態・HTTPS、インデックス制御、canonical、robots.txtの明示方針との整合、タイトル・主見出し、JSON-LDのJSON構文を評価します。結果は合格・不合格・不明・適用外に分類し、ルールID、版、根拠資料、入力内の根拠位置、理由、改善案を返します。

店舗情報の充足度と価格整合性（REST-01〜08、SCHEMA-03）は、利用者の手動アノテーションを評価します。初期HTMLやJSON-LDからの自動抽出ではありません。情報の存在と真偽・検索順位を混同しません。比較条件が不明な価格は不明とします。詳細は[レストラン監査プロファイル](docs/restaurant-profile.md)。

## 制約
- ネットワーク収集、ブラウザ実行、AI API、総合スコア、実際の検索順位・引用率の評価は未実装。
- robots.txtはASCIIの限定プロファイルで、対応外のURL・構文・応答状態は不明とします。RFC 9309への完全準拠は主張しません。
- HTML解析は初期HTMLの限定的な検証でありブラウザDOMの再現ではありません。canonicalのHTTP Link構文も限定対応です。
- JSON-LDはJSON構文の検証であり、語彙準拠、データの正しさ、リッチリザルト適格性を保証しません。
- 監査結果や入力の機微情報を公開リポジトリ、Issue、PR、Actionsにアップロードしないでください。対象URL・観測値をレポートに転記しない設計ですが、レポート自体も非公開として扱ってください。
- 実データの取得・秘匿化・保存先・隔離環境は利用者側で管理してください。実サイト監査は別途許可が必要です。

## 観測データの作成支援

取得・秘匿化済みのHTMLとrobots.txtをローカルのメタデータJSONに組み込むCLIを提供します。利用方法・情報境界は[ローカルでの監査手順](docs/local-use.md)を参照してください。通信・秘匿化処理そのものは行いません。

## 意味的評価（実験段階）

[レストラン検索意図・情報品質評価Skill](skills/restaurant-semantic-audit/SKILL.md)を明示的に参照させ、許可されたAI環境で架空または明示的に許可された観測事実を評価できます。[利用・検証仕様](docs/semantic-audit.md)を参照してください。CLIの決定論的結果とは分離し、モデルの一貫性・実際のAI引用率は未検証です。

## 設計・運用
- [MVP仕様](docs/mvp-contract.md)
- [参考実装レビュー](docs/research/geo-seo-claude-review.md)
- [セキュリティ方針](SECURITY.md)
- [開発計画](docs/project-plan.md)
