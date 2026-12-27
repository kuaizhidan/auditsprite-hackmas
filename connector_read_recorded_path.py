"""PUBLIC EXAMPLE / PRIVATE OPERATOR ONLY. No execution by default; never imported by visitor.
Only after real scope & direct approval, one direct official Sprite2 Box file GET.
No redirects, proxies, auth headers, model, retries or URL fallback. Output still HOLD
until independent evidence of real Sprite/connector provenance, not merely HTTP200.
"""
from pathlib import Path
import argparse,json,hashlib,os,http.client,datetime,re
from connector_contract import request,verify,obj,FIXTURE_BYTES,FIXTURE_SHA
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def run(readstate,binding_path,discovery_path,execute=False):
    readstate=Path(readstate);st=obj(readstate.read_bytes())
    s=st.get("state") or {}
    if st.get("kind")!="auditsprite_readonly_replay_v1" or s.get("synthetic") is not True or s.get("overall_status")!="HOLD_NO_VERIFIED_CONNECTOR" or s.get("fixture_sha256")!=FIXTURE_SHA or not re.fullmatch(r"[0-9a-f]{32}",s.get("run_id","")) or [t.get("kind") for t in s.get("events",[])]!=["created","dispatch","review","revise"]:raise ValueError("requires same newly created fixed D run and frozen history")
    binding_bytes=Path(binding_path).read_bytes();discovery_bytes=Path(discovery_path).read_bytes();binding=obj(binding_bytes);discovery=obj(discovery_bytes);req=request(binding,discovery)
    if not execute:return {"status":"HOLD_NOT_EXECUTED","connector_calls":0,"run_id":s["run_id"],"fixture_sha256":FIXTURE_SHA,"method":"GET","request_path_sha256":hashlib.sha256(req["path"].encode()).hexdigest()}
    # Operator must independently verify actual Sprite identity and actual discovery,
    # already-approved repo/commit/single call before invoking this flag.
    # The binding is not an authorization service and never claims to prove consent.
    latch=readstate.parent/f"connector-attempt-{s['run_id']}.json"
    receipt=readstate.parent/f"connector-result-{s['run_id']}.json"
    if receipt.exists():raise ValueError("already recorded; never repeat")
    e={"run_id":s["run_id"],"fixture_sha256":FIXTURE_SHA,"approval_ref":binding["approval_ref"],"request_path_sha256":hashlib.sha256(req["path"].encode()).hexdigest(),"binding_sha256":hashlib.sha256(binding_bytes).hexdigest(),"discovery_sha256":hashlib.sha256(discovery_bytes).hexdigest(),"started_at":now(),"connector_verified":False,"status":"HOLD_OUTCOME_UNKNOWN","attempt_count":1}
    with latch.open("x",encoding="utf8") as f:json.dump(e,f);f.flush();os.fsync(f.fileno())
    c=None
    try:
        c=http.client.HTTPConnection(req["host"],req["port"],timeout=5)
        c.connect()
        c.sock.settimeout(3)
        c.request("GET",req["path"],headers={**req["headers"],"Connection":"close"})
        c.sock.settimeout(35)
        resp=c.getresponse()
        e["http_status"]=resp.status
        # Do not read a redirect/error body or Location/signature, nor reissue.
        if resp.status!=200:
            e["status"]="HOLD_GATEWAY_NO_FILE_BODY"
            raise ValueError("non-200 Box result; no follow/no retry")
        # Bounded body and SHA, not a length header, are authoritative.
        raw=resp.read(FIXTURE_BYTES+1)
        if len(raw)!=FIXTURE_BYTES:raise ValueError("wrong/oversize file bytes")
        derived=verify(raw,resp.status)
        e["result"]=derived;e["status"]="HOLD_PENDING_INDEPENDENT_SPRITE_CONNECTOR_PROVENANCE"
    except Exception as ex:
        e["failure_type"]=type(ex).__name__ # no raw provider error or token.
    finally:
        if c:c.close()
        e["finished_at"]=now()
        with receipt.open("x",encoding="utf8") as f:json.dump(e,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
    return e
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run-state",required=True,type=Path);p.add_argument("--binding",required=True,type=Path);p.add_argument("--discovery",required=True,type=Path);p.add_argument("--execute-approved-once",action="store_true");a=p.parse_args()
    print(json.dumps(run(a.run_state,a.binding,a.discovery,a.execute_approved_once),ensure_ascii=False,indent=2))
