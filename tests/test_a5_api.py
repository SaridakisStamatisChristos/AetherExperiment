"""A5 parity of independent CLI process and trusted SDK spawn."""
import json,sys,subprocess
from importlib.resources import files
from dataclasses import replace
import pytest
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.registry import builtin_registry,Registry,measurement
from aetherexperiment.engine import run_sequential,run_local
from aetherexperiment.store import Project
from aetherexperiment.canonical import canonical

def trusted_normal(p,rng):
    return {"y":float(p["x"]+rng.normal())}

def invalid_result(p,rng):
    return {"y":float("nan")}

def plan(i):
    return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

@pytest.mark.parametrize("i",[1,12])
def test_a5_cli_sdk_parity(tmp_path,i):
    p=plan(i);f=materialize(p)
    source=tmp_path/"plan.json";source.write_bytes(canonical(p.model_dump(mode="json")))
    frozen=tmp_path/"frozen.json"
    def cli(*args):
        run=subprocess.run([sys.executable,"-m","aetherexperiment.cli",*map(str,args)],cwd=tmp_path,capture_output=True,text=True,check=True)
        return json.loads(run.stdout)
    assert cli("plan",source,"--out",frozen)["design_digest"]==f.design_digest
    assert cli("run",tmp_path/"cli",frozen)["status"]["all_succeeded"]
    actual=cli("results",tmp_path/"cli",f.id)
    with Project(tmp_path/"sdk") as q:
        q.submit(f);expected=run_sequential(q,f.id)
    assert canonical(actual)==canonical(expected)
    print("A5_CLI_PARITY",json.dumps({"campaign":f.id,"evaluator":p.evaluator,"observations":[r["blob"] for r in actual]}))

def test_a5_trusted_spawn_and_rejection(tmp_path):
    p=plan(12);base=builtin_registry().validate(p)
    e=replace(base,id="trusted_normal",code_identity="explicit-trusted-v1",function=trusted_normal)
    reg=Registry();reg.register(e);p=p.model_copy(update={"evaluator":e.id})
    f=materialize(p,reg)
    with Project(tmp_path/"seq") as q:
        q.submit(f,reg);expected=run_sequential(q,f.id,reg)
    with Project(tmp_path/"spawn") as q:
        q.submit(f,reg);assert run_local(q,f.id,registry=reg)["status"]["all_succeeded"]
        assert canonical(q.results(f.id))==canonical(expected)
        with pytest.raises(ValueError):run_local(q,f.id)
    broken=Registry();broken.register(replace(e,code_identity="broken-v1",function=invalid_result))
    f2=materialize(p,broken)
    with Project(tmp_path/"broken") as q:
        q.submit(f2,broken);run_local(q,f2.id,registry=broken)
        assert q.status(f2.id)["counts"]["failed"]==len(f2.trials)
        assert all(row["result"] is None for row in q.results(f2.id))
    with pytest.raises(ValueError):materialize(p.model_copy(update={"evaluator":"os.system"}))
    with pytest.raises(ValueError):measurement(e,{},100)
    with pytest.raises(ValueError):materialize(p.model_copy(update={"metrics":(p.metrics[0].model_copy(update={"unit":"kg"}),)}),reg)
