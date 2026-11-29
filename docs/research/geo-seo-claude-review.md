# 参考実装レビュー — Issue #2

状態：レビュー用提案（承認済み仕様ではない）。調査日：2026年11月30日（JST）。公開ソースの静的調査のみ。インストール・実行・実サイト監査・上流コード転載は未実施。初期整備PR #1とは独立した変更だが、同PRの公開情報の境界を遵守した。

## 1. 調査対象と再利用方針
上流： https://github.com/zubair-trabzada/geo-seo-claude
固定コミット：[989cae01e8ebbc42a9ec798eb9e7cb423f5ec89c](https://github.com/zubair-trabzada/geo-seo-claude/commit/989cae01e8ebbc42a9ec798eb9e7cb423f5ec89c)。
[LICENSE](https://github.com/zubair-trabzada/geo-seo-claude/blob/989cae01e8ebbc42a9ec798eb9e7cb423f5ec89c/LICENSE) はMIT（著作権者：2026 Zubair Trabzada）。将来コードまたは実質的部分を再利用する場合、著作権表示と許諾文を維持し、依存ライブラリのライセンスも確認する。提案：採用ルールを独自実装し、スクリプト・プロンプト・インストーラー・数値評価基準を移植しない。本プロジェクト自体のライセンスは未決定。

## 2. 確認したアーキテクチャ
メインSkillがコマンドを振り分け、監査Skillがページ探索、5つの専門エージェントへの委譲、結果集約を行う。Python補助スクリプトはHTML・robots.txt・サイトマップの取得と文章採点を担当する。専門Skillは引用適性、クローラー、llms.txt、ブランド言及、プラットフォーム別最適化、構造化データ、技術的SEO、コンテンツ品質を扱う。レポート・比較・商用業務支援は付随機能。責務分割の参考になるが評価指標の妥当性の証明ではない。

固定コミットにおける参照箇所：
- geo/SKILL.md 63–148行：オーケストレーション、重み、専門Skill。
- skills/geo-audit/SKILL.md 25–163行：探索、制限、委譲、採点・重大度。
- scripts/citability_scorer.py 26–100、247–308行：空白分割、英語パターン、取得と採点。
- scripts/fetch_page.py 36–200、210–321、325–350、414–470行：取得・解析、robots、llms.txt、サイトマップ。
- skills/geo-technical/SKILL.md 26–367、368–440行：8技術領域とエージェント対応指標。
- skills/geo-crawlers/SKILL.md 25–119行：ボット分類。
- skills/geo-schema/SKILL.md 27–143行：マークアップ検出・検証・型。
- skills/geo-content/SKILL.md 31–226行：品質評価、単語数、可読性、鮮度。
- skills/geo-platform-optimizer/SKILL.md 25–220行：媒体別評価。
- skills/geo-brand-mentions/SKILL.md 25–200行：媒体の重み。
- skills/geo-llmstxt/SKILL.md 33–211行：形式と採点。
上記は参照箇所であり、全行の網羅的な保証ではない。

## 3. 一次情報
2026年11月30日時点の参照先。ルールに出典、版または確認日、適用条件を記録する。公式推奨、プロトコル要件、独自方針、仮説を区別する。リンク先は更新され得る。

| ID | 一次情報 |
|---|---|
| G1 | [Google generative AI optimization guide](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide) |
| G2 | [Google AI features](https://developers.google.com/search/docs/appearance/ai-features) |
| G3 | [Google technical eligibility](https://developers.google.com/search/docs/essentials/technical) |
| G4 | [Google pagination](https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading) |
| G5 | [Google canonicalization](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls) |
| G6 | [Google JS SEO](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics) |
| G7 | [Google LocalBusiness](https://developers.google.com/search/docs/appearance/structured-data/local-business) |
| G8 | [Google structured data guidelines](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) |
| G9 | [Google helpful content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content) |
| G10 | [Google-Extended](https://developers.google.com/crawling/docs/google-extended) |
| G11 | [Google documentation changes](https://developers.google.com/search/updates) |
| G12 | [Google review snippets](https://developers.google.com/search/docs/appearance/structured-data/review-snippet) |
| O1 | [OpenAI bots](https://developers.openai.com/api/docs/bots) |
| A1 | [Anthropic bots](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) |
| P1 | [Perplexity crawlers](https://docs.perplexity.ai/docs/resources/perplexity-crawlers) |
| R1 | [RFC 9309](https://www.rfc-editor.org/rfc/rfc9309) |
| S1 | [Schema.org Restaurant](https://schema.org/Restaurant) （確認時点では開発版。実装時にリリース版を固定） |
| L1 | [llms.txt proposal v2.1](https://llmstxt.org/) （2026-11-28更新） |

## 4. 評価候補と採否案
D＝提供された観測データによる決定論的検証、S＝意味的判断、O＝外部観測。採用・修正・延期・不採用は提案。判定が決定論的でもSEO上の意味は仮説である場合がある。順位改善は保証しない。

| 候補ID | 評価対象 | 手法 | 根拠 | 採否案・範囲 |
|---|---|---|---|---|
| HTTP-01 | HTTP状態、リダイレクト、HTTPS | D | G3・独自方針 | 採用。公開予定ページを対象とし、リダイレクト全体の確認には観測が必要。 |
| IDX-01 | meta robots・X-Robots-Tag | D | G2/G3/G6 | 採用。意図したインデックス可否と照合。クロール拒否とnoindexを区別。 |
| IDX-02 | canonicalの構文・競合 | D | G5 | 修正。canonicalはシグナルであり全ページ必須ではない。HTML・ヘッダー・意図を照合し、Google選択URLは推定しない。 |
| IDX-03 | ページネーション | D | G4 | 修正。異なるページには固有URL・canonical。先頭への一律集約を避ける。 |
| IDX-04 | 重複、パラメータ、絞り込み、hreflang、階層 | D/S | G4/G5・独自方針 | 後段で修正。ページ分類と観測グラフが必要。単一ページからインデックス肥大を推定しない。 |
| ROB-01 | robots解析・ボットとURLごとの判定 | D | R1・事業者資料 | 修正。グループ・最長一致・状態コードを正しく扱い、一律採点しない。 |
| ROB-02 | ボットの目的・運用者方針 | D | O1/A1/P1/G2/G10 | 修正。検索、学習、ユーザー起点、その他を分離。 |
| ROB-03 | 実クローラー到達性・WAF | O | O1/P1 | 延期。robots宣言は実アクセスと異なる。UA模倣は到達性を証明しない。WAF回避・自動許可は行わない。 |
| MAP-01 | サイトマップXML・掲載URL | D | 独自方針・G3/G5 | 限定採用。提供データの構文・整合性を確認。欠如だけでインデックス失敗としない。 |
| HTML-01 | 初期HTML、見出し、title、本文、リンク | D | G1/G6・独自方針 | 採用。根拠抽出。見出しの欠如・文字数だけで順位低下を断定しない。 |
| HTML-02 | 初期HTMLと描画後の内容・リンク | D | G6 | 修正。提供スナップショットを比較。全ボット共通のJS処理の仮定を置かず、ブラウザ収集は後段。 |
| SCHEMA-01 | 構造化データの構文・型 | D | S1/G7/G8 | 採用。JSON-LD解析、語彙準拠、Googleの機能適格性、独自充足基準を分離。他形式は後段。 |
| SCHEMA-02 | 必須・推奨プロパティ | D | G7/G8/S1 | 型・ページごとに修正。全型共通必須項目・AI専用schemaの要件を設定しない。 |
| SCHEMA-03 | 表示情報と構造化データの整合性 | D/S | G8/G12・独自方針 | 採用。明確な矛盾を検出し、曖昧さは要レビュー。レビュー・評価・価格を捏造しない。 |
| TECH-01 | モバイル表示、情報同等性、アクセシビリティ | D/S/O | 独自の利便性方針 | 延期。ブラウザ観測が必要。viewportタグから品質を推定しない。 |
| TECH-02 | Core Web Vitals、TTFB、キャッシュ、画像、CDN | D/O | 測定法は未レビュー | 延期。ラボ・実測と条件を区別。リソース数から自動採点しない。 |
| TECH-03 | セキュリティヘッダー・TLS | D/O | 独立のセキュリティ方針 | 別監査として延期。GEO採点に含めず、実サイト探索なし。 |
| TECH-04 | RFC 8288探索、Markdownネゴシエーション | D/O | 上流仮説・標準確認未完了 | 実験項目として延期。検索適格性の要件にしない。 |
| SEM-01 | 引用適性 | S | G1/G9・仮説 | 修正。根拠付き事実抽出・クエリ関連性。英語単語数・正規表現採点は不採用。 |
| SEM-02 | E-E-A-T、可読性、鮮度、著者 | S | G9・独自方針 | 信頼性、正確性、文脈、鮮度に修正。数値代理評価・固定単語数は不採用。 |
| SEM-03 | AI生成コンテンツ検出 | S | G9 | 不採用。文体から生成主体を推定せず、有用性・正確性を評価。 |
| LLM-01 | llms.txtの存在・形式 | D | L1/G1 | 任意の互換性指標として延期。Google Searchは使用しないと説明。欠如で減点せず、全事業者採用を断定しない。 |
| EXT-01 | ブランド言及・媒体別スコア | O | 上流相関は未検証 | 実観測を延期。固定重み・相関からの因果推論は不採用。 |
| EXT-02 | AI引用・媒体別推奨 | O/S | G1/G2/O1/A1/P1 | 延期。クエリ、製品、日時、地域・言語を記録して引用と正確性を実測。掲載保証なし。 |
| REPORT-01 | 根拠付き報告・比較 | D | 独自方針 | 採用。ルール版を付け、同等条件で比較。PDF・CRM・提案業務はMVP外。 |
| SCORE-01 | 総合GEOスコア | D/S | 上流独自基準 | MVPでは不採用。25/20/20/15/10/10の重みは対象業種の検索・引用実績で校正されていない。 |

## 5. 重要な問題点と反例
- ボット分類：上流はGPTBot遮断を検索可視性の問題として扱う。O1は検索と学習を分離。A1はClaudeBot、Claude-SearchBot、Claude-Userを、P1はPerplexityBotとPerplexity-Userを区別。Googlebotは検索クロールを制御し、Google-Extendedは別の製品制御トークンで検索順位のシグナルではない（G10）。運用者の方針を評価し、学習許可を強制しない。ユーザー起点の取得はrobotsの扱いが異なる場合があるため事業者別に記録する。
- robots実装：補助関数は現在のエージェントを1つしか保持せず、連続User-agentの共有グループで先行エージェントにルールが割り当てられない。ルートDisallowが存在すると具体的なAllowを考慮せず遮断とし、ワイルドカードの限定Disallowも考慮しない。RFC 9309のグループ一致・最長パス一致・同長時Allow優先に従い、準拠パーサーまたは適合テストを使用。HTTP状態は仕様・事業者の挙動に従う。robots.txtは認可・機密保護手段ではない。
- ページネーション：上流は先頭または全件表示へのcanonicalを推奨。G4は異なるページに別々のcanonical URLを推奨。一覧・絞り込みへ一律適用しない。
- JS：上流はAIクローラーがJSを実行しないと仮定するが、G6はGoogleの描画・インデックス処理を説明。初期HTML提供は堅牢性・移植性の指標であり全事業者の挙動の証明ではない。
- 構造化データ：語彙に全型共通の必須プロパティはない。G7はGoogle機能要件、G8は正確で表示内容に一致する情報、G12はレビュー固有制約を定める。G1/G2はAI専用schemaを要求しない。FAQ/HowToの前提は時期によって変わる。G11は2026年のFAQリッチリザルト廃止を記録。GEO必須としない。
- 引用・コンテンツ：空白分割と英語パターンは日本語に不適切。134〜167単語、英語可読性、2,000単語の媒体別基準は対象業種で根拠不足。G9はE-E-A-T自体が特定のランキング要因ではないと説明。抽出可能性・有用性を引用確率と混同しない。
- ブランド・媒体：相関は因果的なランキング要因を証明しない。固定重みや引用元選定の主張は事業者確認が取れていない。総合スコアは重複概念を集約し、校正・予測妥当性は未確認。
- 収集：確認した補助関数は指定URLにアクセスする。タイムアウトやページ数制限はSSRF・応答サイズ・リダイレクトの安全境界ではない。網羅的セキュリティ監査ではない。上流インストーラー・収集機能は実行しない。

## 6. レストラン予約サイトへの適応案
店舗詳細、エリア・ジャンル一覧、コース・メニュー、予約入口、規約・案内、非公開・セッション固有ページを区別する。運用者が意図するインデックス可否を指定し、会員・決済等の非公開ページのインデックスを求めない。一覧は単一Restaurantエンティティではない。
- 店舗詳細：名称、所在地、例外を含む営業時間、料理、メニュー・価格の文脈、公開された予約受付・条件。acceptsReservationsは予約受付の表現で、リアルタイム空席ではない。
- コース・メニュー：1人単位かグループ単位か、税・サービス料、提供期間、人数条件を区別。不明は不明とする。
- 一覧：店舗リンク、ページネーションの整合性。所在地、ジャンル、絞り込みを区別し、全絞り込みを一律インデックス対象にしない。
- 鮮度：観測時刻、有効期間、情報源を記録。ページ更新時刻が古いだけで陳腐化を判定しない。
- 意味的評価：個室、予算、人数などの具体的な意図に根拠ある回答が可能か。不明な空席・適合性は推定せず、予約操作なし。
- 日本語：事実中心の例。全角半角数字、円表記、Unicode、空白を明示的に正規化し原文根拠を保持。税・時間の意味を暗黙に補完しない。

## 7. Issue #3向け架空テストケース案
example.comと完全な架空情報のみ使用。

| ケース | 期待結果 |
|---|---|
| OAI-SearchBot許可、GPTBot拒否 | 意図に合えば検索方針合格。学習拒否は欠陥ではない。 |
| robots共有グループに2エージェント、ルート拒否と具体的許可 | 両エージェントのURL別判定が正しい。 |
| robots観測欠如 | 不明。許可・拒否を推定しない。 |
| 内容が異なる公開一覧2ページ目のcanonicalが1ページ目 | 意図と根拠に基づく指摘。自動修正なし。 |
| 非公開予定ページにnoindex | 公開インデックス評価は適用外。 |
| JSON-LD不正 | 構文不合格。順位低下は断定しない。 |
| 同一提供条件で表示価格8,000円/人、構造化価格9,000 JPY/人 | 根拠付き不一致。 |
| 同一価格の８，０００円と8000 JPY | 明示的な正規化後は一致。 |
| 税・サービス条件不明、またはオファー同一性不明 | 不明。誤って矛盾と判定しない。 |
| 短いが事実を十分含む日本語文 | 英語単語数で減点せず、事実充足度の意味的評価のみ。 |
| llms.txtなし | 任意指標の欠如。SEO不合格ではない。 |
| 描画後スナップショットなし | 描画同等性は不明。不合格にしない。 |

## 8. MVPへの引き継ぎと制約
オフラインのHTTP-01、IDX-01/02、ROB-01/02、HTML-01、SCHEMA-01、SCHEMA-03の限定範囲を提案。IDX-03/MAP-01/HTML-02は十分な観測を必要とし段階導入可能。Issue #3で正確な範囲・契約・言語・配布方法を決定する。各結果にルールID・版、根拠資料・日付、ページ意図、根拠参照、観測日時、合格/不合格/不明/適用外を記録し、必要に応じ重大度を別管理。技術観測を検索掲載、実引用、事業影響と混同しない。

未検証：上流の実行時挙動、網羅的ソース・テスト、正確なランキングアルゴリズム、相関研究の独立検証、Google Search資料の範囲外のBing/Gemini固有挙動、性能基準、実検索結果、日本語意味評価の再現性。明示的なMVP外研究課題であり暗黙の採用事項ではない。実装・CI・実サイト監査は未実施。上流コードは転載せず、識別子と要約のみ使用。公開前確認：公開資料のURL、一般設計、架空例のみ。特定運用者のデータ・セキュリティ設定は含まない。

今後へのフィードバック：事業者資料（ボット役割・リッチリザルト対応等）を定期棚卸しし、ルール変更と評価結果を区別して記録する。変更前に回帰ケースを追加し、妥当な校正まで単一総合スコアを避ける。
