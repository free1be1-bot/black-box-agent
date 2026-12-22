"""HF Hub/Datasets/Spaces search lane. Public APIs, no key, no inference claim."""
import json, urllib.request, urllib.parse
BASE="https://huggingface.co/api"
def _get(url,timeout=12):
    req=urllib.request.Request(url,headers={"User-Agent":"black-box-agent/0.8 (+https://free1be1-bot.github.io/black-box-agent/)"})
    with urllib.request.urlopen(req,timeout=timeout) as r: return json.load(r)
def search(query,limit=5,timeout=12):
    q=urllib.parse.quote(query); out=[]
    for kind in ("models","datasets","spaces"):
        try:
            data=_get(f"{BASE}/{kind}?search={q}&limit={limit}&sort=downloads&direction=-1",timeout)
            for d in data[:limit]:
                ident=d.get("id") or d.get("modelId") or "?"
                out.append({"source":f"huggingface-{kind}","title":ident,"url":f"https://huggingface.co/{'' if kind=='models' else kind+'/'}{ident}","snippet":f"downloads={d.get('downloads','?')} likes={d.get('likes','?')} pipeline={d.get('pipeline_tag','')}","web":"2.0","level":"surface"})
        except Exception as e:
            out.append({"source":f"huggingface-{kind}","title":"unreachable","url":f"{BASE}/{kind}?search={q}","snippet":str(e)[:160],"web":"2.0","level":"surface","error":True})
    return out
if __name__=="__main__":
    import sys; print(json.dumps(search(" ".join(sys.argv[1:]) or "lemon"),indent=2))
