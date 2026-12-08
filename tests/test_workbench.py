from threading import Thread
from urllib.request import Request,urlopen
from urllib.error import HTTPError
import json
import pytest
from aetherexperiment.workbench import Workbench
from aetherexperiment.canonical import canonical
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential
from importlib.resources import files

def test_gallery(tmp_path):
    examples=list(files("aetherexperiment").joinpath("gallery").iterdir())
    assert len(examples)==19
    seen=set();evaluators=set()
    with Project(tmp_path) as p:
        for path in examples:
            data=json.loads(path.read_text())
            if "example_input" in data:p.import_input(data["example_input"].encode())
            plan=ResearchPlan.from_json(canonical(data["plan"]))
            frozen=materialize(plan);p.submit(frozen);results=run_sequential(p,frozen.id)
            assert len(results)==len(frozen.trials)
            assert sum(r["state"]=="failed" for r in results)==(1 if "Failure-aware" in data["name"] else 0)
            seen.add(plan.design.method);evaluators.add(plan.evaluator)
            assert all(r["result"] is not None for r in results if r["state"]=="succeeded")
    assert seen=={"grid","oat","factorial","block","iid","lhs","sobol"}
    from aetherexperiment.registry import builtin_registry
    assert evaluators=={e.id for e in builtin_registry().list()}

def test_http(tmp_path):
    server=Workbench(tmp_path,0);thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        root=server.origin
        def get(path): return json.loads(urlopen(Request(root+path,headers={"X-Aether-Token":server.token})).read())
        def post(path,data,origin=None):
            return json.loads(urlopen(Request(root+path,data=canonical(data),headers={"X-Aether-Token":server.token,"Origin":origin or root,"Content-Type":"application/json"})).read())
        assert len(get("/api/gallery"))==19
        g=get("/api/gallery")[0]
        with pytest.raises(HTTPError) as e: post("/api/preview",g["plan"],"https://other.invalid")
        assert e.value.code==403
        a=post("/api/preview",g["plan"]);b=post("/api/freeze",g["plan"])
        assert a==b
        assert get("/api/status?campaign="+b["campaign"])["planned"]==1
        with pytest.raises(HTTPError) as e: urlopen(root+"/api/campaigns")
        assert e.value.code==403
    finally:
        server.shutdown();server.server_close();thread.join()


def test_workbench_downloads(tmp_path):
    import io,zipfile
    server=Workbench(tmp_path,0);thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        g=json.loads(files("aetherexperiment").joinpath("gallery","01.json").read_text())
        frozen=materialize(ResearchPlan.from_json(canonical(g["plan"])))
        with Project(tmp_path) as p:p.submit(frozen);run_sequential(p,frozen.id)
        def download(path):
            request=Request(server.origin+path,data=canonical({"campaign":frozen.id}),headers={"X-Aether-Token":server.token,"Origin":server.origin,"Content-Type":"application/json"})
            with urlopen(request) as response:
                assert response.headers["Content-Type"]=="application/zip"
                return response.read()
        with zipfile.ZipFile(io.BytesIO(download("/api/export-report"))) as z:
            assert {"report.html","typed.csv","report-manifest.json"}<=set(z.namelist())
        raw=download("/api/export-bundle");dest=tmp_path/"download.zip";dest.write_bytes(raw)
        from aetherexperiment.bundles import verify_bundle
        assert verify_bundle(dest)["verified"]
    finally:
        server.shutdown();server.server_close();thread.join()
