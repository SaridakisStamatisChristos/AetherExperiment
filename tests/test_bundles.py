import csv,json,zipfile
import pytest
from aetherexperiment.contracts import FactorSpec,ResearchPlan,DesignSpec
from aetherexperiment.registry import builtin_registry
from aetherexperiment.designs import materialize
from aetherexperiment.engine import run_sequential
from aetherexperiment.store import Project
from aetherexperiment.bundles import create_bundle,verify_bundle,replay_bundle
from aetherexperiment.exports import export_report

def frozen():
    e=builtin_registry().get("seeded_noise","1")
    return materialize(ResearchPlan(question="<script>alert(1)</script>",evaluator=e.id,evaluator_version=e.version,
        factors=(FactorSpec(id="x",kind="integer",levels=(1,2)),),metrics=e.metrics,design=DesignSpec(method="grid",replicates=2),entropy=42,experimental_unit="trial",primary_metric="y"))

def test_export_bundle_replay(tmp_path):
    f=frozen();bundle=tmp_path/"test.zip"
    with Project(tmp_path/"lab") as p:
        p.submit(f);run_sequential(p,f.id)
        result=export_report(p,f.id,tmp_path/"report")
        assert "response.svg" in result["files"]
        assert "<script>alert(1)</script>" not in (tmp_path/"report"/"report.html").read_text()
        with (tmp_path/"report"/"typed.csv").open() as stream:
            rows=list(csv.reader(stream))
            assert all(type(json.loads(r[3])) is int for r in rows[1:])
        create_bundle(p,f.id,bundle)
    v=verify_bundle(bundle)
    assert v["verified"] and v["replay_compatible"] and v["trials"]==4
    replay=replay_bundle(bundle,tmp_path/"replay")
    assert replay["divergences"]==0 and all(r["classification"]=="byte_identical" for r in replay["trials"])

@pytest.mark.parametrize("attack",["traversal","duplicate","tamper","symlink"])
def test_adversarial_zip(tmp_path,attack):
    f=frozen();bundle=tmp_path/"good.zip"
    with Project(tmp_path/"lab") as p:
        p.submit(f);run_sequential(p,f.id);create_bundle(p,f.id,bundle)
    bad=tmp_path/"bad.zip"
    with zipfile.ZipFile(bundle) as src,zipfile.ZipFile(bad,"w") as dst:
        for name in src.namelist():
            raw=src.read(name)
            if name=="frozen.json" and attack=="tamper":raw+=b" "
            if name=="frozen.json" and attack=="symlink":
                item=zipfile.ZipInfo(name);item.create_system=3;item.external_attr=0o120777<<16;dst.writestr(item,raw)
            else:dst.writestr(name,raw)
        if attack=="traversal":dst.writestr("../escape",b"bad")
        if attack=="duplicate":dst.writestr("frozen.json",b"bad")
    with pytest.raises(ValueError):verify_bundle(bad)
