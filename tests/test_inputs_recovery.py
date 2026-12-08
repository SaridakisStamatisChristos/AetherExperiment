import multiprocessing as mp,os
import pytest
from aetherexperiment.store import Project
from aetherexperiment.registry import builtin_registry
from aetherexperiment.contracts import FactorSpec,ResearchPlan,DesignSpec
from aetherexperiment.designs import materialize
from aetherexperiment.scheduler import run_local
from aetherexperiment.bundles import create_bundle,replay_bundle

def test_explicit_input(tmp_path):
    e=builtin_registry().get("series_mean","1")
    with Project(tmp_path/"lab") as p:
        ref=p.import_input(b"[1,2,3]")
        plan=ResearchPlan(question="mean",evaluator=e.id,evaluator_version=e.version,
            factors=(FactorSpec(id="scale",kind="integer",unit="1",levels=(2,)),),metrics=e.metrics,design=DesignSpec(method="grid"),
            entropy=42,experimental_unit="trial",primary_metric="y",inputs=(ref,))
        f=materialize(plan);p.submit(f);run_local(p,f.id)
        assert p.results(f.id)[0]["result"]["y"]==4.
        assert f.trials[0].input_hashes==(ref.sha256,)
        create_bundle(p,f.id,tmp_path/"bundle.zip")
        p.backup(tmp_path/"backup")
    assert replay_bundle(tmp_path/"bundle.zip",tmp_path/"replay")["divergences"]==0
    with Project(tmp_path/"backup") as p: assert p.input_payload(f)=={"series":[1,2,3]}
    with Project(tmp_path/"missing") as p:
        with pytest.raises(ValueError):p.submit(f)

def _crash_publish(path,tid):
    with Project(path) as p:
        with p.scheduler_lock():
            lease=p.claim(tid,3)
            original=p.publish
            def crash(raw,quota):
                original(raw,quota);os._exit(17)
            p.publish=crash
            p.finish(tid,lease,"succeeded",{"y":4.})

def test_crash_recovery(tmp_path):
    e=builtin_registry().get("quadratic","1")
    f=materialize(ResearchPlan(question="recovery",evaluator=e.id,evaluator_version=e.version,
        factors=(FactorSpec(id="x",kind="integer",levels=(2,)),),metrics=e.metrics,design=DesignSpec(method="grid"),entropy=42,experimental_unit="trial",primary_metric="y"))
    with Project(tmp_path) as p:p.submit(f)
    proc=mp.get_context("spawn").Process(target=_crash_publish,args=(str(tmp_path),f.trials[0].id))
    proc.start();proc.join(20)
    if proc.is_alive():proc.kill();proc.join();pytest.fail("fault harness timed out")
    assert proc.exitcode==17
    with Project(tmp_path) as p:
        assert p.trials(f.id)[0]["state"]=="running"
        assert p.integrity()["orphans"]
        run_local(p,f.id)
        assert p.status(f.id)["all_succeeded"] and p.status(f.id)["attempts"]==2
        assert p.integrity()["sqlite"]==["ok"]

def test_project_lock(tmp_path):
    with Project(tmp_path) as a,Project(tmp_path) as b:
        with a.scheduler_lock():
            with pytest.raises(OSError):
                with b.scheduler_lock():pass
