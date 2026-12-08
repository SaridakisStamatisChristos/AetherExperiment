"""Chart data derives from accepted logical trials, retaining failure gaps."""
from .analysis import analyze,factorial_effects
from .canonical import digest

def chart_data(project,cid,metric=None):
    f=project.campaign(cid); metric=metric or f.plan.primary_metric
    m=next((x for x in f.plan.metrics if x.id==metric),None)
    if m is None: raise ValueError("unknown metric")
    rows=sorted(project.results(cid),key=lambda r:r["spec"]["ordinal"])
    points=[{"id":r["id"],"ordinal":r["spec"]["ordinal"],"point":r["spec"]["point"],"replicate":r["spec"]["replicate"],"parameters":r["spec"]["parameters"],"coordinates":r["spec"]["coordinates"],"state":r["state"],"value":r["result"].get(metric) if r["result"] else None} for r in rows]
    a=analyze(project,cid,metric)
    out={"campaign":cid,"metric":metric,"unit":m.unit,"factors":[{"id":x.id,"unit":x.unit,"kind":x.kind} for x in f.plan.factors],"points":points,"convergence":a.get("convergence",[]),"interval":a["interval"],"interval_reason":a["interval_reason"]}
    if f.plan.design.method in ("factorial","block"): out["effects"]=factorial_effects(project,cid,metric)
    out["digest"]=digest("aetherexperiment/chart/v1",out)
    return out

def render_charts(data,destination):
    from pathlib import Path
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    dest=Path(destination);dest.mkdir(parents=True,exist_ok=True)
    fig=Figure(figsize=(8,4.5),layout="constrained");FigureCanvasAgg(fig)
    ax=fig.subplots()
    good=[p for p in data["points"] if p["value"] is not None]
    bad=[p for p in data["points"] if p["value"] is None]
    if good: ax.scatter([p["ordinal"] for p in good],[p["value"] for p in good],s=22,label="accepted observations")
    if bad: ax.scatter([p["ordinal"] for p in bad],[.04]*len(bad),transform=ax.get_xaxis_transform(),marker="x",c="red",label="missing/failed (not values)")
    ax.set_xlabel("Canonical trial ordinal");ax.set_ylabel(f'{data["metric"]} [{data["unit"]}]')
    ax.set_title("Logical trial response");ax.grid(alpha=.2)
    if good or bad: ax.legend()
    for ext in ("svg","png"): fig.savefig(dest/f"response.{ext}",dpi=140)
    if data.get("effects",{}).get("available"):
        fig=Figure(figsize=(7,4),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        eff=data["effects"]["effects"]
        ax.bar([" × ".join(x["factors"]) for x in eff],[x["effect"] for x in eff]);ax.axhline(0,color="black",linewidth=.8)
        ax.set_ylabel(f'Effect [{data["unit"]}]');ax.set_title("Complete balanced factorial effects")
        for ext in ("svg","png"): fig.savefig(dest/f"effects.{ext}",dpi=140)
    return sorted(p.name for p in dest.iterdir() if p.suffix in (".png",".svg"))
