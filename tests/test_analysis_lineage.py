import json
from importlib.resources import files
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.engine import run_sequential,record_analysis
from aetherexperiment.store import Project
from aetherexperiment.canonical import canonical
def test_analysis_identity_and_import_boundary(tmp_path):
    p=ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery","01.json").read_text())["plan"]))
    f=materialize(p)
    with Project(tmp_path) as project:
        project.submit(f)
        initial=record_analysis(project,f.id)
        assert initial==record_analysis(project,f.id)
        run_sequential(project,f.id)
        after=record_analysis(project,f.id)
        assert initial["id"]!=after["id"]
        assert initial["analysis"]["trial_set_digest"]!=after["analysis"]["trial_set_digest"]
        assert len(project.analysis_history(f.id))==2
        imported=project.import_observation({"source":"manual fixture","metric":"y","unit":"1","value":999,"experimental_unit":"external observation"})
        assert imported["origin"]=="imported_unverified" and not imported["executed"]
        assert record_analysis(project,f.id)==after
        assert project.imported_observations()==[imported]

def test_cache_persists(tmp_path):
    p=ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery","01.json").read_text())["plan"]))
    f=materialize(p)
    with Project(tmp_path) as project:
        project.submit(f);run_sequential(project,f.id);first=record_analysis(project,f.id)
    with Project(tmp_path) as project:
        assert record_analysis(project,f.id)==first
