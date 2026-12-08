"""Targeted native 1,000-trial stress; no full platform matrix."""
import os,json,tempfile,time
from pathlib import Path
from importlib.resources import files
from aetherexperiment.contracts import ResearchPlan,FactorSpec,Budget
from aetherexperiment.designs import materialize
from aetherexperiment.store import Project
from aetherexperiment.scheduler import run_local
from aetherexperiment.canonical import canonical,digest
def main():
    raw=json.loads(files("aetherexperiment").joinpath("gallery","01.json").read_text())["plan"]
    p=ResearchPlan.from_json(canonical(raw))
    workers=min(4,os.cpu_count() or 1)
    p=p.model_copy(update={"factors":(FactorSpec(id="a",kind="integer",levels=tuple(range(1000))),FactorSpec(id="b",kind="integer",levels=(3,))),"budget":Budget(max_trials=1000,max_workers=workers,campaign_s=1800.)})
    f=materialize(p)
    with tempfile.TemporaryDirectory() as root:
        with Project(root) as q:
            q.submit(f);out=run_local(q,f.id,workers)
            rows=q.results(f.id)
            assert out["status"]["all_succeeded"] and out["status"]["attempts"]==1000
            assert out["peak_workers"]<=workers and out["peak_waiting"]<=1000
            assert len({r["id"] for r in rows})==1000 and all(r["result"]["y"]==r["spec"]["parameters"][0]+3 for r in rows)
            evidence={"report":out,"semantic_hash":digest("C5-stress",[(r["id"],r["result"]) for r in rows]),"integrity":q.integrity(),"workers":workers,"logical_cpus":os.cpu_count()}
            assert evidence["integrity"]["sqlite"]==["ok"] and not evidence["integrity"]["corrupt"]
            print("C5_STRESS",json.dumps(evidence,sort_keys=True),flush=True)
if __name__=="__main__":main()
