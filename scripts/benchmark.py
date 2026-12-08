"""Small reproducible benchmark; raw samples, no performance assertions."""
import os,platform,sys,time,json,hashlib,statistics,tempfile,tracemalloc
from pathlib import Path
from importlib.resources import files
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential,run_local
from aetherexperiment.analysis import analyze,moments
from aetherexperiment.visualization import chart_data,render_charts
from aetherexperiment.exports import export_report
from aetherexperiment.bundles import create_bundle,verify_bundle
from aetherexperiment.canonical import canonical
from aetherexperiment.doctor import doctor
def sha(x):return hashlib.sha256(canonical(x)).hexdigest()
def gallery(i):return json.loads(files("aetherexperiment").joinpath("gallery",f"{i:02}.json").read_text())["plan"]
def main(destination):
    out=Path(destination);out.mkdir(parents=True,exist_ok=True)
    records=[]
    def measure(name,fn):
        t=time.perf_counter();cpu=time.process_time();tracemalloc.start()
        try:value=fn();peak=tracemalloc.get_traced_memory()[1]
        finally:tracemalloc.stop()
        records.append({"workload":name,"wall_s":time.perf_counter()-t,"parent_cpu_s":time.process_time()-cpu,"python_peak_bytes":peak,"result":value})
        return value
    with tempfile.TemporaryDirectory() as root:
        for i in range(3):
            plan=gallery(1);plan["factors"][0]["levels"]=list(range(10000))
            measure("freeze_10000_grid",lambda:materialize(ResearchPlan.from_json(canonical(plan))).design_digest)
            measure("moments_10000",lambda:sha(moments([float(x) for x in range(10000)])))
            plan=gallery(7);plan["design"]["size"]=1000
            f=materialize(ResearchPlan.from_json(canonical(plan)))
            with Project(Path(root)/f"serial{i}") as p:
                p.submit(f)
                def serial():
                    rows=run_sequential(p,f.id)
                    return {"hash":sha([r["result"] for r in rows]),"counts":p.status(f.id)["counts"]}
                measure("seeded_design_1000_sequential_and_publish",serial)
                measure("analyze_1000",lambda:sha(analyze(p,f.id)))
                measure("report_1000",lambda:export_report(p,f.id,Path(root)/f"report{i}")["chart_digest"])
                measure("bundle_1000",lambda:verify_bundle(create_bundle(p,f.id,Path(root)/f"bundle{i}.zip")["bundle"])["verified"])
            plan=gallery(7);plan["design"]["size"]=8
            f=materialize(ResearchPlan.from_json(canonical(plan)))
            hashes=[]
            for workers in (1,2):
                with Project(Path(root)/f"proc{i}-{workers}") as p:
                    p.submit(f)
                    def parallel():
                        run_local(p,f.id,workers=workers)
                        rows=p.results(f.id);a=p.attempts(f.id)
                        return {"hash":sha([r["result"] for r in rows]),"counts":p.status(f.id)["counts"],"attempt_metadata":[x["metadata"] for x in a]}
                    result=measure(f"spawn_8_workers_{workers}",parallel);hashes.append(result["hash"])
            assert hashes[0]==hashes[1]
        f=materialize(ResearchPlan.from_json(canonical(gallery(7))))
        with Project(Path(root)/"figures") as p:
            p.submit(f);run_sequential(p,f.id)
            data=chart_data(p,f.id)
            (out/"scientific-data.json").write_bytes(canonical(data))
            render_charts(data,out)
    summary={}
    for name in sorted({r["workload"] for r in records}):
        values=[r["wall_s"] for r in records if r["workload"]==name]
        summary[name]={"median_wall_s":statistics.median(values),"range_wall_s":[min(values),max(values)],"repeats":len(values)}
    (out/"benchmark.json").write_text(json.dumps({"source_sha":os.environ.get("GITHUB_SHA"),"environment":doctor(),"platform":platform.platform(),"cpu":platform.processor(),"logical_cpus":os.cpu_count(),"memory_method":"tracemalloc parent Python allocations only; not native RSS or child memory","seed":42,"raw":records,"summary":summary},indent=2),encoding="utf-8")
if __name__=="__main__":main(sys.argv[1])
