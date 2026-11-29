"""ローカルCLI。エラー時に入力値・パス・トレースを出さない。"""
import json
import sys
from pathlib import Path
from .contract import MAX_INPUT, load_bytes
from .evaluate import evaluate

def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1 or args[0] in {"-h","--help"}:
        print("使い方: python3 -m restaurant_web_audit <観測JSON>", file=sys.stderr)
        return 0 if len(args)==1 else 2
    try:
        with open(args[0],"rb") as source:
            observation = load_bytes(source.read(MAX_INPUT+1))
        catalog = json.loads(Path(__file__).with_name("rules.json").read_text(encoding="utf-8"))
        report = evaluate(observation,catalog)
        print(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False))
        return 0
    except Exception:
        print("監査エラー: INVALID_INPUT_OR_PROCESSING",file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
