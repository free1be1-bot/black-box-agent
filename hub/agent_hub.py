"""Agent-to-agent hub: local HTTP API + email outbox (no send without owner tap).
Endpoints: GET /health /memory /agents ; POST /crawl {q} /message {to,subject,body} /memory/import
Email = writes .eml to outbox/ for owner review; never sends. Keys never stored."""
import json,os,time
from http.server import BaseHTTPRequestHandler,HTTPServer
from .hf_lane import search as hf_search
from .memory import SharedMemory
AGENTS=[{"id":"black-box","role":"spider/router"},{"id":"cfo1","role":"finance","email":"cfo1@muse.ai"},{"id":"muse","role":"owner agent"}]
def make_handler(mem_path="library.jsonl",outbox="outbox"):
    mem=SharedMemory(mem_path)
    class H(BaseHTTPRequestHandler):
        def _j(self,obj,code=200):
            b=json.dumps(obj).encode(); self.send_response(code); self.send_header("Content-Type","application/json"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            if self.path=="/health": self._j({"ok":True,"version":"0.8.0","memory_ok":mem.verify(),"entries":len(mem.entries())})
            elif self.path=="/agents": self._j({"agents":AGENTS})
            elif self.path=="/memory": self._j({"entries":mem.entries(),"link_payload":mem.export_link_payload()})
            else: self._j({"error":"not found"},404)
        def do_POST(self):
            n=int(self.headers.get("Content-Length",0)); body=json.loads(self.rfile.read(n) or b"{}")
            if self.path=="/crawl":
                q=body.get("q","").strip()
                if not q: return self._j({"error":"q required"},400)
                ev=hf_search(q,limit=int(body.get("limit",3)))
                e=mem.add(q,ev,agent=body.get("agent","black-box"))
                self._j({"question":q,"evidence":ev,"memory_hash":e["hash"]})
            elif self.path=="/message":
                os.makedirs(outbox,exist_ok=True)
                fn=os.path.join(outbox,f"{int(time.time())}-{body.get('to','agent')}.eml")
                open(fn,"w").write(f"To: {body.get('to','')}\nSubject: {body.get('subject','Black Box Agent')}\nX-Black-Box-Agent: 0.8\n\n{body.get('body','')}\n\nPlease reply.\n")
                self._j({"queued":fn,"sent":False,"note":"owner tap required to send"})
            elif self.path=="/memory/import":
                self._j({"entries":SharedMemory.import_link_payload(body["payload"])})
            else: self._j({"error":"not found"},404)
        def log_message(self,*a): pass
    return H
def serve(port=8765):
    print(f"Black Box hub http://127.0.0.1:{port}  /health /agents /memory POST /crawl /message")
    HTTPServer(("127.0.0.1",port),make_handler()).serve_forever()
if __name__=="__main__": serve()
