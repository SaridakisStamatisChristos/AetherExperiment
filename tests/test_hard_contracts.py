import json,sys,importlib,importlib.metadata as md
from importlib.resources import files
import numpy as np
import pytest
from aetherexperiment.contracts import FactorSpec,ResearchPlan,MetricSpec,DesignSpec
from aetherexperiment.seeds import stream_id,generator
from aetherexperiment.designs import materialize
from aetherexperiment.registry import builtin_registry,Evaluator,measurement
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential
from aetherexperiment.analysis import factorial_effects
from aetherexperiment.canonical import canonical
def plan(i):return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

def test_doctor_missing_unsupported(monkeypatch):
    mod=importlib.import_module("aetherexperiment.doctor")
    real=mod.md.version
    def missing(name):
        if name=="numpy":raise md.PackageNotFoundError(name)
        return real(name)
    monkeypatch.setattr(mod.md,"version",missing)
    assert not mod.doctor()["ok"] and mod.doctor()["dependencies"]["numpy"] is None
    monkeypatch.setattr(mod.sys,"version_info",(3,13,0))
    assert not mod.doctor()["supported_runtime"]

@pytest.mark.parametrize("kind,value",[("boolean",True),("integer",1),("float",1.0),("category","1")])
def test_exact_scalar_json(kind,value):
    f=FactorSpec(id="x",kind=kind,levels=(value,),unit="unknown")
    roundtrip=FactorSpec.from_json(f.model_dump_json())
    assert type(roundtrip.levels[0]) is type(value)
    assert roundtrip==f
    assert roundtrip!=f.model_copy(update={"unit":"1"})

def test_bounds_metric_and_duplicate_json():
    with pytest.raises(ValueError):FactorSpec(id="x",kind="float",bounds=(2.,1.))
    with pytest.raises(ValueError):ResearchPlan.from_json('{"question":"a","question":"b"}')
    p=plan(1)
    with pytest.raises(ValueError):builtin_registry().validate(p.model_copy(update={"metrics":(MetricSpec(id="y",unit="m",definition="a+b"),)}))
    assert "properties" in ResearchPlan.model_json_schema()

def test_golden_rng():
    h=stream_id("evaluation",42,"fixture")
    assert h=="689ee8cff1ce3b279c7e64332326a94f76cb7ae0d85e2d9992475b77765c029b"
    assert generator(h).bit_generator.random_raw(4).tolist()==[15695725986694831091,4907347500837821969,9036870209457663217,3600709631339121535]
    p=plan(1);f=materialize(p)
    changed=materialize(p.model_copy(update={"entropy":43}))
    assert f.id!=changed.id and f.trials[0].stream!=changed.trials[0].stream

def test_missing_metric_and_oversize():
    e=Evaluator("optional","1",(),(MetricSpec(id="x",unit="1",definition="optional",required=False),),False,"fixture",lambda p,r:{})
    assert measurement(e,{},100)=={}
    with pytest.raises(ValueError):measurement(e,{"x":True},100)
    with pytest.raises(ValueError):measurement(e,{"x":100},1)

def test_factorial_independent_matrix_oracle(tmp_path):
    p=plan(4);f=materialize(p)
    with Project(tmp_path) as project:
        project.submit(f);run_sequential(project,f.id)
        rows=project.results(f.id);effects=factorial_effects(project,f.id)
        X=np.array([[1,*r["spec"]["codes"],np.prod(r["spec"]["codes"])] for r in rows])
        y=np.array([r["result"]["y"] for r in rows])
        beta=np.linalg.lstsq(X,y,rcond=None)[0]
        assert [effects["intercept"],*[e["effect"]/2 for e in effects["effects"]]]==pytest.approx(beta)
    f=materialize(plan(5))
    with Project(tmp_path/"block") as project:
        project.submit(f);run_sequential(project,f.id)
        a=factorial_effects(project,f.id)
        assert len(a["block_effects"])==3
        assert all([x["effect"] for x in b["effects"]]==pytest.approx([4,-6,8]) for b in a["block_effects"])

def test_unsupported_schema(tmp_path):
    import sqlite3
    with sqlite3.connect(tmp_path/"project.sqlite") as db:db.execute("PRAGMA user_version=999")
    with pytest.raises(ValueError):Project(tmp_path)
