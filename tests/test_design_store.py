import numpy as np
import pytest
from aetherexperiment.contracts import FactorSpec,ResearchPlan,DesignSpec,Budget
from aetherexperiment.registry import builtin_registry
from aetherexperiment.designs import materialize
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential

def plan(method="grid",factors=None,**kwargs):
    e=builtin_registry().get("arithmetic","1")
    return ResearchPlan(question="sum",evaluator=e.id,evaluator_version=e.version,
        factors=factors or (FactorSpec(id="a",kind="integer",levels=(1,2)),FactorSpec(id="b",kind="integer",levels=(3,4,5))),
        metrics=e.metrics,design=DesignSpec(method=method,**kwargs),entropy=42,experimental_unit="trial",primary_metric="y")

def test_grid_and_oat():
    f=materialize(plan())
    assert [t.parameters for t in f.trials]==[(1,3),(1,4),(1,5),(2,3),(2,4),(2,5)]
    assert len(materialize(plan("oat",baseline=(1,3))).trials)==4
    with pytest.raises(ValueError): materialize(plan().model_copy(update={"budget":Budget(max_trials=5)}))

def test_qmc():
    factors=tuple(FactorSpec(id=k,kind="float",bounds=(0.,1.)) for k in ("a","b"))
    f=materialize(plan("lhs",factors,size=32))
    raw=np.array([t.coordinates for t in f.trials])
    for col in raw.T: assert sorted((32*col).astype(int))==list(range(32))
    assert materialize(plan("sobol",factors,size=64,replicates=2)).trials
    with pytest.raises(ValueError): materialize(plan("sobol",factors,size=63))

def test_paired():
    f=materialize(plan(replicates=3,paired=True,randomize=True))
    assert len({t.id for t in f.trials})==18
    assert len({t.stream for t in f.trials})==3
    assert f==materialize(f.plan)

def test_store(tmp_path):
    f=materialize(plan())
    with Project(tmp_path) as p:
        rid=p.revise({"question":"first"})
        with pytest.raises(ValueError): p.revise({"question":"stale"})
        p.revise({"question":"second"},rid)
        p.submit(f)
        with p.scheduler_lock():
            tid=f.trials[0].id
            lease=p.claim(tid,3)
            assert p.recover()==1
            lease2=p.claim(tid,3)
            assert not p.finish(tid,lease,"succeeded",{"y":4})
            assert p.finish(tid,lease2,"succeeded",{"y":4})
        out=run_sequential(p,f.id)
        assert len(out)==6 and all(r["state"]=="succeeded" for r in out)
        assert p.integrity()=={"sqlite":["ok"],"foreign_keys":[],"corrupt":[],"orphans":[]}
        assert run_sequential(p,f.id)==out
