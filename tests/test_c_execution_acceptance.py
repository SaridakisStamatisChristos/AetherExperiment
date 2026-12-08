"""Native execution integrity acceptance, including independent process and fault paths."""
import os,time,json,threading,multiprocessing as mp,errno,sqlite3
from contextlib import contextmanager
from dataclasses import replace
from importlib.resources import files
import pytest
from aetherexperiment.contracts import ResearchPlan,FactorSpec,DesignSpec,Budget,MetricSpec
from aetherexperiment.canonical import canonical,digest
from aetherexperiment.designs import materialize
from aetherexperiment.registry import builtin_registry,Registry,Evaluator
from aetherexperiment.engine import run_sequential,run_local
from aetherexperiment.scheduler import decode_envelope
from aetherexperiment.store import Project
from aetherexperiment.analysis import analyze

def plan(i):return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]))

def diagnostic(levels,replicates=1,timeout=10.):
    p=plan(17)
    return materialize(p.model_copy(update={"factors":(FactorSpec(id="action",kind="category",levels=levels),),"design":DesignSpec(method="grid",replicates=replicates),"budget":Budget(timeout_s=timeout,campaign_s=60.)}))

def semantic(rows):return digest("C-result-set",sorted((r["id"],r["spec"]["stream"],r["result"]) for r in rows))

def wait_until(fn,timeout=30):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        result=fn()
        if result:return result
        time.sleep(.02)
    raise AssertionError("bounded wait expired")

def live_pid(pid):
    if os.name=="nt":
        import ctypes
        from ctypes import wintypes
        k=ctypes.WinDLL("kernel32",use_last_error=True)
        k.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];k.OpenProcess.restype=wintypes.HANDLE
        k.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD];k.WaitForSingleObject.restype=wintypes.DWORD
        k.CloseHandle.argtypes=[wintypes.HANDLE];k.CloseHandle.restype=wintypes.BOOL
        h=k.OpenProcess(0x00100000,False,pid)
        if not h:return False
        try:return k.WaitForSingleObject(h,0)==258
        finally:k.CloseHandle(h)
    from pathlib import Path
    try:return (Path("/proc")/str(pid)/"stat").read_text().rsplit(")",1)[1].split()[0]!="Z"
    except FileNotFoundError:return False

def run_thread(path,cid,workers=1):
    output={}
    def work():
        try:
            with Project(path) as p:output["result"]=run_local(p,cid,workers)
        except BaseException as exc:output["error"]=exc
    thread=threading.Thread(target=work,daemon=True);thread.start()
    return thread,output

def join_thread(thread,output):
    thread.join(60)
    assert not thread.is_alive()
    if "error" in output:raise output["error"]
    return output["result"]

def test_c1_deterministic_parallel_and_envelope(tmp_path):
    f=materialize(plan(2))
    with Project(tmp_path/"seq") as p:
        p.submit(f);expected=semantic(run_sequential(p,f.id))
    with Project(tmp_path/"par") as p:
        p.submit(f);report=run_local(p,f.id,min(2,os.cpu_count() or 1))
        actual=semantic(p.results(f.id));assert actual==expected and report["status"]["all_succeeded"]
        attempts=p.attempts(f.id)
        assert all(a["metadata"]["worker_thread_limit"]==1 for a in attempts)
        assert all(a["metadata"]["pid"]!=os.getpid() and a["metadata"]["elapsed_s"]>=0 for a in attempts)
        assert all(not live_pid(a["metadata"]["pid"]) for a in attempts)
        print("C1_EVIDENCE",json.dumps({"expected":expected,"actual":actual,"peak_workers":report["peak_workers"],"attempts":len(attempts),"pids":[a["metadata"]["pid"] for a in attempts]}))
    for raw in (b"[]",b"{}",b'{"status":"succeeded","pid":1}',b"x"*17000):
        with pytest.raises(ValueError):decode_envelope(raw,10,1)

def test_c2_active_pause_resume_and_cancel_publication(tmp_path):
    f=diagnostic(("delay","ok"))
    path=tmp_path/"pause"
    with Project(path) as p:
        p.submit(f);thread,out=run_thread(path,f.id)
        wait_until(lambda:next((a for a in p.attempts(f.id) if a["status"]=="running" and a["metadata"]),None))
        p.command(f.id,"pause")
        paused=join_thread(thread,out)
        assert paused["stop_reason"]=="pause" and paused["status"]["counts"]["succeeded"]==1 and paused["status"]["counts"]["queued"]==1
        before=next(r for r in p.results(f.id) if r["state"]=="succeeded")
        run_local(p,f.id)
        assert p.status(f.id)["all_succeeded"] and p.status(f.id)["attempts"]==2
        assert next(r for r in p.results(f.id) if r["id"]==before["id"])==before
        assert all(not live_pid(a["metadata"]["pid"]) for a in p.attempts(f.id))
    f=diagnostic(("ok","delay"))
    with Project(tmp_path/"cancel") as p:
        p.submit(f)
        with p.scheduler_lock():
            tid=f.trials[0].id;l=p.claim(tid,3)
            assert p.finish(tid,l,"succeeded",{"y":1.})
            p.command(f.id,"cancel")
            assert not p.finish(tid,l,"cancelled")
        report=run_local(p,f.id)
        assert report["status"]["counts"]["succeeded"]==1 and report["status"]["counts"]["cancelled"]==1
        assert p.results(f.id)[0]["result"]=={"y":1.}
        print("C2_EVIDENCE",json.dumps({"paused":paused,"cancel_after_success":report}))

def _supervisor(path,cid):
    with Project(path) as p:run_local(p,cid)

def _after_commit(path,tid):
    with Project(path) as p:
        with p.scheduler_lock():
            lease=p.claim(tid,3);real=p.transaction
            @contextmanager
            def crash():
                with real():yield
                os._exit(73)
            p.transaction=crash
            p.finish(tid,lease,"succeeded",{"y":1.})

def test_c3_kill_live_supervisor_and_post_commit(tmp_path):
    f=diagnostic(("delay","ok"))
    path=tmp_path/"crash"
    with Project(path) as p:p.submit(f)
    proc=mp.get_context("spawn").Process(target=_supervisor,args=(str(path),f.id))
    proc.start()
    try:
        with Project(path) as p:
            a=wait_until(lambda:next((a for a in p.attempts(f.id) if a["status"]=="running" and a["metadata"]),None))
            pid=a["metadata"]["pid"];lease=a["lease"]
            proc.kill();proc.join(10);assert not proc.is_alive()
            wait_until(lambda:not live_pid(pid))
            assert p.status(f.id)["counts"]["running"]==1
            with p.scheduler_lock():
                assert p.recover()==1
                assert not p.finish(a["trial"],lease,"succeeded",{"y":1.})
            run_local(p,f.id)
            assert p.status(f.id)["all_succeeded"] and p.status(f.id)["attempts"]==3
            after=semantic(p.results(f.id));attempts=p.attempts(f.id)
            assert attempts[0]["lease"]!=attempts[1]["lease"] and attempts[0]["metadata"]["stream"]==attempts[1]["metadata"]["stream"]
    finally:
        if proc.is_alive():proc.kill();proc.join()
        proc.close()
    with Project(tmp_path/"control") as p:
        p.submit(f);expected=semantic(run_sequential(p,f.id))
        assert after==expected
    f=diagnostic(("ok",))
    path=tmp_path/"after"
    with Project(path) as p:p.submit(f)
    child=mp.get_context("spawn").Process(target=_after_commit,args=(str(path),f.trials[0].id))
    child.start();child.join(20)
    if child.is_alive():child.kill();child.join();pytest.fail("post-commit fault harness timeout")
    assert child.exitcode==73;child.close()
    with Project(path) as p:
        assert p.status(f.id)["all_succeeded"] and p.status(f.id)["attempts"]==1
        before=p.results(f.id);run_local(p,f.id);assert p.results(f.id)==before
        assert p.integrity()["sqlite"]==["ok"]
        print("C3_EVIDENCE",json.dumps({"uninterrupted_hash":expected,"recovered_hash":after,"crashed_worker_pid":pid,"worker_reaped":True,"post_commit":p.status(f.id)}))

def adversarial_output(p,rng):
    a=p["action"]
    return {"badshape":[], "missing":{}, "bool":{"y":True}, "oversize":{"y":10**120}, "nan":{"y":float("nan")}, "valid":{"y":2}}[a]

def optional_output(p,rng):return {}

def test_c4_ingestion_and_optional_missing(tmp_path):
    p=plan(17)
    metric=MetricSpec(id="y",unit="1",definition="adversarial")
    e=Evaluator("adversarial","1",("action",),(metric,),False,"trusted-fixture",adversarial_output)
    registry=Registry();registry.register(e)
    p=p.model_copy(update={"evaluator":e.id,"metrics":e.metrics,"factors":(FactorSpec(id="action",kind="category",levels=("badshape","missing","bool","oversize","nan","valid")),),"budget":Budget(result_bytes=100)})
    f=materialize(p,registry)
    with Project(tmp_path/"bad") as q:
        q.submit(f,registry);run_local(q,f.id,min(2,os.cpu_count() or 1),registry=registry)
        assert q.status(f.id)["counts"]["failed"]==5 and q.status(f.id)["counts"]["succeeded"]==1
        assert len([r for r in q.results(f.id) if r["blob"]])==1
        assert all(a["metadata"]["environment"]["dependencies"]["numpy"] for a in q.attempts(f.id))
        with pytest.raises(ValueError):q.read_blob("../../escape")
        assert any("oversized result" in (a["diagnostic"] or "") for a in q.attempts(f.id))
        print("C4_EVIDENCE",json.dumps({"status":q.status(f.id),"diagnostics":[a["diagnostic"] for a in q.attempts(f.id)]}))
    e=replace(e,id="optional",metrics=(metric.model_copy(update={"required":False}),),function=optional_output)
    registry=Registry();registry.register(e)
    p=p.model_copy(update={"evaluator":e.id,"metrics":e.metrics,"factors":(FactorSpec(id="action",kind="category",levels=("valid",)),)})
    f=materialize(p,registry)
    with Project(tmp_path/"optional") as q:
        q.submit(f,registry);run_local(q,f.id,registry=registry)
        assert q.results(f.id)[0]["result"]=={} and q.status(f.id)["all_succeeded"]

def test_c5_mixed_partition_and_disk_lock(tmp_path):
    f=diagnostic(("ok","fail","delay"),replicates=2,timeout=1.5)
    path=tmp_path/"mixed"
    with Project(path) as p:
        p.submit(f);thread,out=run_thread(path,f.id)
        wait_until(lambda:p.status(f.id)["counts"]["timed_out"]>=1)
        p.command(f.id,"cancel")
        report=join_thread(thread,out);counts=report["status"]["counts"]
        assert sum(counts.values())==6 and counts["succeeded"]==2 and counts["failed"]==2 and counts["timed_out"]==1 and counts["cancelled"]==1
        assert report["status"]["completed"] and not report["status"]["all_succeeded"]
        accepted=[r for r in p.results(f.id) if r["blob"]];assert len(accepted)==2
        assert sum(p.trial_page(f.id,state=k)["total"] for k in counts)==6
        print("C5_EVIDENCE",json.dumps(report))
    f=materialize(plan(2))
    with Project(tmp_path/"fault") as p:
        p.submit(f)
        with p.scheduler_lock():
            tid=f.trials[0].id;lease=p.claim(tid,3);p.finish(tid,lease,"succeeded",{"y":4})
            tid2=f.trials[1].id;lease2=p.claim(tid2,3);real=p.publish
            def no_space(*args):raise OSError(errno.ENOSPC,"injected disk full")
            p.publish=no_space
            with pytest.raises(OSError):p.finish(tid2,lease2,"succeeded",{"y":5})
            p.publish=real
            assert p.finish(tid2,lease2,"failed",diagnostic="disk full")
        before=p.results(f.id)
        other=sqlite3.connect(p.path/"project.sqlite",isolation_level=None)
        try:
            other.execute("BEGIN IMMEDIATE");p.db.execute("PRAGMA busy_timeout=100")
            with pytest.raises(sqlite3.OperationalError):p.command(f.id,"pause")
        finally:other.rollback();other.close()
        assert p.results(f.id)==before and p.integrity()["sqlite"]==["ok"]
