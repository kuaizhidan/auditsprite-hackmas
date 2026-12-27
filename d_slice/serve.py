"""Local loopback entry only. No deployment, no connector, no account access."""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
import argparse,json,re
from core import Store
D=Path(__file__).resolve().parent
STATIC={"/":("index.html","text/html; charset=utf-8"),"/app.css":("app.css","text/css; charset=utf-8"),"/app.js":("app.js","application/javascript; charset=utf-8")}
def make_server(db,port=8780,demo=False):
    store=Store(db)
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def answer(self,status,content,ctype="application/json; charset=utf-8"):
            if not isinstance(content,bytes):content=json.dumps(content,ensure_ascii=False,separators=(",",":")).encode()
            self.send_response(status);self.send_header("Content-Type",ctype)
            self.send_header("Content-Length",str(len(content)));self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
            self.end_headers();self.wfile.write(content)
        def local(self):
            return self.headers.get("Host") in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}")
        def do_GET(self):
            if not self.local():return self.answer(403,{"error":"loopback only"})
            p=urlsplit(self.path)
            if p.path in STATIC and not p.query:
                fn,typ=STATIC[p.path];return self.answer(200,(D/fn).read_bytes(),typ)
            if p.path=="/api/state":
                q=parse_qs(p.query,strict_parsing=True) if p.query else {}
                if set(q)-{"run"} or ("run" in q and (len(q["run"])!=1 or not re.fullmatch("[0-9a-f]{32}",q["run"][0]))):return self.answer(400,{"error":"invalid run"})
                try:st=store.state(q.get("run",[None])[0])
                except ValueError:return self.answer(404,{"error":"unknown synthetic run"})
                return self.answer(200,{"demo_writable":demo,"state":st})
            return self.answer(404,{"error":"unknown static endpoint"})
        def do_POST(self):
            if not self.local() or not demo:return self.answer(403,{"error":"read-only visitor"})
            if self.headers.get("Origin") not in (f"http://127.0.0.1:{self.server.server_port}",f"http://localhost:{self.server.server_port}"):return self.answer(403,{"error":"local origin required"})
            if self.path!="/api/action" or self.headers.get_content_type()!="application/json":return self.answer(400,{"error":"fixed action only"})
            try:
                n=int(self.headers["Content-Length"]);assert 0<n<=512
                q=json.loads(self.rfile.read(n))
                assert type(q) is dict and set(q)=={"run_id","action"} and isinstance(q["run_id"],str) and re.fullmatch("[0-9a-f]{32}",q["run_id"])
                result=store.action(q["run_id"],q["action"])
                return self.answer(200,{"demo_writable":demo,**result})
            except (ValueError,KeyError,AssertionError,TypeError):return self.answer(400,{"error":"invalid fixed action"})
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,default=D/"demo.sqlite3")
    p.add_argument("--port",type=int,default=8780);p.add_argument("--demo",action="store_true",help="explicitly enable the private fixed synthetic demo")
    a=p.parse_args();s=make_server(a.db,a.port,a.demo)
    print(f"AuditSprite LOCAL ONLY: http://127.0.0.1:{s.server_port}/ ({'private demo' if a.demo else 'read-only'})",flush=True)
    try:s.serve_forever()
    except KeyboardInterrupt:pass
    finally:s.server_close()
