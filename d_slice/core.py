"""AuditSprite D: synthetic-only receipt review. No model, connector or external IO."""
from __future__ import annotations
import sqlite3, json, uuid, hashlib, datetime as dt
from contextlib import contextmanager
from pathlib import Path

FIXTURE = (
    {"row_id":"A-01","receipt_id":"A","amount_cents":4200,"source":"synthetic/receipt-a"},
    {"row_id":"B-01","receipt_id":"B","amount_cents":6800,"source":"synthetic/receipt-b"},
    {"row_id":"B-02","receipt_id":"B","amount_cents":6800,"source":"synthetic/receipt-b-copy"},
)
ACTIONS=("dispatch","review","revise")
def canonical(obj):
    return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":"))
def sha(obj):
    return hashlib.sha256(canonical(obj).encode("utf-8")).hexdigest()
def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")
def audit(rows):
    """Rule oracle; integer cents, receipt ID (not amount), conflicts fail closed."""
    groups={}; rowids=set()
    for row in rows:
        if set(row)!={"row_id","receipt_id","amount_cents","source"} or not all(isinstance(row[k],str) and row[k] for k in ("row_id","receipt_id","source")) or type(row["amount_cents"]) is not int or row["amount_cents"]<0 or row["row_id"] in rowids:
            raise ValueError("invalid or ambiguous source row")
        rowids.add(row["row_id"])
        groups.setdefault(row["receipt_id"],[]).append(row)
    if not groups:
        return {"status":"HOLD_MISSING_SOURCE","total_cents":None,"duplicates":[],"conflicts":[],"kept_rows":[]}
    kept=[];duplicates=[];conflicts=[]
    for receipt, group in sorted(groups.items()):
        group=sorted(group,key=lambda x:x["row_id"])
        if len({g["amount_cents"] for g in group})!=1:
            conflicts.append({"receipt_id":receipt,"rows":[dict(g) for g in group]})
            continue
        kept.append(group[0]["row_id"])
        for x in group[1:]:
            duplicates.append({"receipt_id":receipt,"kept_row":group[0]["row_id"],"duplicate_row":x["row_id"],"amount_cents":x["amount_cents"]})
    if conflicts:
        return {"status":"HOLD_SOURCE_CONFLICT","total_cents":None,"duplicates":duplicates,"conflicts":conflicts,"kept_rows":kept}
    by_id={x["row_id"]:x for x in rows}
    return {"status":"RULE_CHECKED","total_cents":sum(by_id[x]["amount_cents"] for x in kept),"duplicates":duplicates,"conflicts":[],"kept_rows":kept}
class Store:
    def __init__(self,path):
        self.path=Path(path).resolve()
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.tx() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, fixture TEXT NOT NULL, fixture_sha TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS control (k TEXT PRIMARY KEY,v TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events (run_id TEXT NOT NULL REFERENCES runs(id), seq INTEGER NOT NULL, kind TEXT NOT NULL, at TEXT NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(run_id,seq), UNIQUE(run_id,kind));
            """)
            # executescript closes an underlying tx; reacquire before the sole bootstrap.
            c.execute("BEGIN IMMEDIATE")
            if not c.execute("SELECT 1 FROM control WHERE k='current'").fetchone():
                self._new(c)
    @contextmanager
    def tx(self):
        c=sqlite3.connect(self.path,timeout=5,isolation_level=None)
        c.row_factory=sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        c.execute("BEGIN IMMEDIATE")
        try:
            yield c
            if c.in_transaction:c.commit()
        except:
            if c.in_transaction:c.rollback()
            raise
        finally:c.close()
    def _new(self,c):
        rid=uuid.uuid4().hex
        rows=[dict(x) for x in FIXTURE]
        c.execute("INSERT INTO runs VALUES(?,?,?,?)",(rid,now(),canonical(rows),sha(rows)))
        c.execute("INSERT OR REPLACE INTO control VALUES('current',?)",(rid,))
        self._event(c,rid,"created",{"fixture_sha256":sha(rows),"synthetic":True,"label":"固定合成批次已登记"})
        return rid
    def _event(self,c,rid,kind,payload):
        seq=c.execute("SELECT COALESCE(MAX(seq),0)+1 FROM events WHERE run_id=?",(rid,)).fetchone()[0]
        c.execute("INSERT INTO events VALUES(?,?,?,?,?)",(rid,seq,kind,now(),canonical(payload)))
    def _current(self,c):
        return c.execute("SELECT v FROM control WHERE k='current'").fetchone()[0]
    def _state(self,c,rid):
        run=c.execute("SELECT * FROM runs WHERE id=?",(rid,)).fetchone()
        if not run:raise ValueError("unknown synthetic run")
        rows=json.loads(run["fixture"]);assert sha(rows)==run["fixture_sha"]
        events=[{"seq":x["seq"],"kind":x["kind"],"at":x["at"],"payload":json.loads(x["payload"])} for x in c.execute("SELECT * FROM events WHERE run_id=? ORDER BY seq",(rid,))]
        by={e["kind"]:e for e in events}
        tasks=[
            {"id":"T1","title":"合成助手交账","state":"完成" if "dispatch" in by else "待派","evidence_seq":by.get("dispatch",{}).get("seq")},
            {"id":"T2","title":"确定性规则复核","state":("退回" if by["review"]["payload"]["verdict"]=="REJECT" else "待人工核验") if "review" in by else ("待复核" if "dispatch" in by else "待前序"),"evidence_seq":by.get("review",{}).get("seq")},
            {"id":"T3","title":"修订与证据闸","state":"本地核对完成 / 连接器未验" if "revise" in by else ("待修订" if "review" in by else "待前序"),"evidence_seq":by.get("revise",{}).get("seq")},
        ]
        # D is a real local slice, not C/E: do not fabricate a connector call or full pass.
        connector={"status":"HOLD_NOT_CONNECTED","verified":False,"label":"真实 Sprites connector 未接入 / 未验证","calls":0}
        return {"run_id":rid,"created_at":run["created_at"],"fixture_sha256":run["fixture_sha"],"synthetic":True,"rows":rows,
                "events":events,"tasks":tasks,"connector":connector,
                "local_status":"LOCAL_RULE_CHECKED" if "revise" in by else "LOCAL_REVIEW_RETURNED" if "review" in by else "AWAITING_LOCAL_REVIEW" if "dispatch" in by else "READY",
                "overall_status":"HOLD_NO_VERIFIED_CONNECTOR","next_action":next((a for a in ACTIONS if a not in by),None),
                "current_run":rid==self._current(c),
                "archives":[{"run_id":x["id"],"created_at":x["created_at"]} for x in c.execute("SELECT id,created_at FROM runs ORDER BY created_at DESC,id DESC LIMIT 30")]}
    def state(self,rid=None):
        with self.tx() as c:return self._state(c,rid or self._current(c))
    def action(self,run_id,action):
        if action not in ACTIONS+("reset",):raise ValueError("unsupported fixed action")
        with self.tx() as c:
            current=self._current(c)
            if run_id!=current:
                # Reset/delayed action cannot overwrite or mutate prior run.
                return {"applied":False,"reason":"STALE_RUN","state":self._state(c,current)}
            st=self._state(c,current)
            if action=="reset":
                nxt=self._new(c)
                return {"applied":True,"reason":"NEW_SYNTHETIC_RUN","state":self._state(c,nxt)}
            if any(e["kind"]==action for e in st["events"]):
                return {"applied":False,"reason":"ALREADY_RECORDED","state":st}
            if st["next_action"]!=action:
                return {"applied":False,"reason":"OUT_OF_ORDER","state":st}
            rows=st["rows"]
            if action=="dispatch":
                # Explicitly injected defect, not a model result. Records all rows even duplicated.
                val=sum(r["amount_cents"] for r in rows)
                payload={"receipt_id":"R1-"+current,"producer":"synthetic_fixture_injection","injected_counterexample":True,
                         "claimed_total_cents":val,"row_ids":[r["row_id"] for r in rows],
                         "fixture_sha256":st["fixture_sha256"],"label":"人为注入反例：按每行相加"}
            elif action=="review":
                a=audit(rows);prev=next(e for e in st["events"] if e["kind"]=="dispatch")
                submitted=prev["payload"]["claimed_total_cents"]
                verdict="HOLD" if a["total_cents"] is None else "REJECT" if a["total_cents"]!=submitted else "LOCAL_MATCH"
                payload={"review_id":"V1-"+current,"receipt_id":prev["payload"]["receipt_id"],"source_event_seq":prev["seq"],
                         "verdict":verdict,"claimed_total_cents":submitted,"rule":a,"difference_cents":submitted-a["total_cents"] if a["total_cents"] is not None else None,
                         "oracle":"deterministic_integer_cents_by_receipt_id","fixture_sha256":st["fixture_sha256"],"label":"基于原始凭据的规则复核"}
            else:
                a=audit(rows);rev=next(e for e in st["events"] if e["kind"]=="review")
                # Conflicting or unavailable source must not generate a numeric corrected receipt.
                if a["total_cents"] is None or rev["payload"]["verdict"]!="REJECT":
                    return {"applied":False,"reason":"HOLD_NO_SAFE_REVISION","state":st}
                original=next(e for e in st["events"] if e["kind"]=="dispatch")
                payload={"receipt_id":"R2-"+current,"revises_receipt_id":original["payload"]["receipt_id"],
                         "source_review_seq":rev["seq"],"corrected_total_cents":a["total_cents"],"kept_rows":a["kept_rows"],
                         "local_verdict":"RULE_CHECKED","overall_verdict":"HOLD_NO_VERIFIED_CONNECTOR",
                         "fixture_sha256":st["fixture_sha256"],"label":"追加修订，不覆盖原错误回执"}
            self._event(c,current,action,payload)
            return {"applied":True,"reason":"RECORDED","state":self._state(c,current)}
