"""One Box read: existing authorized Box through Sprite 2 official gateway only.
Pure bounded validation; no network and no simulated credential proof.
"""
import json,hashlib,re
from pathlib import Path
from urllib.parse import urlsplit
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"d_slice"));from core import audit,canonical,sha
FIXTURE_SHA="ebf1d6deca9d2aada2cc7cf96f8f0cd12b46853a7270ddf5de37b7110f01ac7e"
FILE="auditsprite-fixture.json";CAP=65536
FIXTURE_BYTES=len((ROOT/FILE).read_bytes())
assert hashlib.sha256((ROOT/FILE).read_bytes()).hexdigest()==FIXTURE_SHA
BIND_KEYS={"schema","approval_ref","sprite_name","organization","connection_id","box_file_id","fixture_path","fixture_sha256"}
DISC_KEYS={"match","provider","gateway_base_url","connection_id","sprite_name","organization"}
def obj(b):
    def pairs(seq):
        v={}
        for k,x in seq:
            if k in v:raise ValueError("duplicate JSON key")
            v[k]=x
        return v
    if not isinstance(b,bytes) or len(b)>CAP:raise ValueError("bounded bytes only")
    return json.loads(b.decode('utf8'),object_pairs_hook=pairs)
def token(v,p):return isinstance(v,str) and bool(re.fullmatch(p,v))
def request(binding,discovery):
    if type(binding) is not dict or set(binding)!=BIND_KEYS or type(discovery) is not dict or set(discovery)!=DISC_KEYS:raise ValueError("exact private operator binding/discovery projection required")
    if binding["schema"]!="auditsprite_box_readonly_approval_v2" or not token(binding["approval_ref"],r"Sentinel_[0-9a-f]{24,80}"):raise ValueError("missing concrete separate approval reference")
    if binding["sprite_name"]!="auditsprite-demo":raise ValueError("only original authorized existing Sprite")
    for k in ("organization","connection_id"):
        if not token(binding[k],r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,99}"):raise ValueError("invalid exact scope")
    if not token(binding["box_file_id"],r"[1-9][0-9]{0,39}") or binding["fixture_path"]!=FILE or binding["fixture_sha256"]!=FIXTURE_SHA:raise ValueError("exact synthetic file ID/fixture only")
    if discovery["match"]!="connected" or discovery["provider"]!="box" or any(discovery[k]!=binding[k] for k in ("sprite_name","organization","connection_id")):raise ValueError("connector identity not connected/exact")
    url=urlsplit(discovery["gateway_base_url"])
    expected=f"/v1/gateway/box/{binding['connection_id']}"
    if url.scheme!="http" or url.netloc!="sprite.internal" or url.path not in (expected,expected+"/") or url.query or url.fragment:raise ValueError("official original Sprite2 exact Box gateway only")
    path=expected+f"/2.0/files/{binding['box_file_id']}/content"
    return {"host":"sprite.internal","port":80,"method":"GET","path":path,"headers":{"User-Agent":"AuditSprite/1","Accept":"application/octet-stream"}}
def verify(body,status):
    if type(status) is not int or status!=200:raise ValueError("Box gateway must return actual body 200; no redirect or retry")
    if not isinstance(body,bytes) or len(body)!=FIXTURE_BYTES or hashlib.sha256(body).hexdigest()!=FIXTURE_SHA:raise ValueError("exact synthetic file bytes/hash mismatch")
    rows=obj(body)
    if type(rows) is not list or sha(rows)!=FIXTURE_SHA or canonical(rows).encode()!=body:raise ValueError("exact canonical fixture required")
    result=audit(rows)
    if result.get("total_cents")!=11000 or result.get("duplicates")!=[{"receipt_id":"B","kept_row":"B-01","duplicate_row":"B-02","amount_cents":6800}]:raise ValueError("actual returned rows did not reconcile")
    return {"status":"HOLD_UNVERIFIED_TRANSPORT","connector_verified":False,"fixture_sha256":FIXTURE_SHA,"provider_response_sha256":hashlib.sha256(body).hexdigest(),"derived_local_total_cents":result["total_cents"],"duplicate_evidence":result["duplicates"],"kept_rows":result["kept_rows"],"audit_uses_downloaded_rows":True}
