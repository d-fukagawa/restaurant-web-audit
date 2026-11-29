# オフラインMVP仕様（v0.1 / Issue #3）

本書はv0.1の基本契約を記録する。v0.2は同じ入力・出力スキーマ版を維持し、restaurant_factsとルールセットを拡張する。詳細はrestaurant-profile.mdを参照。

## 目的・範囲
Issue #2 のレビューと AGENTS.md・SECURITY.md を前提とする。利用者が安全に取得・秘匿化した観測JSONを入力し、根拠付きの検証結果をローカルで得る。公開リポジトリには架空データだけを置く。ネットワーク収集・外部AI・本番連携・自動修正・総合点は実装しない。

## ADR-001：実行環境と配布
Python 3.11以上の標準ライブラリのみ、CLIを採用。JSON、HTMLParser、unittestが利用でき、追加依存・インストーラー・APIキーが不要。Node.jsも候補だが追加のHTMLパーサー依存やセットアップを避けたい。Rubyは業種アプリと独立させたい。最初はGitで取得し、python3 -m restaurant_web_audit <観測JSON> で実行する。パッケージ配布・ライセンス決定は保留。CLI実装はIssue #4。実行環境の隔離は利用者側の責務でもあり、本ツールはサンドボックスではない。

## 責務分離
観測JSON（取得は範囲外）→ 入力検証 → 純粋な評価器 → JSONレポート（標準出力）。ルール表は独立したJSONで管理し、実行ロジックとの整合をテストする。意味的評価Skillsと外部観測は別段階。評価器はファイル・ネットワーク・外部コマンドにアクセスせず、入力値を命令として実行しない。

## 入力契約 observation v1
単一ページのJSONオブジェクト。以下のキーのみ許可し、不明な項目はnullまたは省略。未知キー、不正な型、重複キー、非有限数、UTF-8不正を拒否する。必須はschema_version、observed_at、page_url、page_type、index_intent。値の欠如と空文字・空配列は区別する。

| キー | 型・制約 |
|---|---|
| schema_version | 整数1（bool不可） |
| observed_at | UTCのYYYY-MM-DDTHH:MM:SSZ |
| page_url | 絶対HTTP(S) URL、資格情報なし、フラグメントなし。ネットワークには接続しない |
| page_type | restaurant, listing, menu, booking_entry, policy, private, other |
| index_intent | public, private, unknown（公開インデックス意図を表す。アクセス認可ではない） |
| status | HTTP状態100–599、またはnull |
| headers | 観測済みの場合は小文字名→文字列のオブジェクト。許可名は x-robots-tag, link, content-type のみ。複数行は収集側が順序を保持してカンマ結合。他のヘッダーは持ち込まない |
| html | 観測した初期HTML文字列またはnull。サニタイズ済み・スナップショットとして扱う |
| robots | nullまたは {status: 100–599, body: 文字列またはnull}。page_urlと同一オリジンの観測だけを入力する |
| crawler_policy | オブジェクト。googlebot, oai-searchbot, gptbot, claude-searchbot, claudebot の各キーに allow/deny。未指定は意図不明 |
| expected_canonical | 絶対HTTP(S) URLまたはnull。運用者の明示的な正規URL意図 |
| restaurant_facts | v0.1ではnullのみ。v0.2での拡張は [レストラン監査プロファイル](restaurant-profile.md) を参照 |

入力上限2 MiB（UTF-8バイト）、HTML 1 MiB、robots 128 KiB、URL 4096文字、ヘッダー値8192文字。JSONの過深ネストは異常入力として拒否。標準エラーは固定の日本語エラーコードのみ（入力値・パス・トレースを出さない）。入力は利用者自身が指定するローカルファイル。実データを公開CI・GitHubへ送らない。CLIは出力をファイル保存しない（利用者がローカルでリダイレクト）。結果の公開は禁止。

## 出力契約 report v1
{schema_version:1, observed_at, ruleset_version:"0.1.0", findings:[...]}。対象URLや生のHTML、ヘッダー値、店舗情報、入力パスは出力しない。各findingは rule_id、rule_version、method（deterministic）、basis（standard/provider/project）、source_urls、source_reviewed_at、applicability（applicable/not_applicable/unknown）、status（pass/fail/unknown/not_applicable）、evidence（JSON Pointer文字列配列、値ではなく位置）、reason（固定日本語文）、recommendation（固定日本語文）を持つ。複数ボットの判定には subject（固定ボット名）を付ける。根拠不足はunknown、対象外はnot_applicable。観測時刻は入力の値を使い、順序固定・同一入力とルール版で同一出力。正常に評価できれば終了0（failを含む）、入力・処理エラーは終了2。レポートは診断であり、順位・引用を証明しない。

## Issue #4で実装する評価ルール
| ID | 入力と適用条件 | 判定 |
|---|---|---|
| HTTP-01 | public意図のページ、status、page_url | 2xxかつHTTPSを独自品質基準で合格、その他不合格、観測欠如不明。privateは適用外 |
| IDX-01 | public意図、初期HTMLとheaders | 汎用noindex/none検出で不合格。両方観測済みかつ制限なしで合格。クローラー固有指示・複雑なヘッダーは不明。private適用外 |
| IDX-02 | public意図、HTML canonical、HTTP Link、expected_canonical | 明確な競合や明示意図との不一致は不合格。観測欠如・未対応Link構文は不明。タグ欠如のみは不合格にしない。相対URLはpage_urlを基準に解決（baseタグがある場合は不明） |
| ROB-01 | 同一オリジンrobots、page_url、明示crawler_policy | ボット・URLごとに方針と一致するか。RFC 9309の共有グループ・大文字小文字・最長一致・同長Allow優先・ワイルドカード・末尾$を扱う。ASCII URLの限定実装とし、パーセント符号・非ASCII・未対応構文・4xx/5xx等のHTTP状態は安全側のunknown（404/410のみRFC上のアクセス可能という観測を扱えるが実装初版ではunknownでも可）。全仕様準拠を主張しない |
| ROB-02 | ボット目的 | 検索と学習を区別した方針ルール。検索はgooglebot/oai-searchbot/claude-searchbot、学習はgptbot/claudebot。方針未指定はunknown。学習拒否は独立した運用方針として評価。実到達性は評価しない |
| HTML-01 | public意図、初期HTML | titleとh1の非空テキストの有無を独自品質基準で評価。実際の表示・順位とは別。未観測は不明 |
| SCHEMA-01 | 初期HTML内のJSON-LD | JSON構文を厳格に検証。空の観測、欠如は適用外または不明。語彙・型・リッチリザルト適格性は別ルール、リモートコンテキストを解決しない |

SCHEMA-03（同一オファーの価格整合）と店舗固有の評価はIssue #5以降で扱う。IDX-03、MAP-01、HTML-02も必要な観測仕様が決まってから追加する。HTMLParserはブラウザDOMと異なるため、動的内容・不正マークアップの意味を推定しない。

## 脅威モデル
- 情報漏えい：入力を厳格に限定し、観測値・URL・ファイルパスを出力しない。入力自体は利用者が秘匿化し、ログ・Git・公開CIへ投入しない。出力も非公開とする。
- SSRF・外部送信・予約操作：ネットワーク機能、ブラウザ、外部コマンドを持たない。URLは文字列のみ。
- 注入・リモート参照：HTML/JSONはデータとして解析。eval、テンプレート実行、外部エンティティ、JSON-LDコンテキスト解決を行わない。
- 資源枯渇：入力サイズと深さを制限する。パターン照合は長さ・件数制限を設け、過大なrobotsはunknownとする。正規表現のバックトラックを避ける。
- CI：pull_request/pushのみ。最小権限、架空データ、第三者Actionsをレビュー済みSHAに固定。シークレット・実データなし。ネットワーク利用はCI環境の取得のみで、評価器は通信しない。

## 完了条件と引き継ぎ
Issue #4では架空fixture、上記境界・異常入力・未知・適用外・矛盾・共有グループ・最長一致・同長Allow優先・学習拒否・日本語入力・再現性をテストし、CI成功を実測する。READMEにローカル利用手順と制約を記載する。ルールカタログにはIssue #2の一次情報参照先を使用し、独自基準と事業者推奨を明示する。安全上の制約により実装の完全性を保証しない。実サイトの監査・ライセンス決定は委任外。技術選定は今回の委任に基づく決定であり、変更はADRに記録する。

## 設計レビュー記録
入力契約・結果・ルール版・適用条件・責務分離・脅威モデル・テスト完了条件を確認。曖昧な情報を不合格にしない。実サイト・実データ・外部API・上流コードの転載なし。今回は文書のみのため実行テスト・CI未実施。次工程で実装と仕様の一致を検証する。
