import argparse,json,sys
from pathlib import Path
from .doctor import doctor

def main(argv=None):
    p=argparse.ArgumentParser(prog="aetherexperiment")
    sub=p.add_subparsers(dest="command",required=True)
    sub.add_parser("doctor")
    sub.add_parser("evaluators")
    v=sub.add_parser("validate"); v.add_argument("plan",type=Path)
    try:
        a=p.parse_args(argv)
        if a.command=="doctor":
            out=doctor()
            print(json.dumps(out,sort_keys=True))
            return 0 if out["ok"] else 2
        from .registry import builtin_registry
        registry=builtin_registry()
        if a.command=="evaluators":
            out=[{"id":e.id,"version":e.version,"parameters":e.parameters,"metrics":[m.model_dump() for m in e.metrics],"stochastic":e.stochastic,"code_identity":e.code_identity} for e in registry.list()]
        else:
            from .contracts import ResearchPlan
            plan=ResearchPlan.from_json(a.plan.read_bytes())
            registry.validate(plan)
            out=plan.model_dump(mode="json")
        print(json.dumps(out,sort_keys=True,allow_nan=False))
        return 0
    except (ValueError,OSError) as exc:
        print(str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
