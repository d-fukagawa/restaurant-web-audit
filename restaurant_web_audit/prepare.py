"""利用者指定のローカルファイルだけを観測JSONにまとめる。外部通信なし。"""
import json
import sys
from .contract import MAX_INPUT, InvalidInput, require, strict_json, validate

def read_text(path, limit):
    with open(path,"rb") as source:
        data=source.read(limit+1)
    require(len(data)<=limit)
    return data.decode("utf-8")

def prepare(metadata, html_path=None, robots_path=None):
    observation=strict_json(read_text(metadata,MAX_INPUT))
    require(isinstance(observation,dict))
    if html_path is not None:
        require(observation.get("html") is None)
        observation["html"]=read_text(html_path,1024*1024)
    if robots_path is not None:
        r=observation.get("robots")
        require(isinstance(r,dict) and r.get("body") is None)
        r["body"]=read_text(robots_path,128*1024)
    validate(observation)
    data=(json.dumps(observation,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")
    require(len(data)<=MAX_INPUT)
    return data

def main(argv=None):
    args=sys.argv[1:] if argv is None else argv
    if args==["--help"] or args==["-h"]:
        print("使い方: python3 -m restaurant_web_audit.prepare <メタデータJSON> [HTMLファイル|-] [robotsファイル|-]")
        return 0
    if not 1<=len(args)<=3 or args[0]=="-":
        print("観測準備エラー: INVALID_ARGUMENT",file=sys.stderr)
        return 2
    try:
        paths=[None if p=="-" else p for p in args[1:]]
        paths += [None]*(2-len(paths))
        data=prepare(args[0],*paths)
        sys.stdout.buffer.write(data)
        return 0
    except Exception:
        print("観測準備エラー: INVALID_INPUT_OR_PROCESSING",file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
