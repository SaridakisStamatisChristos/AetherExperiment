import pytest
from aetherexperiment.canonical import canonical,loads,digest
from aetherexperiment.seeds import stream_id,generator
from aetherexperiment.contracts import FactorSpec,ResearchPlan,DesignSpec
from aetherexperiment.registry import builtin_registry,measurement

@pytest.mark.parametrize("raw",['{"a":1,"a":2}','NaN','Infinity','1e999'])
def test_bad_json(raw):
    with pytest.raises(ValueError): loads(raw)

def test_canonical():
    assert canonical({"b":-0.0,"a":True})==b'{"a":true,"b":0.0}'
    assert digest("a",True)!=digest("a",1)
    assert digest("a",1)!=digest("a",1.0)
    assert digest("a",1)!=digest("b",1)

@pytest.mark.parametrize("kind,levels",[("integer",(True,)),("float",(1,)),("boolean",(0,)),("category",("A","A")),("float",(float("inf"),))])
def test_bad_factor(kind,levels):
    with pytest.raises(ValueError): FactorSpec(id="x",kind=kind,levels=levels)

def test_seed():
    a=stream_id("evaluation",17,"trial1")
    b=stream_id("evaluation",17,"trial2")
    assert a!=b
    assert generator(a).normal()==generator(a).normal()
    assert a!=stream_id("order",17,"trial1")

def test_registry():
    r=builtin_registry()
    e=r.get("arithmetic","1")
    assert measurement(e,e.function({"a":2,"b":3},generator(stream_id("evaluation",1,"t"))),100)=={"y":5}
    with pytest.raises(ValueError): r.register(e)
    with pytest.raises(ValueError): r.get("arithmetic","2")
    with pytest.raises(ValueError): measurement(e,{"y":float("inf")},100)
    with pytest.raises(ValueError): measurement(e,{},100)

def test_plan_roundtrip():
    e=builtin_registry().get("arithmetic","1")
    p=ResearchPlan(question="sum",evaluator=e.id,evaluator_version=e.version,
        factors=(FactorSpec(id="a",kind="integer",levels=(2,)),FactorSpec(id="b",kind="integer",levels=(3,))),
        metrics=e.metrics,design=DesignSpec(method="grid"),entropy=4,experimental_unit="trial",primary_metric="y")
    assert ResearchPlan.from_json(p.model_dump_json())==p
    assert builtin_registry().validate(p)==e
