"""決定論的な評価。観測値を結果本文へ転記しない。"""
import re
from urllib.parse import urlsplit, urljoin
from .contract import BOTS, InvalidInput, strict_json, validate, valid_url
from .html_observation import Page
from .robots import allowed
from .restaurant_profile import restaurant_findings, RULE_IDS as REST_RULE_IDS, RECOMMEND as REST_RECOMMEND

RULE_IDS = {"HTTP-01", "IDX-01", "IDX-02", "ROB-01", "ROB-02", "HTML-01", "SCHEMA-01"} | REST_RULE_IDS
RECOMMEND = {
    "HTTP-01": "公開ページの応答状態とHTTPSを確認してください。",
    "IDX-01": "公開意図とインデックス制御の整合性を確認してください。",
    "IDX-02": "正規URLの宣言と意図を確認してください。",
    "ROB-01": "対象URLのrobotsルールと運用方針を照合してください。",
    "ROB-02": "検索用と学習用の許可方針を個別に定義してください。",
    "HTML-01": "初期HTMLのタイトルと主見出しを確認してください。",
    "SCHEMA-01": "JSON-LDの構文を確認してください。",
    **REST_RECOMMEND,
}

def indexability(page, headers):
    meta = page.robots if page is not None else []
    generic = [v for name, v in meta if name == "robots"]
    header = None if headers is None else headers.get("x-robots-tag", "")
    values = generic + ([] if header is None or ":" in header else [header])
    def tokens(v):
        return {x.strip().lower() for x in v.split(",")}
    if any(tokens(v) & {"noindex", "none"} for v in values):
        return "fail", "汎用のインデックス拒否指示を観測しました。"
    if page is None or headers is None or not page.head_seen or page.incomplete or any(name != "robots" for name, _ in meta):
        return "unknown", "観測が不足、またはボット固有の指示があります。"
    simple = {"", "all", "index", "follow", "nofollow", "noarchive", "nosnippet", "notranslate", "noimageindex"}
    if ":" in header or any(not tokens(v) <= simple for v in values):
        return "unknown", "複雑なインデックス指示は未対応です。"
    return "pass", "観測した汎用指示にインデックス拒否はありません。"

def canonical(page, headers, url, expected):
    if page is None or headers is None or page.base or not page.head_seen or page.incomplete:
        return "unknown", "観測不足、またはbase要素があり解決できません。"
    values = list(page.canonicals)
    link = headers.get("link", "")
    if link:
        # 限定構文のみ。曖昧な複数値や追加パラメータは不明。
        m = re.fullmatch(r'\s*<([^<>]+)>\s*;\s*rel\s*=\s*(?:"canonical"|canonical)\s*', link, re.I)
        if not m:
            return "unknown", "HTTP Linkの構文が対応範囲外です。"
        values.append(m.group(1))
    resolved = set()
    for value in values:
        if not value or any(c.isspace() for c in value):
            return "fail", "正規URLの宣言が不正です。"
        try:
            target = urljoin(url, value)
        except ValueError:
            return "fail", "正規URLの宣言が不正です。"
        if not valid_url(target):
            return "fail", "正規URLの宣言が不正です。"
        resolved.add(target)
    if len(resolved) > 1:
        return "fail", "正規URLの宣言が競合しています。"
    if not resolved:
        return "unknown", "正規URLの宣言が観測されていません。"
    if expected is not None and expected not in resolved:
        return "fail", "宣言が明示された正規URL意図と異なります。"
    return "pass", "観測した宣言に競合や明示意図との不一致はありません。"

def evaluate(observation, catalog):
    o = validate(observation)
    if set(catalog) != RULE_IDS:
        raise InvalidInput("INVALID_INPUT")
    findings = []
    def add(rule, status, reason, evidence, subject=None):
        applicability = {"not_applicable":"not_applicable", "unknown":"unknown"}.get(status, "applicable")
        item = {"rule_id": rule, **catalog[rule], "method":"deterministic",
                "applicability": applicability, "status":status, "evidence":evidence,
                "reason":reason, "recommendation":RECOMMEND[rule]}
        if subject is not None:
            item["subject"] = subject
        findings.append(item)

    def pointers(*keys):
        return ["/" + key for key in keys if key in o and o[key] is not None]

    intent = o["index_intent"]
    page = Page(o["html"]) if o.get("html") is not None else None
    headers = o.get("headers")
    for rule, evidence in (("HTTP-01",pointers("page_url","status","index_intent")),
                           ("IDX-01",pointers("html","headers","index_intent")),
                           ("IDX-02",pointers("html","headers","expected_canonical","index_intent")),
                           ("HTML-01",pointers("html","index_intent"))):
        if intent != "public":
            status = "not_applicable" if intent == "private" else "unknown"
            add(rule,status,"公開インデックス対象外です。" if intent == "private" else "公開意図が不明です。",evidence)
        elif rule == "HTTP-01":
            if o.get("status") is None:
                add(rule,"unknown","HTTP状態の観測がありません。",evidence)
            else:
                ok = 200 <= o["status"] < 300 and urlsplit(o["page_url"]).scheme == "https"
                add(rule,"pass" if ok else "fail","公開ページのHTTP・HTTPS基準を満たします。" if ok else "公開ページのHTTP・HTTPS基準を満たしません。",evidence)
        elif rule == "IDX-01":
            status, reason = indexability(page,headers)
            add(rule,status,reason,evidence)
        elif rule == "IDX-02":
            status,reason = canonical(page,headers,o["page_url"],o.get("expected_canonical"))
            add(rule,status,reason,evidence)
        elif page is None or page.incomplete:
            add(rule,"unknown","初期HTMLの観測が不足または不完全です。",evidence)
        else:
            ok = any(t.strip() for t in page.titles) and any(t.strip() for t in page.headings)
            add(rule,"pass" if ok else "fail","タイトルと主見出しを観測しました。" if ok else "非空のタイトルまたは主見出しが不足しています。",evidence)

    policy = o.get("crawler_policy") or {}
    for bot in BOTS:
        purpose = "検索用" if bot in {"googlebot","oai-searchbot","claude-searchbot"} else "学習用"
        wanted = policy.get(bot)
        evidence = ["/crawler_policy/" + bot] if wanted is not None else []
        add("ROB-02","pass" if wanted is not None else "unknown",
            purpose + "ボットの明示方針があります。" if wanted is not None else purpose + "ボットの明示方針がありません。",evidence,bot)
        actual = allowed(o.get("robots"),o["page_url"],bot) if wanted is not None else None
        if actual is None:
            add("ROB-01","unknown","方針・観測不足、または対応範囲外です。",evidence+pointers("robots","page_url"),bot)
        else:
            ok = actual == (wanted == "allow")
            add("ROB-01","pass" if ok else "fail","robots宣言は明示方針に一致します。" if ok else "robots宣言が明示方針と異なります。",evidence+pointers("robots","page_url"),bot)

    if page is None:
        add("SCHEMA-01","unknown","初期HTMLの観測がありません。",[])
    elif page.incomplete:
        add("SCHEMA-01","unknown","初期HTMLの解析が完結していません。",["/html"])
    elif not page.jsonld:
        add("SCHEMA-01","not_applicable","完結したJSON-LDブロックを観測していません。",["/html"])
    else:
        try:
            for block in page.jsonld:
                strict_json(block)
            add("SCHEMA-01","pass","観測したJSON-LDブロックのJSON構文は有効です。",["/html"])
        except InvalidInput:
            add("SCHEMA-01","fail","不正なJSON構文または未対応のJSON表現があります。",["/html"])
    restaurant_findings(o, add)
    return {"schema_version":1,"observed_at":o["observed_at"],"ruleset_version":"0.2.0","findings":findings}
