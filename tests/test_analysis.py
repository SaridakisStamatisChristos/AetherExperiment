import math
import pytest
from aetherexperiment.analysis import moments,mean_interval,welch,analyze,compare,factorial_effects
from aetherexperiment.sensitivity import derivative
from aetherexperiment.contracts import FactorSpec,ResearchPlan,DesignSpec
from aetherexperiment.designs import materialize
from aetherexperiment.registry import builtin_registry
from aetherexperiment.engine import run_sequential
from aetherexperiment.store import Project

def plan(eid,factors,design,family="descriptive"):
    e=builtin_registry().get(eid,"1")
    return materialize(ResearchPlan(question="oracle",evaluator=e.id,evaluator_version=e.version,
        factors=factors,metrics=e.metrics,design=design,entropy=17,experimental_unit="logical trial",
        primary_metric="y",analysis_family=family,contrast_points=((0,1),) if family in ("paired","welch") else ()))

def test_moments_oracle():
    m=moments([1,2,3,4,5])
    assert m["mean"]==3 and m["variance"]==pytest.approx(2.5)
    assert m["se"]==pytest.approx(math.sqrt(.5))
    assert mean_interval(m)==pytest.approx([1.03675684,4.96324316])
    assert moments([])["mean"] is None and mean_interval(moments([3])) is None
    assert moments([1e308,1e308])["mean"]==1e308
    with pytest.raises(ArithmeticError): moments([-1e308,1e308])
    w=welch([3,4,5],[1,2,3])
    assert w["delta"]==pytest.approx(2) and w["df"]==pytest.approx(4)
    assert w["se"]==pytest.approx(math.sqrt(2/3))

def test_factorial(tmp_path):
    factors=tuple(FactorSpec(id=k,kind="integer",levels=(-1,1)) for k in ("x1","x2"))
    f=plan("factorial",factors,DesignSpec(method="factorial",randomize=True),"factorial")
    with Project(tmp_path) as p:
        p.submit(f);run_sequential(p,f.id)
        a=factorial_effects(p,f.id)
        assert a["intercept"]==pytest.approx(10)
        assert [x["effect"] for x in a["effects"]]==pytest.approx([4,-6,8])
        assert analyze(p,f.id)["interval"] is None

def test_block(tmp_path):
    factors=(FactorSpec(id="x1",kind="integer",levels=(-1,1)),FactorSpec(id="x2",kind="integer",levels=(-1,1)),FactorSpec(id="offset",kind="integer",levels=(-10,0,10),role="block"))
    f=plan("block_response",factors,DesignSpec(method="block"),"factorial")
    assert len({t.block for t in f.trials})==3
    with Project(tmp_path) as p:
        p.submit(f);run_sequential(p,f.id)
        assert [x["effect"] for x in factorial_effects(p,f.id)["effects"]]==pytest.approx([4,-6,8])

def test_crn(tmp_path):
    f=plan("seeded_noise",(FactorSpec(id="x",kind="integer",levels=(1,2)),),DesignSpec(method="grid",paired=True,replicates=5),"paired")
    with Project(tmp_path) as p:
        p.submit(f);run_sequential(p,f.id)
        a=compare(p,f.id,0,1,mode="paired")
        assert a["pair_count"]==5 and a["delta"]==pytest.approx(1)
        assert a["interval"]==pytest.approx([1,1])
        assert analyze(p,f.id)["interval"] is None

@pytest.mark.parametrize("rep",[1,3])
def test_sobol_units(tmp_path,rep):
    f=plan("quadratic",(FactorSpec(id="x",kind="float",bounds=(0.,1.)),),DesignSpec(method="sobol",size=64,replicates=rep),"qmc_mean")
    with Project(tmp_path) as p:
        p.submit(f);run_sequential(p,f.id);a=analyze(p,f.id)
        assert a["analysis_units"]==rep and a["eligible"]==64*rep
        assert abs(a["descriptive"]["mean"]-1/3)<0.02
        assert (a["interval"] is None)==(rep==1)

def test_derivative():
    x=2.;h=.1
    vals={v:v*v for v in (x-h,x+h,x-h/2,x+h/2)}
    d=derivative(x,h,0.,4.,vals,"m","m2")
    assert d["derivative"]==pytest.approx(4)
    assert d["step_difference"]==pytest.approx(0,abs=1e-12)

def test_missing_withholds(tmp_path):
    f=plan("quadratic",(FactorSpec(id="x",kind="float",bounds=(0.,1.)),),DesignSpec(method="iid",size=4),"iid_mean")
    with Project(tmp_path) as p:
        p.submit(f)
        with p.scheduler_lock():
            tid=f.trials[0].id;l=p.claim(tid,3);p.finish(tid,l,"failed",diagnostic="fixture")
        run_sequential(p,f.id)
        a=analyze(p,f.id)
        assert a["planned"]==4 and a["eligible"]==3 and a["failed"]==1 and a["interval"] is None
