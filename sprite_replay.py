"""Visitor-only read-only replay. Never imports the connector client or writable D server."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
import argparse,json,re
ROOT=Path(__file__).resolve().parent
STATIC={"/":("index.html","text/html; charset=utf-8"),"/app.css":("app.css","text/css; charset=utf-8"),"/app.js":("app.js","application/javascript; charset=utf-8")}
def make_server(replay,port=8080,private_host=None):
    raw=Path(replay).read_bytes()
    st=json.loads(raw)
    if st.get("kind")!="auditsprite_readonly_replay_v1" or st.get("origin")!="SYNTHETIC_LOCAL_REPLAY_NO_SPRITE_PROOF" or st.get("demo_writable") is not False:raise ValueError("not a fixed read-only synthetic replay")
    state=st["state"];rid=state["run_id"]
    if state.get("synthetic") is not True or state.get("overall_status")!="HOLD_NO_VERIFIED_CONNECTOR" or state.get("connector",{}).get("calls")!=0 or not re.fullmatch(r"[0-9a-f]{32}",rid):raise ValueError("unverified replay")
    if private_host is not None and not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,240}\.sprites\.app",private_host):raise ValueError("requires exact assigned private Sprite host")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def answer(self,status,data,ctype="application/json; charset=utf-8"):
            if not isinstance(data,bytes):data=json.dumps(data,separators=(",",":"),ensure_ascii=False).encode()
            self.send_response(status);self.send_header("Content-Type",ctype);self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'");self.end_headers();self.wfile.write(data)
        def allowed_host(self):
            host=self.headers.get("Host")
            return host==private_host if private_host else host in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")
        def do_GET(self):
            if not self.allowed_host():return self.answer(403,{"error":"host not authorized"})
            p=urlsplit(self.path)
            if p.path in STATIC and not p.query:
                file,typ=STATIC[p.path];return self.answer(200,(ROOT/"d_slice"/file).read_bytes(),typ)
            if p.path=="/api/state":
                try:query=parse_qs(p.query,strict_parsing=True) if p.query else {}
                except ValueError:return self.answer(400,{"error":"invalid replay query"})
                if query not in ({},{"run":[rid]}):return self.answer(404,{"error":"no other replay"})
                return self.answer(200,raw)
            if p.path=="/healthz" and not p.query:return self.answer(200,{"status":"READ_ONLY_REPLAY","overall":"HOLD_NO_VERIFIED_CONNECTOR"})
            return self.answer(404,{"error":"unknown fixed endpoint"})
        def do_POST(self):return self.answer(403,{"error":"visitor replay cannot mutate or call connector"})
        do_PUT=do_POST;do_DELETE=do_POST;do_PATCH=do_POST
    return ThreadingHTTPServer(("0.0.0.0" if private_host else "127.0.0.1",port),Handler)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--replay",type=Path,required=True);p.add_argument("--port",type=int,default=8080)
    p.add_argument("--private-sprite-host",help="Only after assigned host and private URL independently verified; not a publication switch.")
    a=p.parse_args();s=make_server(a.replay,a.port,a.private_sprite_host)
    print("AuditSprite README: synthetic readonly replay; connector HOLD",flush=True)
    try:s.serve_forever()
    finally:s.server_close()
