"""Additional independent fixtures, not a substitute for complete gate closure."""
import json,sys,subprocess,math,itertools,hashlib
from pathlib import Path
from importlib.resources import files
import numpy as np
import pytest
from aetherexperiment.contracts import ResearchPlan,FactorSpec,DesignSpec,Budget
from aetherexperiment.registry import builtin_registry,Registry,Evaluator,measurement
from aetherexperiment.designs import materialize
from aetherexperiment.canonical import canonical
from aetherexperiment.engine import run_sequential
from aetherexperiment.store import Project
from aetherexperiment.analysis import analyze,compare
from aetherexperiment.sensitivity import local_response,compare_campaigns,derivative

def plan(i):return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

def test_cli_sdk_digest(tmp_path):
    p=plan(1);source=tmp_path/"plan.json";source.write_bytes(canonical(p.model_dump(mode="json")))
    result=subprocess.run([sys.executable,"-m","aetherexperiment.cli","plan",str(source)],check=True,capture_output=True,text=True,cwd=tmp_path)
    assert json.loads(result.stdout)["design_digest"]==materialize(p).design_digest

def test_three_dimensional_grid_lhs():
    reg=Registry()
    e=builtin_registry().get("arithmetic","1")
    reg.register(Evaluator("three","1",("a","b","c"),e.metrics,False,"fixture-v1",lambda p,r:{"y":0}))
    def make(factors,design):
        return ResearchPlan(question="oracle",evaluator="three",evaluator_version="1",factors=factors,metrics=e.metrics,design=design,entropy=75,experimental_unit="trial",primary_metric="y")
    levels=((1,2),(3,4,5),(6,7))
    fs=tuple(FactorSpec(id=k,kind="integer",levels=v) for k,v in zip("abc",levels))
    grid=materialize(make(fs,DesignSpec(method="grid")),reg)
    assert [t.parameters for t in grid.trials]==list(itertools.product(*levels))
    fs=tuple(FactorSpec(id=k,kind="float",bounds=(0.,1.)) for k in "abc")
    lhs=materialize(make(fs,DesignSpec(method="lhs",size=32)),reg)
    coords=np.array([t.coordinates for t in lhs.trials])
    for c in coords.T:assert sorted(np.floor(c*32).astype(int))==list(range(32))

def test_iid_moments_multiple_fixed_seeds():
    p=plan(7)
    for seed in (11,29,53):
        f=materialize(p.model_copy(update={"entropy":seed,"design":DesignSpec(method="iid",size=2048)}))
        x=np.array([t.parameters[0] for t in f.trials])
        assert abs(x.mean()-.5)<.035 and abs(x.var()-1/12)<.02
        assert np.all((0<=x)&(x<=1))
    e=builtin_registry().get("category","1")
    p=ResearchPlan(question="category",evaluator=e.id,evaluator_version=e.version,factors=(FactorSpec(id="category",kind="category",levels=("A","B"),probabilities=(0.,1.)),),metrics=e.metrics,design=DesignSpec(method="iid",size=128),entropy=1,experimental_unit="trial",primary_metric="y")
    assert all(t.parameters==("B",) for t in materialize(p).trials)

def test_resource_and_corruption(tmp_path):
    f=materialize(plan(1))
    with Project(tmp_path) as p:
        p.submit(f)
        with p.scheduler_lock():
            tid=f.trials[0].id;l=p.claim(tid,3)
            with pytest.raises(ValueError):p.finish(tid,l,"succeeded",{"y":5},quota=1)
            assert p.status(f.id)["counts"]["running"]==1
            assert p.finish(tid,l,"succeeded",{"y":5})
        row=p.results(f.id)[0]
        (p.blobs/row["blob"]).write_bytes(b"tamper")
        assert p.integrity()["corrupt"]
        with p.scheduler_lock():
            with pytest.raises(ValueError):p.recover()

def test_stochastic_unplanned_contrast_is_exploratory(tmp_path):
    e=builtin_registry().get("seeded_noise","1")
    p=ResearchPlan(question="paired",evaluator=e.id,evaluator_version=e.version,factors=(FactorSpec(id="x",kind="integer",levels=(1,2,3)),),metrics=e.metrics,design=DesignSpec(method="grid",paired=True,replicates=3),entropy=3,experimental_unit="trial",primary_metric="y",analysis_family="paired",contrast_points=((0,1),))
    f=materialize(p)
    with Project(tmp_path) as project:
        project.submit(f);run_sequential(project,f.id)
        assert compare(project,f.id,0,1,mode="paired")["interval"] is not None
        a=compare(project,f.id,0,2,mode="paired")
        assert a["exploratory"] and a["interval"] is None
        assert compare_campaigns(project,f.id,f.id)["delta"]==0

def test_sensitivity_endpoints():
    x=2.;h=.1
    assert derivative(x,h,2.,4.,{x:4.,x+h:(x+h)**2,x+h/2:(x+h/2)**2},"m","m2")["derivative"]==pytest.approx(4.1)
    with pytest.raises(ValueError):derivative(x,h,0.,4.,{x:4.},"m","m2")
    with pytest.raises(ValueError):derivative(x,h,0.,4.,{},"unknown","m2")
