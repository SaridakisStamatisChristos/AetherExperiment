"""Spawn supervisor with bounded atomic worker envelopes, not blocking pipe reads."""
import os,time,multiprocessing as mp,tempfile,io,contextlib,threading,math
from pathlib import Path
from collections import deque
from dataclasses import dataclass
from .canonical import canonical,loads
from .designs import validate_frozen
from .registry import builtin_registry,measurement
from .seeds import generator

class BoundedLog(io.TextIOBase):
    def __init__(self,limit=2048):
        self.limit=limit;self.parts=[];self.count=0;self.truncated=False
    def write(self,s):
        avail=max(0,self.limit-self.count)
        self.parts.append(s[:avail]) if avail else None
        self.count+=min(avail,len(s))
        if len(s)>avail: self.truncated=True
        return len(s)
    def value(self): return "".join(self.parts)

def _worker(path,plan_raw,trial,limit,cancel,input_payload,trusted_evaluator=None):
    started=time.process_time()
    parent=mp.parent_process()
    if parent is not None:
        def watch_parent():
            # A hard-killed supervisor cannot execute its cleanup. Do not rely on saved PIDs.
            while True:
                try:
                    if not parent.is_alive():os._exit(74)
                except (OSError,ValueError):os._exit(74)
                time.sleep(.05)
        threading.Thread(target=watch_parent,daemon=True).start()
    log=BoundedLog()
    try:
        from .contracts import ResearchPlan
        plan=ResearchPlan.from_json(plan_raw)
        if trusted_evaluator is None:
            registry=builtin_registry()
        else:
            from .registry import Registry
            registry=Registry();registry.register(trusted_evaluator)
        e=registry.validate(plan)
        params={f.id:v for f,v in zip(plan.factors,trial["parameters"])}
        rng=generator(trial["stream"])
        with contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            value=e.function(params,rng,cancel) if e.id=="diagnostic" else e.function(params,rng,input_payload) if e.inputs else e.function(params,rng)
        result=measurement(e,value,limit)
        msg={"status":"succeeded","result":result}
    except Exception as exc:
        msg={"status":"cancelled" if isinstance(exc,InterruptedError) and cancel.is_set() else "failed","diagnostic":f"{type(exc).__name__}: {exc}"[:2048]}
    msg.update({"finished_monotonic":time.monotonic(),"pid":os.getpid(),"cpu_s":time.process_time()-started,"log":log.value(),"log_truncated":log.truncated})
    raw=canonical(msg)
    if len(raw)>limit+16384:
        raw=canonical({"status":"failed","diagnostic":"oversized worker envelope","pid":os.getpid(),"finished_monotonic":time.monotonic(),"cpu_s":time.process_time()-started,"log":"","log_truncated":True})
    final=Path(path);stage=final.with_suffix(".tmp")
    with stage.open("xb") as f: f.write(raw);f.flush()
    os.replace(stage,final)

def decode_envelope(payload,limit,pid):
    if len(payload)>limit+16384:raise ValueError("worker envelope oversized")
    msg=loads(payload)
    if type(msg) is not dict or msg.get("status") not in ("succeeded","failed","cancelled"):
        raise ValueError("invalid worker envelope")
    status=msg["status"]
    allowed={"status","pid","finished_monotonic","cpu_s","log","log_truncated","result" if status=="succeeded" else "diagnostic"}
    if set(msg)!=allowed or type(msg["pid"]) is not int or msg["pid"]!=pid:
        raise ValueError("invalid worker identity or envelope fields")
    if any(type(msg[k]) not in (int,float) or not math.isfinite(msg[k]) or msg[k]<0 for k in ("finished_monotonic","cpu_s")):
        raise ValueError("invalid worker timing")
    if type(msg["log"]) is not str or len(msg["log"])>2048 or type(msg["log_truncated"]) is not bool:
        raise ValueError("invalid worker log")
    if status!="succeeded" and (type(msg["diagnostic"]) is not str or len(msg["diagnostic"])>2048):
        raise ValueError("invalid worker diagnostic")
    return msg

@dataclass
class Active:
    trial:str
    lease:str
    process:object
    output:Path
    cancel:object
    started:float

def _stop(active,request=False):
    p=active.process
    try:
        if request: active.cancel.set()
        p.join(0.1)
        if p.is_alive(): p.terminate();p.join(0.5)
        if p.is_alive(): p.kill();p.join(0.5)
        if p.is_alive(): raise RuntimeError("managed worker failed to terminate")
        return p.exitcode
    finally:
        if not p.is_alive(): p.close()

def run_local(project,cid,workers=1,retry=False,registry=None):
    frozen=project.campaign(cid);validate_frozen(frozen,registry)
    plan=frozen.plan;budget=plan.budget
    input_payload=project.input_payload(frozen)
    if type(workers) is not int or not 1<=workers<=min(budget.max_workers,os.cpu_count() or 1,16):
        raise ValueError("worker count outside budget")
    ctx=mp.get_context("spawn")
    active_registry=registry or builtin_registry()
    e=active_registry.validate(plan)
    trusted_evaluator=None
    if registry is not None:
        from .trusted import validate_spawn_evaluator
        validate_spawn_evaluator(e)
        trusted_evaluator=e
    raw=canonical(plan.model_dump(mode="json"))
    max_ipc=budget.result_bytes+16384
    streams={t.id:t.stream for t in frozen.trials}
    active={};peak=0;peak_waiting=0;start=time.monotonic();stop_reason=None
    names=("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS")
    old={k:os.environ.get(k) for k in names}
    with project.scheduler_lock(),tempfile.TemporaryDirectory(prefix="worker-stage-",dir=project.path) as stage:
        project.recover()
        eligible={"queued","interrupted"}
        if retry: eligible|={"failed","timed_out","cancelled"}
        waiting=deque(row for row in project.trials(cid) if row["state"] in eligible and (row["attempt"] or 0)<budget.max_attempts)
        peak_waiting=len(waiting)
        try:
            for k in names: os.environ[k]="1"
            from .doctor import doctor
            environment=doctor()
            while waiting or active:
                commands=project.take_commands(cid)
                if "cancel" in commands: stop_reason="cancel"
                elif "pause" in commands and stop_reason is None: stop_reason="pause"
                if time.monotonic()-start>=budget.campaign_s and stop_reason!="cancel": stop_reason="budget"
                if stop_reason=="cancel": project.cancel_pending(cid)
                while waiting and len(active)<workers and stop_reason is None:
                    if time.monotonic()-start>=budget.campaign_s:
                        stop_reason="budget";break
                    row=waiting.popleft();tid=row["id"];lease=project.claim(tid,budget.max_attempts)
                    output=Path(stage)/(lease+".json");event=ctx.Event()
                    child=ctx.Process(target=_worker,args=(str(output),raw,row["spec"],budget.result_bytes,event,input_payload,trusted_evaluator),daemon=True)
                    began=time.monotonic()
                    try: child.start()
                    except Exception as exc:
                        project.finish(tid,lease,"failed",diagnostic=f"spawn: {exc}");continue
                    active[tid]=Active(tid,lease,child,output,event,began)
                    project.note_dispatch(tid,lease,{"pid":child.pid,"stream":streams[tid],"evaluator_code":frozen.evaluator_code,"environment":environment,"started_monotonic":began})
                    peak=max(peak,len(active))
                for tid,a in list(active.items()):
                    status=None;result=None;diagnostic=None;meta={}
                    if a.output.is_file():
                        try:
                            with a.output.open("rb") as f: payload=f.read(max_ipc+1)
                            msg=decode_envelope(payload,budget.result_bytes,a.process.pid)
                            if msg.get("status")=="succeeded":
                                result=measurement(e,msg["result"],budget.result_bytes);status="succeeded"
                            elif msg.get("status") in ("failed","cancelled"):
                                status=msg["status"];diagnostic=msg.get("diagnostic")
                            else: raise ValueError("invalid worker status")
                            meta={k:msg.get(k) for k in ("pid","cpu_s","log","log_truncated")}
                            if msg.get("finished_monotonic",a.started)>min(a.started+budget.timeout_s,start+budget.campaign_s):
                                status="timed_out";result=None;diagnostic="late worker envelope after deadline";meta["late_envelope"]=True
                        except (OSError,ValueError,TypeError,KeyError) as exc:
                            status="failed";diagnostic=f"worker envelope: {exc}"
                    elif stop_reason=="cancel": status="cancelled";diagnostic="explicit cancellation"
                    elif stop_reason=="budget" or time.monotonic()-a.started>=budget.timeout_s:
                        status="timed_out";diagnostic="monotonic deadline exceeded"
                    elif not a.process.is_alive():
                        status="failed";diagnostic=f"worker exited without result: {a.process.exitcode}"
                    if status:
                        pid=a.process.pid
                        exitcode=_stop(a,request=status in ("cancelled","timed_out"))
                        del active[tid]
                        meta.update({"pid":pid,"exitcode":exitcode,"elapsed_s":time.monotonic()-a.started,"worker_thread_limit":1,"evaluator_code":frozen.evaluator_code,"stream":streams[tid],"environment":environment})
                        if status!="succeeded" and a.output.exists(): meta["late_envelope"]=True
                        if status=="succeeded":
                            try: project.finish(tid,a.lease,status,result,quota=budget.artifact_bytes,metadata=meta,registry=active_registry)
                            except (OSError,ValueError) as exc: project.finish(tid,a.lease,"failed",diagnostic=f"ingestion: {exc}",metadata=meta)
                        else: project.finish(tid,a.lease,status,diagnostic=diagnostic,metadata=meta)
                        a.output.unlink(missing_ok=True)
                if stop_reason and not active: break
                if waiting or active: time.sleep(0.01)
        finally:
            cleanup_errors=[]
            for a in list(active.values()):
                try:_stop(a,request=True)
                except Exception as exc:cleanup_errors.append(str(exc))
                try:project.finish(a.trial,a.lease,"interrupted",diagnostic="supervisor stopped")
                except Exception as exc:cleanup_errors.append(str(exc))
            for k,v in old.items():
                if v is None: os.environ.pop(k,None)
                else: os.environ[k]=v
            if cleanup_errors:raise RuntimeError("scheduler cleanup: "+"; ".join(cleanup_errors))
    return {"status":project.status(cid),"peak_workers":peak,"peak_waiting":peak_waiting,"elapsed_s":time.monotonic()-start,"stop_reason":stop_reason,"worker_thread_limit":1}

def pause(project,cid): return project.command(cid,"pause")
def cancel(project,cid): return project.command(cid,"cancel")
def resume(project,cid,workers=1): return run_local(project,cid,workers)
def retry(project,cid,workers=1): return run_local(project,cid,workers,retry=True)
