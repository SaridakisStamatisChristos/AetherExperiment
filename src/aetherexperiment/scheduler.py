"""Bounded spawn supervisor. One process per attempt; validated JSON result IPC.

No imported executable code. Pure built-ins are trusted, not sandboxed.
Deadlines are monotonic; worker exit alone never constitutes success.
"""
import os,time,multiprocessing as mp
from collections import deque
from dataclasses import dataclass
from .canonical import canonical,loads
from .designs import validate_frozen
from .registry import builtin_registry,measurement
from .seeds import generator

def _worker(conn,plan_raw,trial,limit):
    try:
        from .contracts import ResearchPlan
        plan=ResearchPlan.from_json(plan_raw)
        e=builtin_registry().validate(plan)
        params={f.id:v for f,v in zip(plan.factors,trial["parameters"])}
        result=measurement(e,e.function(params,generator(trial["stream"])),limit)
        raw=canonical({"status":"succeeded","result":result})
        if len(raw)>limit+4096: raise ValueError("result envelope too large")
    except Exception as exc:
        raw=canonical({"status":"failed","diagnostic":f"{type(exc).__name__}: {exc}"[:2048]})
    try: conn.send_bytes(raw)
    finally: conn.close()

@dataclass
class Active:
    trial:str
    lease:str
    process:object
    receiver:object
    started:float

def _stop(active):
    p=active.process
    try:
        p.join(0.1)
        if p.is_alive(): p.terminate(); p.join(0.5)
        if p.is_alive(): p.kill(); p.join(0.5)
        if p.is_alive(): raise RuntimeError("managed worker failed to terminate")
        return p.exitcode
    finally:
        active.receiver.close()
        if not p.is_alive(): p.close()

def run_local(project,cid,workers=1,retry=False):
    frozen=project.campaign(cid)
    validate_frozen(frozen)
    plan=frozen.plan
    budget=plan.budget
    if type(workers) is not int or not 1<=workers<=min(budget.max_workers,os.cpu_count() or 1,16):
        raise ValueError("worker count outside budget")
    ctx=mp.get_context("spawn")
    e=builtin_registry().validate(plan)
    raw=canonical(plan.model_dump(mode="json"))
    max_ipc=budget.result_bytes+4096
    active={}
    peak=0
    start=time.monotonic()
    stop_reason=None
    # Spawned children inherit thread limits before importing numeric libraries.
    names=("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS")
    old={k:os.environ.get(k) for k in names}
    with project.scheduler_lock():
        project.recover()
        eligible={"queued","interrupted"}
        if retry: eligible|={"failed","timed_out","cancelled"}
        waiting=deque(row for row in project.trials(cid) if row["state"] in eligible and (row["attempt"] or 0)<budget.max_attempts)
        try:
            for k in names: os.environ[k]="1"
            while waiting or active:
                commands=project.take_commands(cid)
                if "cancel" in commands: stop_reason="cancel"
                elif "pause" in commands and stop_reason is None: stop_reason="pause"
                if time.monotonic()-start>=budget.campaign_s and stop_reason!="cancel": stop_reason="budget"
                if stop_reason=="cancel":
                    project.cancel_pending(cid)
                while waiting and len(active)<workers and stop_reason is None:
                    row=waiting.popleft()
                    tid=row["id"]
                    lease=project.claim(tid,budget.max_attempts)
                    rx,tx=ctx.Pipe(duplex=False)
                    child=ctx.Process(target=_worker,args=(tx,raw,row["spec"],budget.result_bytes))
                    try:
                        child.start()
                    except Exception as exc:
                        rx.close();tx.close()
                        project.finish(tid,lease,"failed",diagnostic=f"spawn: {exc}")
                        continue
                    tx.close()
                    active[tid]=Active(tid,lease,child,rx,time.monotonic())
                    peak=max(peak,len(active))
                for tid,a in list(active.items()):
                    status=None;result=None;diagnostic=None
                    if a.receiver.poll():
                        try:
                            msg=loads(a.receiver.recv_bytes(maxlength=max_ipc))
                            if msg.get("status")=="succeeded":
                                result=measurement(e,msg["result"],budget.result_bytes);status="succeeded"
                            elif msg.get("status")=="failed": status="failed";diagnostic=msg.get("diagnostic")
                            else: raise ValueError("invalid worker status")
                        except (OSError,EOFError,ValueError,TypeError,KeyError) as exc:
                            status="failed";diagnostic=f"IPC: {exc}"
                    elif stop_reason=="cancel": status="cancelled";diagnostic="explicit cancellation"
                    elif stop_reason=="budget" or time.monotonic()-a.started>=budget.timeout_s:
                        status="timed_out";diagnostic="monotonic deadline exceeded"
                    elif not a.process.is_alive():
                        status="failed";diagnostic=f"worker exited without result: {a.process.exitcode}"
                    if status:
                        exitcode=_stop(a);del active[tid]
                        if status=="succeeded":
                            try:
                                project.finish(tid,a.lease,status,result,quota=budget.artifact_bytes)
                            except (OSError,ValueError) as exc:
                                project.finish(tid,a.lease,"failed",diagnostic=f"ingestion: {exc}")
                        else:
                            project.finish(tid,a.lease,status,diagnostic=f"{diagnostic}; exit={exitcode}")
                if stop_reason and not active: break
                if waiting or active: time.sleep(0.01)
        finally:
            for a in list(active.values()):
                try: _stop(a)
                finally: project.finish(a.trial,a.lease,"interrupted",diagnostic="supervisor stopped")
            for k,v in old.items():
                if v is None: os.environ.pop(k,None)
                else: os.environ[k]=v
    return {"status":project.status(cid),"peak_workers":peak,"elapsed_s":time.monotonic()-start,"stop_reason":stop_reason,"worker_thread_limit":1}

def pause(project,cid): return project.command(cid,"pause")
def cancel(project,cid): return project.command(cid,"cancel")
def resume(project,cid,workers=1): return run_local(project,cid,workers)
def retry(project,cid,workers=1): return run_local(project,cid,workers,retry=True)
