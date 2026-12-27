"""Recorded product replay. No live connector, file write, or model."""
import html,json,argparse
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parent
def validate(s):
    if type(s) is not dict or set(s)!={"schema","mode","source","review_status","fixture","connector","audit","history","boundary"}:raise ValueError("invalid projection")
    if s["schema"]!="auditsprite_recorded_evidence_replay_v1" or s["mode"]!="recorded_not_live" or s["source"]!="redacted_actual_sprite_box_operator_evidence" or s["review_status"] not in ("targeted_display_recheck_pending","independently_reviewed_recorded_evidence"):raise ValueError("not recorded evidence")
    if s["fixture"]!={"synthetic":True,"bytes":264,"sha256_match":True}:raise ValueError("wrong fixture")
    if s["connector"]!={"provider":"Box","transport":"official Fly Sprites connector","recorded_successful_reads":1,"actual_http_status":200,"response_phase_ms":962,"live_calls_by_replay":0,"write_calls_by_replay":0,"source_uploaded_manually_in_box_web":True}:raise ValueError("wrong recorded connector")
    if s["audit"]!={"raw_sum_cents":17800,"deduplicated_total_cents":11000,"duplicate_cents":6800,"retained_rows":["A-01","B-01"],"duplicate_row":"B-02","derived_from_actual_downloaded_rows":True}:raise ValueError("wrong recorded audit")
    if s["history"]!={"original_replay_retained":True,"prior_failed_file_read_attempts":1,"prior_failed_file_read_outcome":"timeout_no_verified_bytes","gateway_diagnostic_file_reads":0,"later_successful_file_reads":1}:raise ValueError("wrong history")
    if s["boundary"]!={"fixture_only":True,"automatic_write_back_tested":False,"real_model_called":False,"is_live_connector":False,"private_source_identifiers_omitted":True}:raise ValueError("wrong boundary")
    return s
def render(s):
    s=validate(s);a=s["audit"];c=s["connector"];h=s["history"];f=s["fixture"]
    esc=lambda x:html.escape(str(x));y=lambda x:"¥"+str(x//100)
    review="Targeted display recheck pending" if s["review_status"]=="targeted_display_recheck_pending" else "Recorded evidence independently reviewed"
    return ("""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AuditSprite recorded product replay</title><style>
:root{color-scheme:dark;--bg:#0b1a21;--card:#142830;--line:#2b4950;--mint:#85e8b5;--gold:#ffd28a;--muted:#b9cecc}*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 15% 0,#254747,transparent 50%),var(--bg);color:#f1f9f4;font:16px/1.45 system-ui,Segoe UI,sans-serif}main{max-width:1030px;margin:auto;padding:28px 18px 48px}h1{font-size:clamp(2.3rem,7vw,4.7rem);letter-spacing:-.07em;margin:3px 0}h2{font-size:1.13rem;margin:0 0 13px}p{color:var(--muted);margin:7px 0}.eyebrow{font-size:.78rem;color:var(--mint);letter-spacing:.12em;font-weight:700;text-transform:uppercase}.mint{color:var(--mint)}.gold{color:var(--gold)}.banner{margin:16px 0;padding:13px;border:1px solid #8b7548;border-radius:12px;color:var(--gold);background:#342b23}.badge{border:1px solid #548572;border-radius:25px;padding:6px 10px;display:inline-block;color:var(--mint);font-weight:700}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:13px 0}.card{padding:17px;border:1px solid var(--line);border-radius:15px;background:var(--card)}.big{font-size:clamp(1.6rem,5vw,3.4rem);font-weight:800}.small{font-size:.76rem;letter-spacing:.08em;color:var(--muted);text-transform:uppercase}.cols{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:12px 0}.row{display:flex;justify-content:space-between;gap:10px;border-top:1px solid var(--line);padding:10px 0}.history{border-left:3px solid var(--gold);padding-left:11px;margin:10px 0}.history.good{border-color:var(--mint)}footer{color:var(--muted);font-size:.85rem;padding:15px 0;margin-top:15px;border-top:1px solid var(--line)}@media(max-width:650px){.cols{grid-template-columns:1fr}.grid{gap:6px}.card{padding:11px}.small{font-size:.64rem}}</style></head><body><main>
<div class="eyebrow">AuditSprite · Fly Hack-mas · Product evidence replay</div><h1>Receipt audit, <span class="mint">traceable.</span></h1>
<p>Original submission, evidence, correction and recorded connector read.</p>
<div class="banner" data-origin="recorded_actual_sprite_box_operator_evidence"><strong>RECORDED NOT LIVE</strong> · """+esc(review)+""". Opening this page performs zero connector requests.</div>
<section class="grid"><div class="card"><div class="small">Original wrong sum</div><div class="big">"""+y(a["raw_sum_cents"])+"""</div></div><div class="card"><div class="small">Duplicate detected</div><div class="big gold">"""+y(a["duplicate_cents"])+"""</div></div><div class="card"><div class="small">Corrected total</div><div class="big mint">"""+y(a["deduplicated_total_cents"])+"""</div></div></section>
<div class="cols"><section class="card"><h2>Original synthetic entries</h2><div class="row"><span>A-01 · retained</span><strong>¥42</strong></div><div class="row"><span>B-01 · retained</span><strong>¥68</strong></div><div class="row"><span>B-02 · duplicate of B-01</span><strong class="gold">¥68</strong></div><p>Identical receipt ID and amount. The corrected amount was derived from actual downloaded synthetic bytes.</p></section>
<section class="card"><h2>Recorded connector evidence linked to original run</h2><div class="badge">"""+esc(c["recorded_successful_reads"])+""" successful recorded read · """+esc(c["live_calls_by_replay"])+""" live page calls</div><div class="row"><span>Provider</span><strong>Official Box connector</strong></div><div class="row"><span>Actual read</span><strong>HTTP """+esc(c["actual_http_status"])+""" · """+esc(c["response_phase_ms"])+""" ms</strong></div><div class="row"><span>Actual bytes</span><strong>"""+esc(f["bytes"])+""" B · SHA-256 matched</strong></div><p>Redacted actual connector evidence, not a simulated success. No private source identifiers in this public projection.</p></section></div>
<section class="card"><h2>History retained — no overwritten failure</h2><div class="history"><strong>Original synthetic rehearsal retained</strong><p>Original frozen replay still records connector-HOLD; no edit to old events.</p></div><div class="history"><strong>Earlier real file read attempt: """+esc(h["prior_failed_file_read_attempts"])+""" timeout</strong><p>No verified bytes; never counted as success.</p></div><div class="history"><strong>Gateway diagnostic</strong><p>HTTP reachability observed; zero file reads.</p></div><div class="history good"><strong>Later real file read: """+esc(h["later_successful_file_reads"])+""" recorded success</strong><p>Actual downloaded bytes drive the ¥110 / ¥68 result; historical failure remains visible.</p></div></section>
<footer>Manual Box web upload of synthetic file. Connector read only; automatic write-back not tested. No actual model call. Recorded product evidence replay, not live connector demonstration.</footer></main></body></html>""").encode("utf8")
def make_server(state,port=8080):
    raw=Path(state).read_bytes();page=render(json.loads(raw))
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def answer(self,code,b,typ):
            self.send_response(code);self.send_header("Content-Type",typ);self.send_header("Content-Length",str(len(b)));self.send_header("Cache-Control","no-store");self.send_header("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; form-action 'none'");self.end_headers();self.wfile.write(b)
        def do_GET(self):
            if self.headers.get("Host") not in (f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"):return self.answer(403,b"forbidden","text/plain")
            if self.path=="/":return self.answer(200,page,"text/html; charset=utf-8")
            if self.path=="/api/recorded-state":return self.answer(200,raw,"application/json; charset=utf-8")
            return self.answer(404,b"not found","text/plain")
        def do_POST(self):return self.answer(403,b"recorded replay is read only","text/plain")
        do_PUT=do_PATCH=do_DELETE=do_POST
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--state",type=Path,default=ROOT/"recorded-evidence.json");p.add_argument("--render-only",type=Path);p.add_argument("--port",type=int,default=8080);a=p.parse_args()
    if a.render_only:
        with a.render_only.open("xb") as f:f.write(render(json.loads(a.state.read_bytes())))
    else:
        s=make_server(a.state,a.port)
        try:s.serve_forever()
        finally:s.server_close()
