from .designs import materialize,validate_frozen,design_summary
from .registry import builtin_registry,measurement
from .seeds import generator
from .store import Project,restore_project

def list_evaluators(): return builtin_registry().list()
def validate_plan(plan,registry=None):
    return (registry or builtin_registry()).validate(plan)
def open_project(path): return Project(path)
def submit(project,frozen,registry=None): return project.submit(frozen,registry)
def run_sequential(project,cid,registry=None,retry=False):
    registry=registry or builtin_registry()
    frozen=project.campaign(cid)
    validate_frozen(frozen,registry)
    e=registry.validate(frozen.plan)
    inputs=project.input_payload(frozen)
    with project.scheduler_lock():
        project.recover()
        for row in project.trials(cid):
            if row["state"] not in ({"queued","interrupted","failed","timed_out","cancelled"} if retry else {"queued","interrupted"}):
                continue
            if (row["attempt"] or 0)>=frozen.plan.budget.max_attempts: continue
            t=row["spec"]
            lease=project.claim(row["id"],frozen.plan.budget.max_attempts)
            try:
                params={f.id:v for f,v in zip(frozen.plan.factors,t["parameters"])}
                if e.id=="diagnostic" and params.get("action")=="exit":
                    raise RuntimeError("exit diagnostic requires isolated process execution")
                rng=generator(t["stream"])
                out=measurement(e,e.function(params,rng,inputs) if e.inputs else e.function(params,rng),frozen.plan.budget.result_bytes)
            except Exception as exc:
                project.finish(row["id"],lease,"failed",diagnostic=f"{type(exc).__name__}: {exc}")
            else:
                project.finish(row["id"],lease,"succeeded",out,quota=frozen.plan.budget.artifact_bytes,registry=registry)
    return project.results(cid)

from .scheduler import run_local,pause,cancel,resume,retry

from .analysis import analyze,compare,factorial_effects

from .bundles import create_bundle,verify_bundle,replay_bundle
from .exports import export_report

from .sensitivity import local_response,compare_campaigns

from .analysis import record_analysis


def get_trials(project,campaign_id,limit=100,offset=0,state=None):
    """Read a bounded logical-trial page, never count attempts as samples."""
    return project.trial_page(campaign_id,limit,offset,state)
