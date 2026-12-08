"""A4 independent real-process fault injection at both transaction boundaries."""
import multiprocessing as mp,os,json
from contextlib import contextmanager
import pytest
from aetherexperiment.store import Project,restore_project
from aetherexperiment.canonical import digest
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.engine import run_sequential
from importlib.resources import files

def _revision_crash(path,parent,phase):
    with Project(path) as p:
        real=p.transaction
        @contextmanager
        def crash():
            with real():
                yield
                if phase=="before":os._exit(31)
            os._exit(32)
        p.transaction=crash
        p.revise({"value":"new"},parent)

def _run_fault(fn,args,code):
    child=mp.get_context("spawn").Process(target=fn,args=args)
    child.start();child.join(20)
    if child.is_alive():
        child.kill();child.join();pytest.fail("fault harness timed out")
    assert child.exitcode==code
    child.close()

@pytest.mark.parametrize("phase,code",[("before",31),("after",32)])
def test_a4_revision_crash(tmp_path,phase,code):
    with Project(tmp_path) as p:parent=p.revise({"value":"original"})
    _run_fault(_revision_crash,(str(tmp_path),parent,phase),code)
    with Project(tmp_path) as p:
        head=p.db.execute("SELECT revision FROM project_head").fetchone()[0]
        old=p.db.execute("SELECT body FROM revisions WHERE id=?",(parent,)).fetchone()[0]
        assert json.loads(old)=={"value":"original"}
        assert head==(parent if phase=="before" else digest("aetherexperiment/revision/v1",parent,{"value":"new"}))
        assert p.integrity()["sqlite"]==["ok"] and not p.integrity()["foreign_keys"]
        print("A4_CRASH",json.dumps({"phase":phase,"exit":code,"prior_revision":parent,"head":head,"integrity":p.integrity()}))

def test_a4_restore_and_traversal(tmp_path):
    p=ResearchPlan.from_json(json.dumps(json.loads(files("aetherexperiment").joinpath("gallery","01.json").read_text())["plan"]))
    f=materialize(p)
    with Project(tmp_path/"source") as q:
        q.submit(f);rows=run_sequential(q,f.id)
        with pytest.raises(ValueError):q.read_blob("../project.sqlite")
        q.backup(tmp_path/"snapshot")
    restore_project(tmp_path/"snapshot",tmp_path/"restored")
    with Project(tmp_path/"restored") as q:
        assert q.results(f.id)==rows and q.campaign(f.id)==f
        assert q.integrity()=={"sqlite":["ok"],"foreign_keys":[],"corrupt":[],"orphans":[]}
        print("A4_BACKUP",json.dumps({"trial_ids":[r["id"] for r in rows],"blob_hashes":[r["blob"] for r in rows],"integrity":q.integrity()}))
    with pytest.raises(ValueError):restore_project(tmp_path/"snapshot",tmp_path/"restored")
