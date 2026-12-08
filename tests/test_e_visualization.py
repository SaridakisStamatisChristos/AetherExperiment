import json
from importlib.resources import files
import pytest
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.engine import run_sequential
from aetherexperiment.store import Project
from aetherexperiment.visualization import chart_data,render_charts
from aetherexperiment.analysis import record_analysis,revise_analysis,analyze
from aetherexperiment.sensitivity import compare_campaigns
from aetherexperiment.canonical import canonical

def plan(i):return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

def test_e3_surface_mask_and_intervals(tmp_path):
    f=materialize(plan(2))
    with Project(tmp_path/"lab") as p:
        p.submit(f)
        with p.scheduler_lock():
            tid=f.trials[0].id;l=p.claim(tid,3);p.finish(tid,l,"failed",diagnostic="mask oracle")
        run_sequential(p,f.id)
        chart=chart_data(p,f.id);s=chart["surface"]
        assert s["x"]==[1,2] and s["y"]==[3,4,5]
        assert s["values"]==[[None,5],[5,6],[6,7]]
        assert s["mask"]==[[True,False],[False,False],[False,False]]
        assert s["counts"][0][0]=={"planned":1,"accepted":0}
        assert chart["interval"] is None
        names=render_charts(chart,tmp_path/"figures");assert "surface.png" in names and "surface.svg" in names
        for i in (13,14):
            g=materialize(plan(i));p.submit(g);run_sequential(p,g.id)
            c=chart_data(p,g.id)
            assert len(c["contrasts"])==1 and c["contrasts"][0]["interval"] is not None
            if i==13:assert c["contrasts"][0]["delta"]==pytest.approx(1)
            assert "contrasts.png" in render_charts(c,tmp_path/f"figures-{i}")
        print("E3_EVIDENCE",json.dumps(s))

def test_e4_analysis_revision_comparison(tmp_path):
    f=materialize(plan(2));g=materialize(plan(6))
    with Project(tmp_path) as p:
        for x in (f,g):p.submit(x);run_sequential(p,x.id)
        a=record_analysis(p,f.id);before=p.campaign(f.id)
        child=revise_analysis(p,f.id,a["id"],point=0,note="Exploratory cell")
        assert child["analysis"]["parent_analysis"]==a["id"]
        assert child["analysis"]["exploratory"] and child["analysis"]["interval"] is None
        assert p.campaign(f.id)==before and a["analysis"]==analyze(p,f.id)
        assert compare_campaigns(p,f.id,f.id)["delta"]==0
        c=compare_campaigns(p,f.id,g.id)
        assert c["interval"] is None and not c["pair_diagnostics"]["same_campaign"]
        assert c["shared_color_scale"]==[0,7]
        with pytest.raises(ValueError):revise_analysis(p,g.id,a["id"])
        h=materialize(plan(3));p.submit(h)
        with pytest.raises(ValueError):compare_campaigns(p,f.id,h.id)
        print("E4_EVIDENCE",json.dumps({"revision":child["id"],"parent":a["id"],"shared_scale":c["shared_color_scale"]}))
