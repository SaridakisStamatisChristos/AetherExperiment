"""Chart data derives from accepted logical trials, retaining failure gaps."""
from .analysis import analyze,factorial_effects,compare,moments
from collections import defaultdict
from .canonical import digest

def chart_data(project,cid,metric=None):
    f=project.campaign(cid); metric=metric or f.plan.primary_metric
    m=next((x for x in f.plan.metrics if x.id==metric),None)
    if m is None: raise ValueError("unknown metric")
    rows=sorted(project.results(cid),key=lambda r:r["spec"]["ordinal"])
    points=[{"id":r["id"],"ordinal":r["spec"]["ordinal"],"point":r["spec"]["point"],"replicate":r["spec"]["replicate"],"parameters":r["spec"]["parameters"],"coordinates":r["spec"]["coordinates"],"state":r["state"],"value":r["result"].get(metric) if r["result"] else None} for r in rows]
    a=analyze(project,cid,metric)
    out={"campaign":cid,"metric":metric,"unit":m.unit,"factors":[{"id":x.id,"unit":x.unit,"kind":x.kind} for x in f.plan.factors],"points":points,"convergence":a.get("convergence",[]),"interval":a["interval"],"interval_reason":a["interval_reason"],"interval_unit":a.get("interval_unit"),"estimand_summary":a.get("estimand_summary"),"sample_type":f.plan.design.method}
    if f.plan.design.method in ("factorial","block"): out["effects"]=factorial_effects(project,cid,metric)
    if f.plan.design.method in ("grid","factorial") and len(f.plan.factors)==2 and all(x.kind in ("integer","float") and x.levels for x in f.plan.factors):
        xs,ys=(sorted(x.levels) for x in f.plan.factors)
        cells=defaultdict(list)
        for p in points:cells[tuple(p["parameters"])].append(p)
        values=[];counts=[];mask=[]
        for y in ys:
            vr=[];cr=[];mr=[]
            for x in xs:
                group=cells.get((x,y),[])
                good=[p["value"] for p in group if p["value"] is not None]
                complete=len(group)==f.plan.design.replicates and len(good)==len(group)
                vr.append(moments(good)["mean"] if complete else None)
                cr.append({"planned":len(group),"accepted":len(good)})
                mr.append(not complete)
            values.append(vr);counts.append(cr);mask.append(mr)
        finite=[v for row in values for v in row if v is not None]
        out["surface"]={"x":xs,"y":ys,"values":values,"mask":mask,"counts":counts,"orientation":"rows=y, columns=x; ascending factor levels","color_scale":[min(finite),max(finite)] if finite else None}
    out["contrasts"]=[]
    if f.plan.analysis_family in ("paired","welch"):
        for baseline,treatment in f.plan.contrast_points:
            try:result=compare(project,cid,baseline,treatment,metric,f.plan.analysis_family)
            except ValueError as exc:result={"interval":None,"delta":None,"interval_reason":str(exc)}
            out["contrasts"].append({"baseline":baseline,"treatment":treatment,**result})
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
    if good:
        fig=Figure(figsize=(7,4),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        ax.hist([p["value"] for p in good],bins="auto",color="#137e93")
        ax.set_xlabel(f'{data["metric"]} [{data["unit"]}]');ax.set_ylabel("Accepted logical trials")
        ax.set_title(f"Response distribution · {len(bad)} missing / failed")
        for ext in ("svg","png"): fig.savefig(dest/f"distribution.{ext}",dpi=140)
    if data["convergence"]:
        fig=Figure(figsize=(7,4),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        points=data["convergence"]
        ax.plot([p["n"] for p in points],[p["mean"] if p["mean"] is not None else float("nan") for p in points],marker="o")
        ax.set_xlabel("Planned prefix length");ax.set_ylabel(f'{data["metric"]} [{data["unit"]}]')
        ax.set_title("Descriptive convergence (not an IID confidence band)")
        for ext in ("svg","png"): fig.savefig(dest/f"convergence.{ext}",dpi=140)
    if len(data["factors"])>=2 and all(f["kind"] in ("float","integer") for f in data["factors"][:2]):
        fig=Figure(figsize=(7,5),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        if good:
            dots=ax.scatter([p["parameters"][0] for p in good],[p["parameters"][1] for p in good],c=[p["value"] for p in good],cmap="viridis")
            fig.colorbar(dots,ax=ax,label=f'{data["metric"]} [{data["unit"]}]')
        if bad: ax.scatter([p["parameters"][0] for p in bad],[p["parameters"][1] for p in bad],marker="x",c="red")
        ax.set_xlabel(f'{data["factors"][0]["id"]} [{data["factors"][0]["unit"]}]')
        ax.set_ylabel(f'{data["factors"][1]["id"]} [{data["factors"][1]["unit"]}]')
        ax.set_title("Sampled parameter response · no interpolation")
        for ext in ("svg","png"): fig.savefig(dest/f"design.{ext}",dpi=140)
    if good and len(data["factors"])==1 and data["factors"][0]["kind"] in ("integer","float"):
        fig=Figure(figsize=(7,4),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        ax.scatter([p["parameters"][0] for p in good],[p["value"] for p in good],s=22)
        if bad:ax.scatter([p["parameters"][0] for p in bad],[.04]*len(bad),transform=ax.get_xaxis_transform(),marker="x",c="red")
        ax.set_xlabel(data["factors"][0]["id"]+" ["+data["factors"][0]["unit"]+"]")
        ax.set_ylabel(data["metric"]+" ["+data["unit"]+"]");ax.set_title("Response by admitted factor level · no interpolation")
        for ext in ("svg","png"):fig.savefig(dest/f"factor-response.{ext}",dpi=140)
    if data["sample_type"] in ("lhs","sobol") and data["points"] and len(data["points"][0]["coordinates"])>=2:
        fig=Figure(figsize=(5,5),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        for rep in sorted({p["replicate"] for p in data["points"]}):
            pts=[p for p in data["points"] if p["replicate"]==rep]
            ax.scatter([p["coordinates"][0] for p in pts],[p["coordinates"][1] for p in pts],s=18,label=f"replicate {rep}")
        ax.set(xlim=(0,1),ylim=(0,1),xlabel="Unit coordinate 1",ylabel="Unit coordinate 2",title="Frozen sampler coordinates")
        if len({p["replicate"] for p in data["points"]})<=8:ax.legend()
        for ext in ("svg","png"):fig.savefig(dest/f"strata.{ext}",dpi=140)
    if data["interval"] is not None and data["estimand_summary"] is not None:
        fig=Figure(figsize=(7,3),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        lo,hi=data["interval"];m=data["estimand_summary"]["mean"]
        ax.errorbar([m],[0],xerr=[[m-lo],[hi-m]],fmt="o",capsize=6)
        ax.set_xlabel(data["metric"]+" ["+data["unit"]+"]");ax.set_yticks([])
        ax.set_title("Student interval · "+str(data["interval_unit"]))
        for ext in ("svg","png"):fig.savefig(dest/f"interval.{ext}",dpi=140)
    if data.get("effects",{}).get("available"):
        fig=Figure(figsize=(7,4),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        eff=data["effects"]["effects"]
        ax.bar([" × ".join(x["factors"]) for x in eff],[x["effect"] for x in eff]);ax.axhline(0,color="black",linewidth=.8)
        ax.set_ylabel(f'Effect [{data["unit"]}]');ax.set_title("Complete balanced factorial effects")
        for ext in ("svg","png"): fig.savefig(dest/f"effects.{ext}",dpi=140)
    surface=data.get("surface")
    if surface:
        import numpy as np
        fig=Figure(figsize=(7,5),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        raw=np.array([[float("nan") if v is None else v for v in row] for row in surface["values"]],dtype=float)
        masked=np.ma.array(raw,mask=surface["mask"])
        limits=surface["color_scale"]
        kwargs={"vmin":limits[0],"vmax":limits[1]} if limits is not None else {}
        image=ax.imshow(masked,origin="lower",aspect="auto",interpolation="none",cmap="viridis",**kwargs)
        ax.set_xticks(range(len(surface["x"])),labels=[str(v) for v in surface["x"]])
        ax.set_yticks(range(len(surface["y"])),labels=[str(v) for v in surface["y"]])
        for iy,row in enumerate(surface["mask"]):
            for ix,missing in enumerate(row):
                if missing:ax.text(ix,iy,"×",ha="center",va="center",color="red")
        ax.set_xlabel(data["factors"][0]["id"]+" ["+data["factors"][0]["unit"]+"]")
        ax.set_ylabel(data["factors"][1]["id"]+" ["+data["factors"][1]["unit"]+"]")
        fig.colorbar(image,ax=ax,label=data["metric"]+" ["+data["unit"]+"]")
        ax.set_title("Grid response surface · masked incomplete cells")
        for ext in ("svg","png"):fig.savefig(dest/f"surface.{ext}",dpi=140)
    if data.get("contrasts"):
        fig=Figure(figsize=(7,4),layout="constrained");FigureCanvasAgg(fig);ax=fig.subplots()
        for i,c in enumerate(data["contrasts"]):
            if c["delta"] is None:continue
            if c["interval"] is None:ax.plot(c["delta"],i,"x",label="descriptive / withheld" if i==0 else None)
            else:
                lo,hi=c["interval"];ax.plot([lo,hi],[i,i],"-");ax.plot(c["delta"],i,"o")
        ax.set_yticks(range(len(data["contrasts"])),labels=[f'{c["baseline"]} → {c["treatment"]}' for c in data["contrasts"]])
        ax.set_xlabel(data["metric"]+" difference ["+data["unit"]+"]")
        ax.set_title("Declared contrasts · interval only when eligible")
        for ext in ("svg","png"):fig.savefig(dest/f"contrasts.{ext}",dpi=140)
    return sorted(p.name for p in dest.iterdir() if p.suffix in (".png",".svg"))
