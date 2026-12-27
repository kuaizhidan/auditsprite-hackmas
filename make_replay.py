"""Fresh fixed synthetic run. Never a connector call or a Sprite proof."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"d_slice"));from core import Store,canonical
def make(out):
    out=Path(out);out.mkdir(exist_ok=False)
    store=Store(out/"synthetic.sqlite3");st=store.state();rid=st["run_id"]
    for action in ("dispatch","review","revise"):
        result=store.action(rid,action)
        if not result["applied"]:raise ValueError("synthetic action not applied")
    state=store.state(rid)
    assert state["overall_status"]=="HOLD_NO_VERIFIED_CONNECTOR" and state["connector"]["calls"]==0
    replay={"kind":"auditsprite_readonly_replay_v1","origin":"SYNTHETIC_LOCAL_REPLAY_NO_SPRITE_PROOF","demo_writable":False,"state":state}
    (out/"replay-state.json").write_bytes((canonical(replay)+"\n").encode("utf8"))
    return out/"replay-state.json"
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True,type=Path);a=p.parse_args();print(make(a.out))
