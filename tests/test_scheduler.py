import os
import pytest
from aetherexperiment.contracts import FactorSpec,ResearchPlan,DesignSpec,Budget
from aetherexperiment.registry import builtin_registry
from aetherexperiment.designs import materialize
from aetherexperiment.store import Project
from aetherexperiment.scheduler import run_local
from aetherexperiment.engine import run_sequential

def make(eid,levels,timeout=10.):
    e=builtin_registry().get(eid,"1")
    kind="category" if eid=="diagnostic" else "integer"
    return materialize(ResearchPlan(question="worker test",evaluator=e.id,evaluator_version=e.version,
        factors=(FactorSpec(id=e.parameters[0],kind=kind,levels=levels),),metrics=e.metrics,
        design=DesignSpec(method="grid",replicates=1),entropy=47,experimental_unit="trial",primary_metric="y",
        budget=Budget(timeout_s=timeout,campaign_s=30.)))

def test_parallel_parity(tmp_path):
    f=make("seeded_noise",(1,2,3,4))
    with Project(tmp_path/"seq") as p:
        p.submit(f); a=run_sequential(p,f.id)
    with Project(tmp_path/"par") as p:
        p.submit(f); out=run_local(p,f.id,min(2,os.cpu_count() or 1)); b=p.results(f.id)
        assert out["status"]["all_succeeded"]
        assert out["peak_workers"]<=min(2,os.cpu_count() or 1)
        assert [x["result"] for x in a]==[x["result"] for x in b]
        assert [x["id"] for x in a]==[x["id"] for x in b]

def test_fail_and_retry(tmp_path):
    f=make("diagnostic",("ok","fail","exit"))
    with Project(tmp_path) as p:
        p.submit(f)
        out=run_local(p,f.id,min(2,os.cpu_count() or 1))
        assert out["status"]["counts"]["succeeded"]==1
        assert out["status"]["counts"]["failed"]==2
        assert out["status"]["completed"] and not out["status"]["all_succeeded"]
        out=run_local(p,f.id,1,retry=True)
        assert out["status"]["planned"]==3 and out["status"]["attempts"]==5
        assert len(p.results(f.id))==3

def test_pause_and_cancel(tmp_path):
    f=make("diagnostic",("ok","delay"))
    with Project(tmp_path) as p:
        p.submit(f); p.command(f.id,"pause")
        assert run_local(p,f.id)["status"]["counts"]["queued"]==2
        p.command(f.id,"cancel")
        assert run_local(p,f.id)["status"]["counts"]["cancelled"]==2
        assert p.status(f.id)["attempts"]==0
        assert all(r["attempt"] is None and r["control"]=="cancelled before dispatch" for r in p.trials(f.id))

def test_deadline(tmp_path):
    f=make("diagnostic",("delay",),timeout=0.25)
    with Project(tmp_path) as p:
        p.submit(f); out=run_local(p,f.id)
        assert out["status"]["counts"]["timed_out"]==1
        assert out["elapsed_s"]<8
