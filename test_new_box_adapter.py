"""Box delta only. Synthetic test fixture/stubs, zero actual network/provider calls."""
from pathlib import Path
from unittest.mock import patch
import sys,json,tempfile,hashlib
sys.dont_write_bytecode=True
from connector_contract import request,verify,FIXTURE_SHA,FIXTURE_BYTES,FILE
from connector_once import run
from make_replay import make
ROOT=Path(__file__).resolve().parent
raw=(ROOT/FILE).read_bytes();assert len(raw)==FIXTURE_BYTES==264 and hashlib.sha256(raw).hexdigest()==FIXTURE_SHA
b={"schema":"auditsprite_box_readonly_approval_v2","approval_ref":"Sentinel_"+"0"*32,"sprite_name":"auditsprite-demo","organization":"synthetic-org","connection_id":"fake-conn","box_file_id":"123456789012","fixture_path":FILE,"fixture_sha256":FIXTURE_SHA}
d={"match":"connected","provider":"box","gateway_base_url":"http://sprite.internal/v1/gateway/box/fake-conn","connection_id":"fake-conn","sprite_name":"auditsprite-demo","organization":"synthetic-org"}
checks=[]
def ok(x):checks.append(x)
def reject(fn):
    try:fn()
    except (ValueError,TypeError,KeyError,FileExistsError):return
    raise AssertionError("unexpected acceptance")
rq=request(b,d)
assert rq=={"host":"sprite.internal","port":80,"method":"GET","path":"/v1/gateway/box/fake-conn/2.0/files/123456789012/content","headers":{"User-Agent":"AuditSprite/1","Accept":"application/octet-stream"}}
ok("exact official Box gateway no token, one exact numeric file GET")
for q in ({**d,"match":"restricted"},{**d,"match":"available"},{**d,"match":"none"},{**d,"provider":"github"},{**d,"connection_id":"other"},{**d,"organization":"other"},{**d,"sprite_name":"other"}):reject(lambda:request(b,q))
for patchurl in ("https://api.box.com/2.0","http://sprite.internal.evil/v1/gateway/box/fake-conn","http://sprite.internal:80/v1/gateway/box/fake-conn","http://user@sprite.internal/v1/gateway/box/fake-conn","http://sprite.internal/v1/gateway/box/other","http://sprite.internal/v1/gateway/box/fake-conn?x=1"):reject(lambda:request(b,{**d,"gateway_base_url":patchurl}))
ok("nonconnected/other org sprite connection/raw Box URL refused")
for q in ({**b,"approval_ref":None},{**b,"sprite_name":"other"},{**b,"box_file_id":"0"},{**b,"box_file_id":"1/../../other"},{**b,"box_file_id":"1?fields=all"},{**b,"fixture_path":"private.json"},{**b,"fixture_sha256":"0"*64},{**b,"additional_url":"https://other"}):reject(lambda:request(q,d))
ok("missing approval, wrong Sprite/file/path/hash/extra field refused")
v=verify(raw,200)
assert v["status"]=="HOLD_UNVERIFIED_TRANSPORT" and v["connector_verified"] is False and v["audit_uses_downloaded_rows"] and v["derived_local_total_cents"]==11000 and v["duplicate_evidence"]==[{"receipt_id":"B","kept_row":"B-01","duplicate_row":"B-02","amount_cents":6800}]
ok("synthetic raw Box bytes participate in independent audit, 110/68, never connector PASS")
for status in (202,302,403,404,500):reject(lambda:verify(raw,status))
for bad in (raw+b" ",raw.replace(b"4200",b"4201"),b"{}",b"not JSON"):reject(lambda:verify(bad,200))
ok("no redirect, no raw fallback, corrupt/wrong size bytes rejected")
with tempfile.TemporaryDirectory(prefix="auditsprite-box-only-") as td:
    root=Path(td);bp=root/"binding.json";dp=root/"discover.json";bp.write_text(json.dumps(b));dp.write_text(json.dumps(d))
    calls=[]
    class Response:
        status=302
        def getheader(self,name):raise AssertionError("must not inspect redirect header")
        def read(self,n):raise AssertionError("must not read redirect body")
    class Transport:
        def __init__(self,host,port,timeout):assert host=="sprite.internal" and port==80;calls.append("construct")
        def request(self,method,path,headers):assert method=="GET" and path==rq["path"] and "Authorization" not in headers;calls.append("GET")
        def getresponse(self):return Response()
        def close(self):calls.append("close")
    rs=make(root/"redirect-case")
    with patch("connector_once.http.client.HTTPConnection",Transport):
        dry=run(rs,bp,dp)
        assert dry["status"]=="HOLD_NOT_EXECUTED" and dry["connector_calls"]==0 and not calls
        ok("default operator entry zero requests")
        result=run(rs,bp,dp,True)
        assert result["http_status"]==302 and result["status"]=="HOLD_GATEWAY_NO_FILE_BODY" and result["connector_verified"] is False
        assert calls==["construct","GET","close"]
        reject(lambda:run(rs,bp,dp,True));assert calls==["construct","GET","close"]
        ok("302 hold, body/header untouched, no redirect/follow/retry after persisted marker")
    class Match:
        status=200
        def getheader(self,name):assert name=="Content-Length";return str(FIXTURE_BYTES)
        def read(self,n):assert n==FIXTURE_BYTES+1;calls.append("bounded read");return raw
    class Good(Transport):
        def getresponse(self):return Match()
    rs=make(root/"synthetic-match")
    with patch("connector_once.http.client.HTTPConnection",Good):
        good=run(rs,bp,dp,True)
        assert good["status"]=="HOLD_PENDING_INDEPENDENT_SPRITE_CONNECTOR_PROVENANCE" and good["connector_verified"] is False and good["result"]["derived_local_total_cents"]==11000 and good["result"]["audit_uses_downloaded_rows"]
        assert calls[-4:]==["construct","GET","bounded read","close"]
        reject(lambda:run(rs,bp,dp,True))
        ok("one bounded mock 200 response; verified=false and repeat refused")
    class WrongSize:
        status=200
        def getheader(self,name):return str(FIXTURE_BYTES+1)
        def read(self,n):raise AssertionError("wrong content-length must not read private data")
    class Wrong(Transport):
        def getresponse(self):return WrongSize()
    rs=make(root/"wrong-size")
    with patch("connector_once.http.client.HTTPConnection",Wrong):
        bad=run(rs,bp,dp,True)
        assert bad["status"]=="HOLD_OUTCOME_UNKNOWN" and bad["connector_verified"] is False
        ok("wrong 200 length rejected before body read")
    dp.write_text(json.dumps({**d,"match":"restricted"}))
    rs=make(root/"restricted")
    before=list(calls)
    with patch("connector_once.http.client.HTTPConnection",Transport):
        reject(lambda:run(rs,bp,dp,True))
    assert calls==before and not list(rs.parent.glob("connector-attempt-*.json"))
    ok("restricted/missing true access rejects 0 attempts")
print(json.dumps({"status":"PASS_BOX_DELTA_ONLY","checks":checks,"cases":len(checks),"actual_connector_calls":0,"actual_network_calls":0,"model_calls":0,"private_reads":0,"overall":"HOLD_NO_VERIFIED_CONNECTOR"},ensure_ascii=False))
