# ローカルでの監査手順

本ツールの目的は、利用者が取得・秘匿化した観測データの検証である。監査対象へのアクセス権限と、データの保存・AIへの送信可否は利用者が管理する。公開リポジトリや公開CIで実業務の監査を実行しない。

## 1. 準備
Python 3.11以上。リポジトリは信頼できる取得元とコミットを確認して取得する。追加依存なし。まず架空データで動作を確認する。

```sh
python3 -m unittest discover -s tests -v
python3 -m restaurant_web_audit tests/fixtures/restaurant_profile.json
```

## 2. 観測データの準備
許可された利用者が自身の環境で、初期HTML、実際に受信したHTTP状態、許可ヘッダー、同一オリジンのrobots.txtとそのHTTP状態を取得する。初期HTMLと描画後DOMは区別し、観測していない項目を推定しない。個人情報、セッション識別子、認証情報、機微なURL・クエリ等を除去する。本ツールは取得・秘匿化そのものを自動実行しない。

観測ファイルと出力先はリポジトリ外のアクセス制限されたディレクトリに置く。以下は架空のメタデータJSON例（実際の時刻・状態・意図は利用者の観測に従う）。

```json
{
  "schema_version": 1,
  "observed_at": "2026-11-30T00:00:00Z",
  "page_url": "https://example.com/shops/sample",
  "page_type": "restaurant",
  "index_intent": "public",
  "status": 200,
  "headers": {"content-type": "text/html"},
  "robots": {"status": 200},
  "crawler_policy": {"oai-searchbot": "allow", "gptbot": "deny"}
}
```

robotsのファイルを提供しない場合、robotsキーを省略するかnullとする。HTMLを提供しない場合もnullまたは省略。ヘッダーが未観測ならnullまたは省略、観測して該当ヘッダーがないなら空オブジェクト。観測時刻、ページ種別、公開意図、対象URLは必須。店舗情報を手動で確認した場合はrestaurant_factsを追加できる（[プロファイル仕様](restaurant-profile.md)）。

## 3. 組み立て・監査
以下のコマンドはリポジトリのルートから実行する。local-auditはリポジトリ外にあらかじめ作成し、利用者のみが読めるように設定する。未取得ファイルの引数はハイフンで省略できる。既存の出力ファイルを上書きしないよう保存先を選ぶ。

```sh
python3 -m restaurant_web_audit.prepare "$HOME/local-audit/meta.json" "$HOME/local-audit/page.html" "$HOME/local-audit/robots.txt" > "$HOME/local-audit/observation.json"
python3 -m restaurant_web_audit "$HOME/local-audit/observation.json" > "$HOME/local-audit/report.json"
```

prepareの標準出力には観測データそのものが含まれる。端末ログ、共有チャット、公開CIへ出力しない。エラー終了時は不完全な出力を使用せず、終了コードを確認する。

## 4. 結果の解釈
passはそのルールの観測基準に合致したこと、failは観測された不一致、unknownは根拠不足または未対応、not_applicableは適用外。処理の終了コード0は評価成功を示し、全ルール合格を意味しない。evidenceは観測JSON内の位置であり、報告に観測値を転記しない。結果は自動修正しない。検索順位・AI引用・事実の真実性を証明するものではない。

## 5. 安全境界
- 実際の観測データ・レポートをコミット、Issue、PR、Actions、外部AIに送信しない。外部AIへの利用は別途明示的な許可が必要。
- 監査処理はネットワーク・ブラウザ・認証・フォーム送信を行わない。
- prepareが読み込むパスは利用者が指定したCLI引数のみ。メタデータの値をパスや命令として解釈しない。
- 実データの収集・保存・秘匿化の適切性を自動保証するものではない。業務環境の規約を優先する。
