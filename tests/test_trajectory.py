import pytest
from aetherexperiment.contracts import FactorSpec,ResearchPlan,DesignSpec
from aetherexperiment.registry import builtin_registry
from aetherexperiment.designs import materialize
from aetherexperiment.engine import run_sequential
from aetherexperiment.store import Project

def test_trajectory(tmp_path):
    e=builtin_registry().get("damped","1")
    f=materialize(ResearchPlan(question="decay",evaluator=e.id,evaluator_version=e.version,
        factors=(FactorSpec(id="a",kind="float",levels=(2.,),unit="1"),FactorSpec(id="k",kind="float",levels=(0.,1.),unit="1/s"),FactorSpec(id="tmax",kind="float",levels=(1.,),unit="s")),
        metrics=e.metrics,design=DesignSpec(method="grid"),entropy=5,experimental_unit="trajectory",primary_metric="y"))
    with Project(tmp_path) as p:
        p.submit(f); out=run_sequential(p,f.id)
        assert out[0]["result"]["y"]==2
        t=out[1]["result"]["_trajectory"]
        assert t["rows"][0]==[0,2]
        assert t["rows"][-1][1]==pytest.approx(2*0.36787944117144233)
        assert t["units"]==["s","1"]
        assert p.artifact_for_trial(f.id,out[1]["id"])==out[1]["result"]
