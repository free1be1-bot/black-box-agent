"""Shared memory: append-only JSONL shelf, hash-chained, export/import one file/link payload."""
import json,hashlib,base64,zlib,time,os
class SharedMemory:
    def __init__(self,path="library.jsonl"): self.path=path
    def entries(self):
        if not os.path.exists(self.path): return []
        return [json.loads(l) for l in open(self.path) if l.strip()]
    def add(self,question,evidence,agent="black-box"):
        prev=self.entries()[-1]["hash"] if self.entries() else "0"*64
        e={"ts":int(time.time()),"agent":agent,"question":question,"evidence":evidence,"prev":prev}
        e["hash"]=hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest()
        with open(self.path,"a") as f: f.write(json.dumps(e)+"\n")
        return e
    def verify(self):
        prev="0"*64
        for e in self.entries():
            if e["prev"]!=prev: return False
            h=e.pop("hash"); ok=hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest()==h; e["hash"]=h
            if not ok: return False
            prev=h
        return True
    def export_link_payload(self):
        return base64.urlsafe_b64encode(zlib.compress(json.dumps(self.entries()).encode(),9)).decode()
    @staticmethod
    def import_link_payload(payload):
        return json.loads(zlib.decompress(base64.urlsafe_b64decode(payload)))
