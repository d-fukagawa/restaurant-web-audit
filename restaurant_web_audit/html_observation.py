"""初期HTMLの限定的な観測。ブラウザDOMの代用ではない。"""
from html.parser import HTMLParser

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.titles = []
        self.headings = []
        self.robots = []
        self.canonicals = []
        self.jsonld = []
        self.base = False
        self.capture = None
        self.text = []
        self.in_head = False
        self.head_seen = False
        self.inert = 0
        self.incomplete = False
        self.feed(html)
        self.close()
        self.incomplete = self.capture is not None or self.inert != 0

    def handle_starttag(self, tag, attrs):
        if tag in {"template", "noscript"}:
            self.inert += 1
            return
        if self.inert:
            return
        a = dict(attrs)
        if tag == "head":
            self.head_seen = True
            self.in_head = True
        elif tag == "base":
            self.base = True
        elif tag == "meta" and self.in_head:
            name = (a.get("name") or "").lower()
            if name in {"robots", "googlebot", "oai-searchbot", "gptbot", "claude-searchbot", "claudebot"}:
                self.robots.append((name, a.get("content") or ""))
        elif tag == "link" and self.in_head and "canonical" in (a.get("rel") or "").lower().split():
            self.canonicals.append(a.get("href") or "")
        elif tag in {"title", "h1"} or (tag == "script" and (a.get("type") or "").strip().lower() == "application/ld+json"):
            self.capture = tag
            self.text = []

    def handle_data(self, data):
        if self.capture and not self.inert:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag in {"template", "noscript"} and self.inert:
            self.inert -= 1
            return
        if self.inert:
            return
        if tag == "head":
            self.in_head = False
        if tag == self.capture:
            dest = {"title": self.titles, "h1": self.headings, "script": self.jsonld}[tag]
            dest.append("".join(self.text))
            self.capture = None
            self.text = []
