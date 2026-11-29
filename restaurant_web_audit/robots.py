"""RFC 9309の限定プロファイル。未対応の表記は不明とする。"""
from urllib.parse import urlsplit

def matches(pattern, path):
    anchored = pattern.endswith("$")
    if anchored:
        pattern = pattern[:-1]
    parts = pattern.split("*")
    if len(parts) == 1:
        return path == pattern if anchored else path.startswith(pattern)
    if not path.startswith(parts[0]):
        return False
    pos = len(parts[0])
    for part in parts[1:-1]:
        if not part:
            continue
        index = path.find(part, pos)
        if index < 0:
            return False
        pos = index + len(part)
    last = parts[-1]
    if anchored:
        return path.endswith(last) and len(path) - len(last) >= pos
    return path.find(last, pos) >= 0

def allowed(observation, url, bot):
    if observation is None or observation["status"] != 200 or observation["body"] is None:
        return None
    parsed = urlsplit(url)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    body = observation["body"].lstrip("\ufeff")
    if not path.isascii() or "%" in path or len(path) > 1024:
        return None
    groups = []
    agents, rules, has_rule = [], [], False
    total = 0
    for line in body.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            return None
        key, value = (s.strip() for s in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if has_rule:
                groups.append((agents, rules))
                agents, rules, has_rule = [], [], False
            if not value or not value.isascii() or any(not (c.isalpha() or c in "_-*") for c in value) or ("*" in value and value != "*"):
                return None
            agents.append(value.lower())
        elif key in {"allow", "disallow"}:
            if not agents:
                return None
            has_rule = True
            if not value:
                continue
            if (not value.startswith("/") or not value.isascii() or "%" in value
                or "$" in value[:-1] or len(value) > 256 or any(c.isspace() or ord(c) < 32 for c in value)):
                return None
            total += 1
            if total > 128:
                return None
            rules.append((value, key == "allow"))
    if agents:
        groups.append((agents, rules))
    selected = [r for a, r in groups if bot.lower() in a]
    if not selected:
        selected = [r for a, r in groups if "*" in a]
    applicable = [(len(pattern), permit) for group in selected for pattern, permit in group if matches(pattern, path)]
    return max(applicable)[1] if applicable else True
