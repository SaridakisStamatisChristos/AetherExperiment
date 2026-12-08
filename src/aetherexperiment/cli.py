import argparse,json,sys
from pathlib import Path
from .doctor import doctor

def main(argv=None):
    p=argparse.ArgumentParser(prog="aetherexperiment")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("doctor"); sub.add_parser("evaluators")
    for name in ("validate","plan"):
        v=sub.add_parser(name); v.add_argument("plan",type=Path)
        if name=="plan": v.add_argument("--out",type=Path)
    v=sub.add_parser("init"); v.add_argument("project",type=Path)
    v=sub.add_parser("run"); v.add_argument("project",type=Path); v.add_argument("frozen",type=Path); v.add_argument("--workers",type=int,default=1)
    for name in ("pause","cancel","resume","retry","attempts"):
        v=sub.add_parser(name); v.add_argument("project",type=Path); v.add_argument("campaign")
        if name in ("resume","retry"): v.add_argument("--workers",type=int,default=1)
    for name in ("status","results"):
        v=sub.add_parser(name); v.add_argument("project",type=Path); v.add_argument("campaign")
    for name in ("analyze","effects","compare"):
        v=sub.add_parser(name); v.add_argument("project",type=Path); v.add_argument("campaign"); v.add_argument("--metric"); v.add_argument("--out",type=Path)
        if name=="compare": v.add_argument("baseline",type=int); v.add_argument("treatment",type=int); v.add_argument("--mode",choices=["descriptive","paired","welch"])
    for name in ("export","bundle"):
        v=sub.add_parser(name);v.add_argument("project",type=Path);v.add_argument("campaign");v.add_argument("destination",type=Path)
    v=sub.add_parser("verify");v.add_argument("bundle",type=Path)
    v=sub.add_parser("replay");v.add_argument("bundle",type=Path);v.add_argument("destination",type=Path);v.add_argument("--workers",type=int,default=1)
    v=sub.add_parser("import-observation");v.add_argument("project",type=Path);v.add_argument("source",type=Path)
    v=sub.add_parser("observations");v.add_argument("project",type=Path)
    v=sub.add_parser("input");v.add_argument("project",type=Path);v.add_argument("source",type=Path);v.add_argument("--unit",default="1")
    v=sub.add_parser("restore");v.add_argument("project",type=Path);v.add_argument("destination",type=Path)
    v=sub.add_parser("backup");v.add_argument("project",type=Path);v.add_argument("destination",type=Path)
    v=sub.add_parser("serve"); v.add_argument("project",type=Path); v.add_argument("--port",type=int,default=8765)
    try:
        a=p.parse_args(argv)
        if a.command=="serve":
            from .workbench import serve
            serve(a.project,a.port); return 0
        if a.command in ("verify","replay"):
            from .bundles import verify_bundle,replay_bundle
            out=verify_bundle(a.bundle) if a.command=="verify" else replay_bundle(a.bundle,a.destination,a.workers)
            print(json.dumps(out,sort_keys=True));return 3 if out.get("divergences") else 0
        if a.command=="restore":
            from .store import restore_project
            print(json.dumps({"restored":str(restore_project(a.project,a.destination))},sort_keys=True));return 0
        if a.command=="doctor":
            out=doctor(); print(json.dumps(out,sort_keys=True)); return 0 if out["ok"] else 2
        from .registry import builtin_registry
        from .contracts import ResearchPlan
        from .designs import materialize,FrozenCampaign
        from .store import Project
        from .scheduler import run_local,pause,cancel,resume,retry
        from .canonical import canonical
        from .analysis import analyze,compare,factorial_effects
        registry=builtin_registry()
        if a.command=="evaluators":
            out=[{"id":e.id,"version":e.version,"parameters":e.parameters,"metrics":[m.model_dump() for m in e.metrics],"stochastic":e.stochastic,"code_identity":e.code_identity} for e in registry.list()]
        elif a.command in ("validate","plan"):
            plan=ResearchPlan.from_json(a.plan.read_bytes()); registry.validate(plan)
            out=plan.model_dump(mode="json") if a.command=="validate" else materialize(plan).model_dump(mode="json")
            if a.command=="plan" and a.out: a.out.write_bytes(canonical(out))
        else:
            with Project(a.project) as project:
                if a.command=="init": out={"project":str(project.path)}
                elif a.command=="import-observation":
                    from .canonical import loads
                    with a.source.open("rb") as stream: raw=stream.read(65537)
                    if len(raw)>65536:raise ValueError("observation envelope too large")
                    out=project.import_observation(loads(raw))
                elif a.command=="observations":out=project.imported_observations()
                elif a.command=="input":
                    from .inputs import read_input
                    out=project.import_input(read_input(a.source),unit=a.unit).model_dump(mode="json")
                elif a.command=="backup": out={"backup":str(project.backup(a.destination))}
                elif a.command=="status": out=project.status(a.campaign)
                elif a.command=="results": out=project.results(a.campaign)
                elif a.command in ("analyze","effects","compare"):
                    if a.command=="analyze": out=analyze(project,a.campaign,a.metric)
                    elif a.command=="effects": out=factorial_effects(project,a.campaign,a.metric)
                    else: out=compare(project,a.campaign,a.baseline,a.treatment,a.metric,a.mode)
                    if a.out: a.out.write_bytes(canonical(out))
                elif a.command in ("export","bundle"):
                    from .exports import export_report
                    from .bundles import create_bundle
                    out=(export_report if a.command=="export" else create_bundle)(project,a.campaign,a.destination)
                elif a.command=="attempts": out=project.attempts(a.campaign)
                elif a.command in ("pause","cancel"): out={"command_id":(pause if a.command=="pause" else cancel)(project,a.campaign)}
                elif a.command in ("resume","retry"): out=(resume if a.command=="resume" else retry)(project,a.campaign,a.workers)
                else:
                    frozen=FrozenCampaign.from_json(a.frozen.read_bytes())
                    project.submit(frozen)
                    out=run_local(project,frozen.id,a.workers)
        print(json.dumps(out,sort_keys=True,allow_nan=False))
        return 4 if a.command in ("run","resume","retry") and not out["status"]["all_succeeded"] else 0
    except (ValueError,OSError,ArithmeticError) as exc:
        print(str(exc),file=sys.stderr); return 2
if __name__=="__main__": raise SystemExit(main())
