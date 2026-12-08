"""B1–B5 acceptance fixtures: domain and design oracles independent of materialization."""
from dataclasses import replace
from importlib.resources import files
from itertools import product
import json,math
from collections import Counter
import numpy as np
import pytest
from aetherexperiment.contracts import ResearchPlan,FactorSpec,DesignSpec,Expression,Predicate,Budget
from aetherexperiment.canonical import canonical
from aetherexperiment.designs import materialize,validate_frozen,design_summary
from aetherexperiment.registry import builtin_registry
from aetherexperiment.engine import run_sequential
from aetherexperiment.analysis import factorial_effects
from aetherexperiment.store import Project

def plan(i):return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

def test_b1_exact_oat_baseline_precision():
    p=plan(2);base=(1,3)
    oat=p.model_copy(update={"design":DesignSpec(method="oat",baseline=base)})
    assert [t.parameters for t in materialize(oat).trials]==[(1,3),(2,3),(1,4),(1,5)]
    pred=Predicate(left=Expression(op="factor",factor="a"),op="gt",right=Expression(op="constant",value=1))
    invalid=oat.model_copy(update={"design":oat.design.model_copy(update={"constraints":(pred,)})})
    with pytest.raises(ValueError,match="baseline excluded"):materialize(invalid)
    with pytest.raises(ValueError):materialize(oat.model_copy(update={"design":DesignSpec(method="oat",baseline=(99,3))}))
    with pytest.raises(ValueError):FactorSpec.from_json('{"id":"a","kind":"float","levels":[1.0,1.00000000000000001]}')
    with pytest.raises(ValueError):materialize(p.model_copy(update={"budget":Budget(max_trials=5)}))
    print("B1_EVIDENCE",json.dumps({"rows":[t.parameters for t in materialize(oat).trials],"excluded_baseline_rejected":True}))

def test_b2_complete_blocks_and_order(tmp_path):
    p=plan(5);p=p.model_copy(update={"design":p.design.model_copy(update={"replicates":2})})
    f=materialize(p);blocks={}
    for t in f.trials:blocks.setdefault(t.block,[]).append(t.codes)
    assert len(blocks)==6 and all(sorted(codes)==list(product((-1,1),repeat=2)) for codes in blocks.values())
    assert len({t.id for t in f.trials})==24
    assert design_summary(f)["estimable_terms"]==[["x1"],["x2"],["x1","x2"]]
    p=plan(4)
    results=[]
    for randomize in (False,True):
        f=materialize(p.model_copy(update={"design":p.design.model_copy(update={"randomize":randomize})}))
        with Project(tmp_path/str(randomize)) as q:
            q.submit(f);run_sequential(q,f.id)
            results.append(factorial_effects(q,f.id))
    assert results[0]==results[1]
    assert [x["effect"] for x in results[0]["effects"]]==pytest.approx([4,-6,8])
    invalid=p.model_copy(update={"factors":(p.factors[0].model_copy(update={"levels":(-1,0,1)}),p.factors[1])})
    with pytest.raises(ValueError):materialize(invalid)
    invalid=p.model_copy(update={"factors":(p.factors[0].model_copy(update={"role":"block"}),p.factors[1])})
    with pytest.raises(ValueError):materialize(invalid)
    print("B2_EVIDENCE",json.dumps({"blocks":blocks,"effects":results[0]["effects"]}))

def test_b3_integer_categorical_replay():
    e=builtin_registry().get("category","1");p=plan(8)
    reports=[]
    for seed in (11,29,53):
        f=materialize(p.model_copy(update={"entropy":seed,"design":DesignSpec(method="iid",size=2048)}))
        assert f==materialize(f.plan)
        x=np.array([t.parameters[0]=="B" for t in f.trials],dtype=float)
        assert abs(x.mean()-.75)<.05 and abs(x.var()-.1875)<.04
        reports.append({"seed":seed,"mean":float(x.mean()),"variance":float(x.var())})
    q=plan(7).model_copy(update={"factors":(FactorSpec(id="x",kind="integer",bounds=(-1,1)),),"design":DesignSpec(method="iid",size=512)})
    assert {t.parameters[0] for t in materialize(q).trials}=={-1,0,1}
    with pytest.raises(ValueError):FactorSpec(id="category",kind="category",levels=("A","B"),probabilities=(.4,.4))
    print("B3_EVIDENCE",json.dumps({"categorical":reports,"integer_endpoints":[-1,1]}))

def test_b4_scrambles_and_domains():
    p=plan(11);p=p.model_copy(update={"design":DesignSpec(method="sobol",size=64,replicates=3)})
    f=materialize(p);groups=[[t.coordinates for t in f.trials if t.replicate==i] for i in range(3)]
    assert all(len(g)==64 and all(0<=x[0]<1 for x in g) for g in groups)
    assert len({canonical(g) for g in groups})==3 and len(set(design_summary(f)["design_streams"]))==3
    assert canonical(materialize(p).model_dump(mode="json"))==canonical(f.model_dump(mode="json"))
    for t in f.trials:assert t.parameters[0]==t.coordinates[0]
    p2=p.model_copy(update={"factors":(FactorSpec(id="x",kind="float",bounds=(1.,100.),scale="log"),)})
    for t in materialize(p2).trials:assert t.parameters[0]==pytest.approx(100**t.coordinates[0])
    with pytest.raises(ValueError):materialize(p.model_copy(update={"factors":(FactorSpec(id="x",kind="integer",bounds=(0,10)),)}))
    with pytest.raises(ValueError):materialize(p.model_copy(update={"design":DesignSpec(method="sobol",size=63)}))
    with pytest.raises(ValueError):materialize(p.model_copy(update={"factors":(FactorSpec(id="x",kind="float",bounds=(1.,math.nextafter(1.,2.))),)}))
    pred=Predicate(left=Expression(op="factor",factor="x"),op="ge",right=Expression(op="constant",value=0))
    with pytest.raises(ValueError):materialize(p.model_copy(update={"design":DesignSpec(method="sobol",size=64,constraints=(pred,))}))
    print("B4_EVIDENCE",json.dumps({"manifest":f.manifest_digest,"streams":design_summary(f)["design_streams"],"raw_coordinates":groups}))

def test_b5_freeze_revisions_and_tamper(tmp_path):
    p=plan(2);f=materialize(p.model_copy(update={"design":DesignSpec(method="grid",replicates=3,paired=True)}))
    assert len(f.trials)==6*3 and len({t.id for t in f.trials})==18
    assert design_summary(f)["resource_estimate"]["logical_trials"]==18
    changed=materialize(f.plan.model_copy(update={"question":"edited plan"}))
    assert changed.id!=f.id
    with Project(tmp_path) as q:
        q.submit(f);assert q.campaign(f.id).manifest_digest==f.manifest_digest
        parent=q.db.execute("SELECT revision FROM project_head").fetchone()[0]
        q.submit(changed)
        assert q.db.execute("SELECT parent FROM revisions WHERE id=(SELECT revision FROM project_head)").fetchone()[0]==parent
        assert q.campaign(f.id)==f
    # Python equality treats True == 1: byte-level canonical comparison must reject it.
    t=f.trials[0].model_copy(update={"parameters":(True,*f.trials[0].parameters[1:])})
    with pytest.raises(ValueError):validate_frozen(f.model_copy(update={"trials":(t,*f.trials[1:])}))
    with pytest.raises(ValueError):materialize(p.model_copy(update={"analysis_family":"iid_mean"}))
    with pytest.raises(ValueError):materialize(p.model_copy(update={"analysis_family":"welch"}))
    print("B5_EVIDENCE",json.dumps({"original":f.manifest_digest,"edited":changed.manifest_digest,"summary":design_summary(f)}))
