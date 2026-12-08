import csv,json,hashlib,zipfile,math
from importlib.resources import files
from dataclasses import replace
import pytest
from aetherexperiment.contracts import ResearchPlan,FactorSpec,DesignSpec,MetricSpec
from aetherexperiment.registry import Evaluator,Registry,builtin_registry
from aetherexperiment.engine import run_sequential
from aetherexperiment.designs import materialize
from aetherexperiment.store import Project
from aetherexperiment.exports import export_report
from aetherexperiment.bundles import create_bundle,verify_bundle,replay_bundle
from aetherexperiment.canonical import canonical,digest

def plan(i):return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

def test_f1_mixed_typed_and_missing_roundtrip(tmp_path):
    f=materialize(plan(17))
    with Project(tmp_path/"lab") as p:
        p.submit(f);run_sequential(p,f.id)
        report=tmp_path/"report";export_report(p,f.id,report)
        rows=p.results(f.id);schema=json.loads((report/"schema.json").read_text())
        with (report/"typed.csv").open(newline="",encoding="utf-8") as stream:
            actual=[{k:json.loads(v) for k,v in row.items()} for row in csv.DictReader(stream)]
        assert [x["factor:action"] for x in actual]==["ok","fail"]
        assert [x["metric:y"] for x in actual]==[1.,None]
        assert type(actual[0]["metric:y"]) is float and type(actual[0]["attempt"]) is int
        assert schema["metrics"][0]["unit"]=="1"
        manifest=json.loads((report/"report-manifest.json").read_text())
        assert all(hashlib.sha256((report/k).read_bytes()).hexdigest()==v for k,v in manifest["files"].items())
        chart=json.loads((report/"chart.json").read_text())
        with (report/"chart.csv").open(newline="",encoding="utf-8") as stream:
            assert [json.loads(r["value_json"]) for r in csv.DictReader(stream)]==[p["value"] for p in chart["points"]]
        assert json.loads((report/"chart-series.json").read_text())["digest"]==chart["digest"]
        assert "controlled diagnostic failure" in (report/"report.html").read_text(encoding="utf-8")
    f=materialize(plan(2))
    with Project(tmp_path/"grid") as p:
        p.submit(f);run_sequential(p,f.id);export_report(p,f.id,tmp_path/"grid-report")
        with (tmp_path/"grid-report"/"typed.csv").open(newline="",encoding="utf-8") as stream:
            assert all(type(json.loads(r["factor:a"])) is int for r in csv.DictReader(stream))
    print("F1_EVIDENCE",json.dumps(manifest))

def test_f2_failure_replay_and_expansion(tmp_path):
    f=materialize(plan(17))
    with Project(tmp_path/"lab") as p:
        p.submit(f);run_sequential(p,f.id)
        path=tmp_path/"failure.zip";create_bundle(p,f.id,path)
    replay=replay_bundle(path,tmp_path/"replay")
    assert replay["divergences"]==0 and {r["classification"] for r in replay["trials"]}=={"byte_identical","same_status"}
    bomb=tmp_path/"bomb.zip"
    with zipfile.ZipFile(bomb,"w",compression=zipfile.ZIP_DEFLATED) as z:z.writestr("frozen.json",b"0"*2_000_000)
    with pytest.raises(ValueError,match="expansion"):verify_bundle(bomb)
    # A legitimate foreign evaluator manifest is verifiable but never executable by default.
    reg=Registry();e=builtin_registry().validate(plan(1));reg.register(replace(e,code_identity="explicit-foreign-version"))
    f=materialize(plan(1),reg)
    with Project(tmp_path/"foreign") as p:
        p.submit(f,reg);run_sequential(p,f.id,reg)
        # Bundle creation is normally for built-ins; use original valid structure and replace frozen identity via trusted registry.
        # A foreign plan is deliberately not auto-imported by the runtime.
        foreign=tmp_path/"foreign.zip";create_bundle(p,f.id,foreign)
    v=verify_bundle(foreign);assert v["verified"] and not v["replay_compatible"]
    with pytest.raises(ValueError):replay_bundle(foreign,tmp_path/"must-not-execute")
    assert not (tmp_path/"must-not-execute").exists()
    print("F2_EVIDENCE",json.dumps({"failure_replay":replay,"foreign":v}))
