"""入力境界。入力の値を例外メッセージに含めない。"""
import json
import math
import re
from datetime import datetime
from urllib.parse import urlsplit

MAX_INPUT = 2 * 1024 * 1024
BOTS = ("googlebot", "oai-searchbot", "gptbot", "claude-searchbot", "claudebot")
PAGE_TYPES = {"restaurant", "listing", "menu", "booking_entry", "policy", "private", "other"}
HEADER_NAMES = {"x-robots-tag", "link", "content-type"}
REQUIRED = {"schema_version", "observed_at", "page_url", "page_type", "index_intent"}
OPTIONAL = {"status", "headers", "html", "robots", "crawler_policy", "expected_canonical", "restaurant_facts"}

class InvalidInput(ValueError):
    pass

def require(condition):
    if not condition:
        raise InvalidInput("INVALID_INPUT")

def pairs(items):
    obj = {}
    for key, value in items:
        require(key not in obj)
        obj[key] = value
    return obj

def bad_constant(_):
    raise InvalidInput("INVALID_INPUT")

def check_tree(obj, depth=0):
    require(depth <= 32)
    if isinstance(obj, dict):
        for k, v in obj.items():
            check_tree(k, depth+1)
            check_tree(v, depth+1)
    elif isinstance(obj, list):
        for v in obj:
            check_tree(v, depth+1)
    elif isinstance(obj, float):
        require(math.isfinite(obj))
    elif isinstance(obj, str):
        obj.encode("utf-8", errors="strict")

def strict_json(text):
    try:
        obj = json.loads(text, object_pairs_hook=pairs, parse_constant=bad_constant)
        check_tree(obj)
        return obj
    except (ValueError, RecursionError, UnicodeError):
        raise InvalidInput("INVALID_INPUT") from None

def valid_url(value):
    if not isinstance(value, str) or not value or len(value) > 4096:
        return False
    if any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value) or "#" in value or "\\" in value:
        return False
    try:
        u = urlsplit(value)
        return (u.scheme in {"http", "https"} and bool(u.hostname)
                and u.username is None and u.password is None
                and (u.port is None or 1 <= u.port <= 65535))
    except ValueError:
        return False

def status_ok(value):
    return type(value) is int and 100 <= value <= 599

def string_size(value, limit):
    return isinstance(value, str) and len(value.encode("utf-8")) <= limit

def validate(obj):
    check_tree(obj)
    require(isinstance(obj, dict) and REQUIRED <= obj.keys() and obj.keys() <= REQUIRED | OPTIONAL)
    require(type(obj["schema_version"]) is int and obj["schema_version"] == 1)
    t = obj["observed_at"]
    require(isinstance(t, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", t))
    try:
        datetime.strptime(t, "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise InvalidInput("INVALID_INPUT") from None
    require(valid_url(obj["page_url"]))
    require(isinstance(obj["page_type"], str) and obj["page_type"] in PAGE_TYPES)
    require(isinstance(obj["index_intent"], str) and obj["index_intent"] in {"public", "private", "unknown"})
    require(obj["page_type"] != "private" or obj["index_intent"] != "public")
    require(obj.get("status") is None or status_ok(obj["status"]))
    require(obj.get("html") is None or string_size(obj["html"], 1024*1024))
    h = obj.get("headers")
    if h is not None:
        require(isinstance(h, dict) and h.keys() <= HEADER_NAMES)
        require(all(string_size(v, 8192) for v in h.values()))
    r = obj.get("robots")
    if r is not None:
        require(isinstance(r, dict) and r.keys() == {"status", "body"} and status_ok(r["status"]))
        require(r["body"] is None or string_size(r["body"], 128*1024))
    p = obj.get("crawler_policy")
    if p is not None:
        require(isinstance(p, dict) and p.keys() <= set(BOTS))
        require(all(isinstance(v, str) and v in {"allow", "deny"} for v in p.values()))
    require(obj.get("expected_canonical") is None or valid_url(obj["expected_canonical"]))
    from .restaurant_profile import validate_facts
    validate_facts(obj.get("restaurant_facts"), require)
    return obj

def load_bytes(data):
    require(len(data) <= MAX_INPUT)
    try:
        return validate(strict_json(data.decode("utf-8")))
    except (ValueError, UnicodeError, RecursionError, TypeError):
        raise InvalidInput("INVALID_INPUT") from None
