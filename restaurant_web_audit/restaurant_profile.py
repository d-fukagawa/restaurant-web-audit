"""店舗情報の手動アノテーション評価。自動抽出・真偽確認は行わない。"""
import re

FIELDS = {"name","address","hours","cuisine","menu","reservation","price_unit","tax","service_fee","validity","party_size","cancellation"}
RULES = (
    ("REST-01", ("restaurant",), ("name",)),
    ("REST-02", ("restaurant",), ("address",)),
    ("REST-03", ("restaurant",), ("hours",)),
    ("REST-04", ("restaurant",), ("cuisine",)),
    ("REST-05", ("restaurant","menu"), ("menu",)),
    ("REST-06", ("restaurant","booking_entry"), ("reservation",)),
    ("REST-07", ("menu",), ("price_unit","tax","service_fee","validity","party_size")),
    ("REST-08", ("booking_entry",), ("party_size","cancellation")),
)
PRICE_FIELDS = {
    "unit":{"person","group"},
    "tax":{"included","excluded"},
    "service_fee":{"included","excluded","none"},
}
RULE_IDS = {r[0] for r in RULES} | {"SCHEMA-03"}
RECOMMEND = {r[0]:"対象項目の公開説明と観測範囲を確認してください。" for r in RULES}
RECOMMEND["SCHEMA-03"] = "同一提供条件で表示価格と構造化価格の整合性を確認してください。"

def validate_facts(facts, require):
    if facts is None:
        return
    require(isinstance(facts, dict) and facts.keys() <= {"presence","price_pair"})
    p = facts.get("presence")
    if p is not None:
        require(isinstance(p,dict) and p.keys() <= FIELDS)
        require(all(isinstance(v,str) and v in {"present","absent","unknown"} for v in p.values()))
    pair = facts.get("price_pair")
    if pair is None:
        return
    require(isinstance(pair,dict) and pair.keys() <= {"same_offer","same_conditions","visible","structured"})
    for k in ("same_offer","same_conditions"):
        require(pair.get(k) is None or type(pair[k]) is bool)
    for side in ("visible","structured"):
        price = pair.get(side)
        if price is None:
            continue
        require(isinstance(price,dict) and price.keys() <= {"amount","currency"} | PRICE_FIELDS.keys())
        amount = price.get("amount")
        require(amount is None or (isinstance(amount,str) and len(amount) <= 64))
        currency = price.get("currency")
        require(currency is None or (isinstance(currency,str) and re.fullmatch(r"[A-Z]{3}",currency)))
        for key, choices in PRICE_FIELDS.items():
            value = price.get(key)
            require(value is None or (isinstance(value,str) and value in choices))

def yen(value):
    if not isinstance(value,str):
        return None
    normalized = value.translate(str.maketrans("０１２３４５６７８９，","0123456789,")).strip(" \t")
    if normalized.endswith("円"):
        normalized = normalized[:-1].rstrip(" \t")
    if not re.fullmatch(r"(?:[0-9]{1,9}|[0-9]{1,3}(?:,[0-9]{3}){1,2})",normalized):
        return None
    return int(normalized.replace(",",""))

def price_status(pair):
    if not pair or pair.get("same_offer") is not True or pair.get("same_conditions") is not True:
        return "unknown"
    a,b = pair.get("visible"),pair.get("structured")
    if a is None or b is None:
        return "unknown"
    if a.get("currency") != "JPY" or b.get("currency") != "JPY":
        return "unknown"
    if any(a.get(k) is None or a.get(k) != b.get(k) for k in PRICE_FIELDS):
        return "unknown"
    x,y = yen(a.get("amount")),yen(b.get("amount"))
    if x is None or y is None:
        return "unknown"
    return "pass" if x==y else "fail"

def restaurant_findings(o, add):
    facts=o.get("restaurant_facts") or {}
    presence=facts.get("presence") or {}
    for rule, types, fields in RULES:
        for field in fields:
            evidence=["/page_type","/index_intent"]
            if o["page_type"] not in types or o["index_intent"]=="private":
                status,reason="not_applicable","対象ページ種別・公開意図ではありません。"
            elif o["index_intent"]=="unknown":
                status,reason="unknown","公開意図が不明です。"
            else:
                if field in presence:
                    evidence.append("/restaurant_facts/presence/"+field)
                observed=presence.get(field)
                status,reason={
                    "present":("pass","手動観測で対象項目の明示を確認しています。"),
                    "absent":("fail","手動観測で対象項目の欠如を確認しています。"),
                }.get(observed,("unknown","対象項目の観測が不足しています。"))
            add(rule,status,reason,evidence,field)
    evidence=["/page_type","/index_intent"]
    if o["page_type"] not in ("restaurant","menu") or o["index_intent"]=="private":
        status,reason="not_applicable","対象ページ種別・公開意図ではありません。"
    elif o["index_intent"]=="unknown":
        status,reason="unknown","公開意図が不明です。"
    else:
        pair=facts.get("price_pair")
        if pair is not None:
            evidence.append("/restaurant_facts/price_pair")
        status=price_status(pair)
        reason={"pass":"手動観測による同一条件の価格が一致します。",
                "fail":"手動観測による同一条件の価格が一致しません。",
                "unknown":"価格または比較前提が不足・対応範囲外です。"}[status]
    add("SCHEMA-03",status,reason,evidence)
