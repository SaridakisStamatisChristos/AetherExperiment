"""Lossless typed exports and self-contained, escaped reports."""
import csv,html
from pathlib import Path
from .canonical import canonical
from .analysis import analyze
from .visualization import chart_data,render_charts
from .doctor import doctor

def _write(path,obj): path.write_bytes(canonical(obj))

def export_report(project,cid,destination):
    with project.scheduler_lock():
        return _export_report(project,cid,destination)

def _export_report(project,cid,destination):
    dest=Path(destination)
    dest.mkdir(parents=True,exist_ok=False)
    frozen=project.campaign(cid)
    rows=project.results(cid);analysis=analyze(project,cid);chart=chart_data(project,cid)
    _write(dest/"frozen.json",frozen.model_dump(mode="json"))
    _write(dest/"results.json",rows);_write(dest/"analysis.json",analysis);_write(dest/"analysis-history.json",project.analysis_history(cid));_write(dest/"chart.json",chart);_write(dest/"environment.json",doctor())
    attempts=[]
    for offset in range(0,project.status(cid)["attempts"],1000): attempts.extend(project.attempts(cid,1000,offset))
    _write(dest/"attempts.json",attempts)
    factors=frozen.plan.factors;metrics=frozen.plan.metrics
    headers=["trial_id","state","attempt"]+[f"factor:{x.id}" for x in factors]+[f"metric:{x.id}" for x in metrics]
    schema={"version":1,"encoding":"Each CSV cell is canonical JSON; null means missing","columns":headers,"factors":[x.model_dump(mode="json") for x in factors],"metrics":[x.model_dump(mode="json") for x in metrics]}
    _write(dest/"schema.json",schema)
    def display(v):
        if v is None:return ""
        if isinstance(v,str) and (v.lstrip().startswith(("=","+","-","@")) or v.startswith(("\t","\r","\n"))):return "'"+v
        return str(v)
    with (dest/"typed.csv").open("w",encoding="utf-8",newline="") as f,(dest/"display.csv").open("w",encoding="utf-8",newline="") as g:
        w=csv.writer(f);d=csv.writer(g);w.writerow(headers);d.writerow(headers)
        for row in rows:
            vals=[row["id"],row["state"],row["attempt"],*row["spec"]["parameters"],*[row["result"].get(m.id) if row["result"] else None for m in metrics]]
            w.writerow([canonical(v).decode() for v in vals]);d.writerow([display(v) for v in vals])
    with (dest/"chart.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(["trial_id","ordinal","state","value_json"])
        for p in chart["points"]:w.writerow([p["id"],p["ordinal"],p["state"],canonical(p["value"]).decode()])
    _write(dest/"chart-series.json",{k:v for k,v in chart.items() if k not in ("points",)})
    pictures=render_charts(chart,dest)
    import base64
    imgs="".join('<figure><img alt="'+html.escape(p,quote=True)+'" src="data:image/png;base64,'+base64.b64encode((dest/p).read_bytes()).decode()+'"></figure>' for p in pictures if p.endswith(".png"))
    def section(title,obj):return "<h2>"+html.escape(title)+"</h2><pre>"+html.escape(canonical(obj).decode())+"</pre>"
    body="<!doctype html><html lang='en'><meta charset='utf-8'><title>AetherExperiment report</title><style>body{font:16px system-ui;max-width:1100px;margin:2em auto;padding:1em}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eef3f8;padding:1em}img{max-width:100%}</style><h1>"+html.escape(frozen.plan.question)+"</h1><p>Campaign "+html.escape(cid)+"</p>"+imgs+section("Analysis and limitations",analysis)+section("Plan and methods",frozen.plan.model_dump(mode="json"))+section("Status",project.status(cid))+section("Environment",doctor())+section("Attempt ledger",attempts)+"</html>"
    (dest/"report.html").write_text(body,encoding="utf-8")
    import hashlib
    inventory={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.iterdir()) if p.is_file()}
    _write(dest/"report-manifest.json",{"version":1,"campaign":cid,"chart_digest":chart["digest"],"files":inventory})
    return {"destination":str(dest),"campaign":cid,"files":sorted(p.name for p in dest.iterdir()),"chart_digest":chart["digest"]}
