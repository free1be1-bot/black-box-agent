import sys,os,json,tempfile,threading,urllib.request
sys.path.insert(0,os.path.join(os.path.dirname(__file__),".."))
from hub.memory import SharedMemory
from hub.agent_hub import make_handler
from http.server import HTTPServer
def test_memory_chain_and_link():
    with tempfile.TemporaryDirectory() as d:
        m=SharedMemory(os.path.join(d,"l.jsonl")); m.add("q1",[{"title":"a"}]); m.add("q2",[])
        assert m.verify() and len(m.entries())==2
        assert SharedMemory.import_link_payload(m.export_link_payload())[0]["question"]=="q1"
def test_hub_api():
    with tempfile.TemporaryDirectory() as d:
        srv=HTTPServer(("127.0.0.1",0),make_handler(os.path.join(d,"l.jsonl"),os.path.join(d,"out")))
        threading.Thread(target=srv.serve_forever,daemon=True).start(); base=f"http://127.0.0.1:{srv.server_address[1]}"
        assert json.load(urllib.request.urlopen(base+"/health"))["ok"]
        assert len(json.load(urllib.request.urlopen(base+"/agents"))["agents"])>=3
        req=urllib.request.Request(base+"/message",data=json.dumps({"to":"cfo1@muse.ai","subject":"hi","body":"test"}).encode(),headers={"Content-Type":"application/json"})
        r=json.load(urllib.request.urlopen(req)); assert r["sent"] is False and os.path.exists(r["queued"])
        srv.shutdown()
if __name__=="__main__":
    test_memory_chain_and_link(); test_hub_api(); print("2/2 PASS")
