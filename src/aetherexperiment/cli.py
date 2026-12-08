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
    v=sub.add_parser("run"); v.add_argument("project",type=Path); v.add_argument("frozen",type=Path)
    v=sub.add_parser("status"); v.add_argument("project",type=Path); v.add_argument("campaign")
    try:
        a=p.parse_args(argv)
        if a.command=="doctor":
            out=doctor(); print(json.dumps(out,sort_keys=True)); return 0 if out["ok"] else 2
        from .registry import builtin_registry
        from .contracts import ResearchPlan
        from .designs import materialize,FrozenCampaign
        from .store import Project
        from .engine import run_sequential
        from .canonical import canonical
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
                elif a.command=="status": out=project.results(a.campaign)
                else:
                    frozen=FrozenCampaign.from_json(a.frozen.read_bytes())
                    project.submit(frozen)
                    out={"campaign":frozen.id,"trials":run_sequential(project,frozen.id)}
        print(json.dumps(out,sort_keys=True,allow_nan=False))
        return 0
    except (ValueError,OSError) as exc:
        print(str(exc),file=sys.stderr); return 2
if __name__=="__main__": raise SystemExit(main())
