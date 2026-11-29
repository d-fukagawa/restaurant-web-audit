# レストラン固有の監査プロファイル v0.1（Issue #5）

## 目的
店舗の事実が正確・具体的・理解可能に提供され、表示情報と構造化データに矛盾がないかを評価する。検索順位や引用率を保証せず、構造化データの欠如を検索ペナルティとしない。実サイトの情報や顧客・予約記録は使用しない。

## 根拠（2026-11-30確認）
- [Schema.org Restaurant](https://schema.org/Restaurant)：店舗の型とFoodEstablishmentの語彙（servesCuisine、hasMenu、acceptsReservations等）。
- [OpeningHoursSpecification](https://schema.org/OpeningHoursSpecification)：曜日・開始・終了・適用期間。閉店が開店より早い場合の翌日扱い。
- [Offer](https://schema.org/Offer)：価格・通貨などの提供条件を表現する語彙。
- [acceptsReservations](https://schema.org/acceptsReservations)：予約受付の有無または予約先等。リアルタイム空席の意味ではない。
- [Google LocalBusiness](https://developers.google.com/search/docs/appearance/structured-data/local-business)：LocalBusiness向け機能要件。Googleの適格性評価とSchema.orgの語彙を分離する。
- [Google structured data policies](https://developers.google.com/search/docs/appearance/structured-data/sd-policies)：表示内容との一致、正確性、関連性。
Schema.orgは参照時に開発版表示（V30.1）だったため、語彙の完全準拠や必須項目の網羅は主張しない。正式な語彙バリデータの導入は別工程。

## 適用条件
| ページ種別 | 評価対象 |
|---|---|
| restaurant | 店名、所在地、営業時間、料理ジャンル、メニュー、予約受付条件、店舗同一性 |
| menu | コース名称、価格、通貨、単位、税・サービス料、提供期間、人数条件 |
| booking_entry | 予約可否の意味、人数条件、キャンセル条件、案内への導線 |
| listing | 店舗詳細への導線、地域・ジャンル、ページネーション（後続工程） |
| policy | キャンセル等の利用条件の説明（意味評価、後続工程） |
| private / other | 本プロファイルの対象外。非公開ページの観測を求めない。 |

公開意図がpublicの対象ページに適用する。意図unknownは不明、privateは適用外。実際の顧客・予約操作や空席取得は行わない。

## ルール候補（初期実装範囲）
| ID | 判定対象・適用条件 | 根拠 | 方法 |
|---|---|---|---|
| REST-01 | restaurant：名称 | 独自の情報品質基準 | 明示観測present/absent/unknown |
| REST-02 | restaurant：所在地 | 独自基準・Restaurantの語彙 | 同上。住所の実在性は検証しない |
| REST-03 | restaurant：営業時間 | 独自基準・OpeningHoursSpecification | 同上。例外、深夜、臨時休業の意味評価は後段 |
| REST-04 | restaurant：料理ジャンル | 独自基準・servesCuisine | 同上 |
| REST-05 | restaurant/menu：メニュー・コース情報 | 独自基準・hasMenu | 同上 |
| REST-06 | restaurant/booking_entry：予約受付の説明 | 独自基準・acceptsReservations | 同上。予約不可の明記も情報充足として合格 |
| REST-07 | menu：価格の単位・税込条件・サービス料・提供期間・人数条件の明示 | 独自基準・Offer | 項目ごとの明示観測。予約可否を推定しない |
| REST-08 | booking_entry：人数条件・キャンセル条件 | 独自基準 | 項目ごとの明示観測。リンク先の実アクセスは行わない |
| SCHEMA-03 | restaurant/menu：同一オファーの表示価格と構造化価格 | Google構造化データ方針・独自の限定判定 | 正規化された価格の厳密比較。前提不明はunknown |

REST-01〜08は公式ランキング要因ではない。観測された欠如を不合格とするが、観測不足は不明とする。SCHEMA-03は同一性と条件を明示した価格ペアだけに適用し、JSON-LDがないこと自体を不合格としない。住所の表記揺れ、営業時間の例外、同一店舗の認定などは意味評価または別ルールとして扱う。

## 次の実装向け入出力契約
既存observation v1の予約済みrestaurant_factsを拡張する。観測値を根拠にするため、入力は利用者のローカル手動アノテーションであり、HTMLやJSON-LDからの自動抽出・検証済みの事実ではないと明示する。
- restaurant_facts はnull（未観測）または {presence: {...}, price_pair: null | {...}}。未知キー禁止。presenceは名称name、所在地address、営業時間hours、料理cuisine、メニューmenu、予約受付reservation、price_unit、tax、service_fee、validity、party_size、cancellation の許可キーのみ。値はpresent/absent/unknown。省略はunknown。明確な「なし」「条件なし」の記載はpresent、情報の欠如を確認できた場合だけabsent。評価対象ページでの観測範囲は人間が確認する。
- price_pair は {same_offer: true|false|null, same_conditions: true|false|null, visible: price|null, structured: price|null}。比較対象priceは {amount: 文字列, currency: "JPY", unit: "person"|"group", tax: "included"|"excluded", service_fee: "included"|"excluded"|"none"}。日付・提供期間・人数等は same_conditions が true と確認された場合のみ比較。unit/tax/service_fee が異なる場合も比較不能でunknown。
- amount は全角数字・全角カンマを対応するASCIIに置換し、整数円の桁区切り（3桁）と末尾の円を限定的に許容。負数、範囲、約・〜、小数、誤った区切りは推定せずunknown（型・サイズの不正は入力エラー）。金額は最大9桁。currency=JPY以外は対象外でunknown。一般的なUnicode正規化で異なる意味を同一化しない。
- same_offer/same_conditions が true でない、片側欠如、通貨・単位・税・サービス料の前提が不明な場合、金額の差を不合格としない。同一前提の正規化金額が等しければpass、異なればfail。
- 新しいルールは既存レポート契約を継承し、根拠位置として固定JSON Pointerのみを返す。複数項目はsubjectに固定の項目名を使用。reason/recommendationに観測値を転記しない。新しいruleset_versionを付け、既存7ルールの挙動を維持する。
- 入力上限は既存MVPと同じ。price_pairのamountは64文字以内。生の店舗情報は必要ない。

## 日本語の架空例
すべてexample.comの架空観測。以下のfixture仕様を次工程のテストへ引き継ぐ。

| ケース | 入力・表示例 | 期待結果 |
|---|---|---|
| 店名・住所あり | 架空亭、架空市架空町1 | REST-01/02 pass |
| 営業時間欄を確認し掲載なし | hours=absent | REST-03 fail（独自品質基準） |
| 営業時間を未調査 | hours省略 | REST-03 unknown |
| 予約不可の明記 | 予約を受け付けていません | REST-06 pass |
| 同一条件で価格一致 | ８，０００円 / 8000 | SCHEMA-03 pass |
| 同一条件で価格相違 | 8,000円 / 9000 | SCHEMA-03 fail |
| 税条件が異なる | 税込 / 税別 | SCHEMA-03 unknown |
| グループ単位と1名単位 | group / person | SCHEMA-03 unknown |
| 同一オファー・提供条件不明 | same_offer=null | SCHEMA-03 unknown |
| 価格帯・誤区切り | 8,000〜10,000円 / 80,00 | SCHEMA-03 unknown |
| JSON-LDなし | structured=null | SCHEMA-03 unknown、ペナルティとはしない |
| 一覧・非公開ページ | listing/private | RESTルール適用外 |

## 意味的評価と外部観測への引き継ぎ
意味評価では質問への根拠付き回答可能性、情報の鮮度、条件・例外の説明、店舗の同一性を別枠で扱う。初期実装でpresentを真実性・文章品質・ランキング要因とみなさない。実際のAI引用は別途観測し、意味評価スコアと混同しない。

## レビュー記録
ページ種別・適用条件・一次情報と独自基準・架空日本語例と異常ケース・情報境界を確認。今回の成果物は定義であり実装・実行テストは未実施。上流コードの転載や実サイトへのアクセスなし。次の実装Issueで契約拡張、ルール実装、回帰テスト、CI成功、README更新を行う。
