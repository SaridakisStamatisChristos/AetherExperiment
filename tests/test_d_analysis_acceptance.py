"""Independent D1–D5 numerical oracles and falsifiers."""
from importlib.resources import files
from dataclasses import replace
from math import sqrt,isclose
import json
import numpy as np
from scipy.stats import t as student
import pytest
from aetherexperiment.contracts import ResearchPlan,FactorSpec,DesignSpec,MetricSpec
from aetherexperiment.canonical import canonical
from aetherexperiment.designs import materialize
from aetherexperiment.registry import builtin_registry,Registry,Evaluator
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential
from aetherexperiment.analysis import moments,mean_interval,compare,analyze,factorial_effects,record_analysis,welch
from aetherexperiment.sensitivity import derivative,local_response,compare_campaigns
from aetherexperiment.exports import export_report

def plan(i):return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

def test_d1_numeric_reference():
    m=moments([1,2,3,4,5]);q=student.ppf(.975,4)
    assert m["mean"]==3 and m["variance"]==2.5 and m["se"]==pytest.approx(sqrt(.5))
    assert mean_interval(m)==pytest.approx([3-q*sqrt(.5),3+q*sqrt(.5)])
    assert moments([4]*3)["variance"]==0 and moments([])["mean"] is None
    assert moments([1])["variance"] is None
    assert moments([2**60,2**60+1,2**60+2])["variance"]==1
    with pytest.raises(ArithmeticError):moments([True,1])
    with pytest.raises(ArithmeticError):moments([-1e308,1e308])
    print("D1_EVIDENCE",json.dumps(m))

def test_d2_paired_oracle_and_falsifiers(tmp_path):
    p=plan(13).model_copy(update={"design":DesignSpec(method="grid",paired=True,replicates=3),"contrast_family_size":2})
    f=materialize(p)
    with Project(tmp_path) as q:
        q.submit(f)
        with q.scheduler_lock():
            for t in f.trials:
                l=q.claim(t.id,3);q.finish(t.id,l,"succeeded",{"y":0 if t.point==0 else t.replicate+1})
        expected=compare(q,f.id,0,1,mode="paired")
        half=student.ppf(1-.025/2,2)/sqrt(3)
        assert expected["delta"]==2 and expected["pair_summary"]["variance"]==1
        assert expected["interval"]==pytest.approx([2-half,2+half]) and expected["alpha"]==.025
        assert expected["relative_change"] is None and not expected["exploratory"]
        real=q.results;rows=real(f.id)
        q.results=lambda _:list(reversed(rows))
        assert compare(q,f.id,0,1,mode="paired")==expected
        q.results=lambda _:rows+[rows[0]]
        with pytest.raises(ValueError):compare(q,f.id,0,1,mode="paired")
        broken=[dict(rows[0],spec=dict(rows[0]["spec"],pair="wrong")),*rows[1:]]
        q.results=lambda _:broken
        with pytest.raises(ValueError):compare(q,f.id,0,1,mode="paired")
        q.results=real
        with pytest.raises(ValueError):compare(q,f.id,0,1,metric="unknown")
        print("D2_EVIDENCE",json.dumps(expected))
    with Project(tmp_path/"missing") as q:
        q.submit(f)
        with q.scheduler_lock():
            t=f.trials[0];l=q.claim(t.id,3);q.finish(t.id,l,"failed",diagnostic="injected missing pair")
        run_sequential(q,f.id)
        actual=compare(q,f.id,0,1,mode="paired")
        assert actual["pair_count"]==2 and actual["interval"] is None and actual["missing"]==1
    a=[3.,4.,8.,9.];b=[1.,2.,3.]
    wa=np.var(a,ddof=1)/len(a);wb=np.var(b,ddof=1)/len(b);df=(wa+wb)**2/(wa**2/(len(a)-1)+wb**2/(len(b)-1))
    w=welch(a,b,alpha=.025)
    delta=float(np.mean(a)-np.mean(b));half=student.ppf(1-.025/2,df)*sqrt(wa+wb)
    assert w["df"]==pytest.approx(df) and w["interval"]==pytest.approx([delta-half,delta+half])

def categorical_factorial(p,rng):
    a=1 if p["a"]=="high" else -1
    b=1 if p["b"] else -1
    return {"y":10+2*a-3*b+4*a*b}

def test_d3_categorical_and_missing_cell(tmp_path):
    e=Evaluator("categorical_factorial","1",("a","b"),(MetricSpec(id="y",unit="1",definition="coded response"),),False,"fixture-v1",categorical_factorial)
    reg=Registry();reg.register(e)
    p=plan(4).model_copy(update={"evaluator":e.id,"metrics":e.metrics,"factors":(FactorSpec(id="a",kind="category",levels=("low","high")),FactorSpec(id="b",kind="boolean",levels=(False,True)))})
    f=materialize(p,reg)
    with Project(tmp_path/"complete") as q:
        q.submit(f,reg);run_sequential(q,f.id,reg);a=factorial_effects(q,f.id)
        assert a["levels"]=={"a":["low","high"],"b":[False,True]}
        assert [x["effect"] for x in a["effects"]]==pytest.approx([4,-6,8])
        assert all(x["planned"]==x["eligible"]==1 for x in a["coverage"])
        print("D3_EVIDENCE",json.dumps(a))
    with Project(tmp_path/"missing") as q:
        q.submit(f,reg)
        with q.scheduler_lock():
            t=f.trials[0];l=q.claim(t.id,3);q.finish(t.id,l,"failed",diagnostic="missing cell")
        run_sequential(q,f.id,reg)
        a=factorial_effects(q,f.id)
        assert not a["available"] and not a["effects"] and sum(x["missing"] for x in a["coverage"])==1

def test_d4_paired_sensitivity_and_step_failures(tmp_path):
    p=plan(12).model_copy(update={"factors":(FactorSpec(id="x",kind="integer",unit="1",levels=(1,2,3)),),"design":DesignSpec(method="oat",baseline=(2,),paired=True,replicates=5),"analysis_family":"sensitivity"})
    f=materialize(p)
    with Project(tmp_path) as q:
        q.submit(f);run_sequential(q,f.id)
        a=local_response(q,f.id,"x")
        assert a["derivative_basis"]=="complete paired differences"
        assert a["derivatives"][0]["derivative"]==pytest.approx(1,abs=1e-14)
        print("D4_EVIDENCE",json.dumps(a))
    with pytest.raises(ValueError):derivative(1e16,.1,0.,2e16,{},"1","1")
    with pytest.raises(ValueError):derivative(2.,1.,0.,4.,{1.:1.,3.:None},"1","1")
    with pytest.raises(ValueError):derivative(2.,1.,0.,4.,{1.:1.,3.:9.},"unknown","1")

def test_d5_fixed_seed_integral_and_cache(tmp_path):
    reports=[]
    for seed in (11,29,53):
        for method in ("iid","sobol"):
            p=plan(7).model_copy(update={"entropy":seed,"design":DesignSpec(method=method,size=128 if method=="iid" else 64,replicates=1 if method=="iid" else 2),"analysis_family":"iid_mean" if method=="iid" else "qmc_mean"})
            f=materialize(p)
            with Project(tmp_path/f"{seed}-{method}") as q:
                q.submit(f);run_sequential(q,f.id)
                a=analyze(q,f.id)
                assert a["analysis_units"]==(128 if method=="iid" else 2)
                assert a["interval"] is not None
                expected=float(np.mean([t.parameters[0]**2 for t in f.trials]))
                actual=a["estimand_summary"]["mean"]
                assert actual==pytest.approx(expected) and abs(actual-1/3)<.12
                reports.append({"seed":seed,"method":method,"estimate":actual,"absolute_error":abs(actual-1/3),"units":a["analysis_units"],"scramble_means":a.get("scramble_means")})
    p=plan(7).model_copy(update={"design":DesignSpec(method="iid",size=4)})
    f=materialize(p)
    with Project(tmp_path/"cache") as q:
        q.submit(f)
        with q.scheduler_lock():
            t=f.trials[0];l=q.claim(t.id,3);q.finish(t.id,l,"failed",diagnostic="fixture")
        run_sequential(q,f.id)
        a=record_analysis(q,f.id)
        assert a["analysis"]["interval"] is None
        run_sequential(q,f.id,retry=True)
        b=record_analysis(q,f.id)
        assert a["id"]!=b["id"] and a["analysis"]["trial_set_digest"]!=b["analysis"]["trial_set_digest"]
        assert b["analysis"]["interval"] is not None
        exploratory=record_analysis(q,f.id,point=0);assert exploratory["analysis"]["exploratory"]
        export_report(q,f.id,tmp_path/"report")
        history=json.loads((tmp_path/"report"/"analysis-history.json").read_text())
        assert {x["id"] for x in history}=={a["id"],b["id"],exploratory["id"]}
        assert any(x["analysis"]["exploratory"] for x in history)
    print("D5_EVIDENCE",json.dumps({"oracle":1/3,"samples":reports,"limitation":"fixed seed observations, not universal superiority","analysis_ids":[a["id"],b["id"],exploratory["id"]]}))
