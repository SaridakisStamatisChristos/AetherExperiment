"""Local-only HTTP workbench. No remote assets, imports or arbitrary executable inputs."""
import json,secrets,threading,html,sqlite3
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from importlib.resources import files
from .canonical import canonical,loads
from .contracts import ResearchPlan
from .designs import materialize,design_summary
from .registry import builtin_registry
from .store import Project
from .scheduler import run_local
from .analysis import analyze,compare
from .visualization import chart_data

class Workbench(ThreadingHTTPServer):
    daemon_threads=True
    def __init__(self,path,port=8765):
        self.project_path=Path(path).resolve()
        with Project(self.project_path): pass
        self.token=secrets.token_urlsafe(32)
        self.guard=threading.Lock()
        self.active=None;self.last_error=None;self.phase="idle";self.configured_workers=0;self.last_report=None;self.execution_thread=None
        super().__init__(("127.0.0.1",port),Handler)
        self.host=f"127.0.0.1:{self.server_port}"
        self.origin=f"http://{self.host}"
    def start_run(self,cid,workers,retry=False):
        with self.guard:
            if self.active is not None: raise ValueError("another campaign is running")
            self.active=cid;self.last_error=None;self.phase="running";self.configured_workers=workers;self.last_report=None
            def work():
                report=None;failure=None
                try:
                    with Project(self.project_path) as p: report=run_local(p,cid,workers,retry)
                except Exception as e:
                    failure=f"{type(e).__name__}: {e}"
                finally:
                    with self.guard:
                        self.last_error=failure;self.last_report=report;self.active=None;self.phase="idle";self.configured_workers=0
            try:
                self.execution_thread=threading.Thread(target=work,daemon=False)
                self.execution_thread.start()
            except BaseException:
                self.active=None;self.phase="idle";self.configured_workers=0;raise
    def execution(self):
        with self.guard:
            return {"active":self.active,"phase":self.phase,"error":self.last_error,"configured_workers":self.configured_workers,"last_report":self.last_report}
    def request_control(self,cid,command):
        with self.guard:
            if self.active!=cid:raise ValueError("campaign is not running")
            with Project(self.project_path) as p:
                value=p.command(cid,command)
            self.phase="cancelling" if command=="cancel" else "pausing"
            return value

class Handler(BaseHTTPRequestHandler):
    server_version="AetherExperiment"
    def log_message(self,*args): pass
    def send(self,status,data,mime="application/json; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Content-Security-Policy","default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers();self.wfile.write(data)
    def reply(self,obj,status=200): self.send(status,canonical(obj))
    def authorized(self,mutating=False):
        if self.headers.get("Host")!=self.server.host: return False
        if self.headers.get("Sec-Fetch-Site") not in (None,"same-origin","none"): return False
        if mutating and self.headers.get("Origin")!=self.server.origin: return False
        return secrets.compare_digest(self.headers.get("X-Aether-Token",""),self.server.token)
    def do_GET(self):
        try:
            if self.headers.get("Host")!=self.server.host: return self.reply({"error":"invalid host"},403)
            url=urlsplit(self.path);q=parse_qs(url.query);path=url.path
            if path in ("/","/app.js","/style.css"):
                name={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[path]
                data=files("aetherexperiment").joinpath("static",name).read_text(encoding="utf-8")
                if path=="/": data=data.replace("__TOKEN__",html.escape(self.server.token,quote=True))
                return self.send(200,data.encode(),{"/":"text/html; charset=utf-8","/app.js":"text/javascript; charset=utf-8","/style.css":"text/css; charset=utf-8"}[path])
            if not self.authorized(): return self.reply({"error":"invalid session"},403)
            def val(k,default=None): return q.get(k,[default])[0]
            if path=="/api/evaluators":
                return self.reply([{"id":e.id,"version":e.version,"parameters":e.parameters,"metrics":[m.model_dump(mode="json") for m in e.metrics],"stochastic":e.stochastic} for e in builtin_registry().list()])
            if path=="/api/gallery":
                root=files("aetherexperiment").joinpath("gallery")
                items=[]
                for path in sorted(root.iterdir(),key=lambda x:x.name):
                    if path.name.endswith(".json"):
                        item=loads(path.read_bytes());item["plan_json"]=canonical(item["plan"]).decode();items.append(item)
                return self.reply(items)
            if path=="/api/execution":
                return self.reply(self.server.execution())
            with Project(self.server.project_path) as p:
                cid=val("campaign")
                if path=="/api/campaigns": out={"campaigns":p.list_campaigns(),**self.server.execution()}
                elif path=="/api/status": out=p.status(cid)
                elif path=="/api/plan": out={"plan_json":p.campaign(cid).plan.model_dump_json(indent=2)}
                elif path=="/api/trials": out=p.trial_page(cid,int(val("limit","100")),int(val("offset","0")),val("state"))
                elif path=="/api/attempts": out=p.attempts(cid,int(val("limit","100")),int(val("offset","0")))
                elif path=="/api/artifact": out=p.artifact_for_trial(cid,val("trial"))
                elif path=="/api/analysis": out=analyze(p,cid)
                elif path=="/api/provenance":
                    f=p.campaign(cid);out={"campaign":cid,"evaluator_code":f.evaluator_code,"sampler":f.sampler_version,"design_digest":f.design_digest,"manifest_digest":f.manifest_digest,"inputs":[x.model_dump(mode="json") for x in f.plan.inputs],"origin":"local_execution","replay_status":p.replay_evidence(cid) or "not verified by this project; use a research bundle replay","status":p.status(cid)}
                elif path=="/api/analysis-history":out=p.analysis_history(cid)
                elif path=="/api/imported-observations":out=p.imported_observations()
                elif path=="/api/charts": out=chart_data(p,cid)
                elif path=="/api/figures":
                    import tempfile,base64
                    from .visualization import render_charts
                    data=chart_data(p,cid)
                    with self.server.guard:
                        if self.server.active is not None:raise ValueError("pause or finish execution before rendering scientific figures")
                        with tempfile.TemporaryDirectory() as tmp:
                            names=render_charts(data,tmp)
                            out={"data":data,"figures":[{"name":name,"png":base64.b64encode((Path(tmp)/name).read_bytes()).decode()} for name in names if name.endswith(".png")]}
                elif path=="/api/compare-campaigns":
                    from .sensitivity import compare_campaigns
                    out=compare_campaigns(p,cid,val("other"),mode=val("mode","descriptive"))
                elif path=="/api/sensitivity":
                    from .sensitivity import local_response
                    out=local_response(p,cid,val("factor"))
                elif path=="/api/compare": out=compare(p,cid,int(val("baseline")),int(val("treatment")),mode=val("mode"))
                else: return self.reply({"error":"not found"},404)
            return self.reply(out)
        except sqlite3.Error as e:
            return self.reply({"error":"database temporarily unavailable: "+str(e)},503)
        except (ValueError,OSError,ArithmeticError,TypeError,KeyError) as e:
            return self.reply({"error":str(e)},400)
    def do_POST(self):
        try:
            if not self.authorized(True): return self.reply({"error":"invalid session/origin"},403)
            if self.headers.get("Content-Type","").split(";")[0]!="application/json": return self.reply({"error":"JSON required"},415)
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=1024*1024: return self.reply({"error":"invalid request size"},413)
            data=loads(self.rfile.read(n));path=urlsplit(self.path).path
            if path in ("/api/export-report","/api/export-bundle"):
                if set(data)!={"campaign"}:raise ValueError("invalid export envelope")
                import tempfile,zipfile
                from .exports import export_report
                from .bundles import create_bundle
                limit=64*1024*1024
                with tempfile.TemporaryDirectory() as tmp:
                    dest=Path(tmp)/"download.zip"
                    with Project(self.server.project_path) as p:
                        if path=="/api/export-bundle":
                            create_bundle(p,data["campaign"],dest)
                        else:
                            folder=Path(tmp)/"report";export_report(p,data["campaign"],folder)
                            entries=sorted(folder.iterdir())
                            if sum(x.stat().st_size for x in entries)>limit:raise ValueError("browser export exceeds 64 MiB; use CLI")
                            with zipfile.ZipFile(dest,"w",compression=zipfile.ZIP_STORED) as z:
                                for x in entries:z.write(x,x.name)
                    if dest.stat().st_size>limit:raise ValueError("browser export exceeds 64 MiB; use CLI")
                    return self.send(200,dest.read_bytes(),"application/zip")
            if path=="/api/revise-analysis":
                from .analysis import revise_analysis
                if set(data)!={"campaign","parent","metric","point","note"}:raise ValueError("invalid revision envelope")
                with Project(self.server.project_path) as p:out=revise_analysis(p,data["campaign"],data["parent"],data["metric"],data["point"],data["note"])
                return self.reply(out)
            if path=="/api/record-analysis":
                from .analysis import record_analysis
                with Project(self.server.project_path) as p:out=record_analysis(p,data["campaign"],data.get("metric"),data.get("point"))
                return self.reply(out)
            if path=="/api/input":
                import base64
                if set(data)!={"base64","unit"}:raise ValueError("invalid input envelope")
                raw=base64.b64decode(data["base64"],validate=True)
                with Project(self.server.project_path) as p:ref=p.import_input(raw,unit=data["unit"])
                return self.reply(ref.model_dump(mode="json"))
            if path=="/api/exact-fields":
                plan=ResearchPlan.from_json(data["plan_json"]);raw=plan.model_dump(mode="json")
                return self.reply({k:json.dumps(raw[k],indent=2,ensure_ascii=False) for k in ("factors","metrics","design","budget")})
            if path=="/api/typed-fields":
                if set(data)!={"plan_json","factors_json","metrics_json","design_json","budget_json"}:raise ValueError("invalid typed editor envelope")
                base=loads(data["plan_json"])
                for field in ("factors","metrics","design","budget"):
                    try:base[field]=loads(data[field+"_json"])
                    except ValueError as exc:raise ValueError(field+": "+str(exc)) from exc
                plan=ResearchPlan.from_json(canonical(base))
                builtin_registry().validate(plan)
                return self.reply({"plan_json":plan.model_dump_json(indent=2)})
            if path=="/api/form":
                if set(data)!={"plan_json","question","method","size","replicates","entropy","analysis_family"}: raise ValueError("invalid edit envelope")
                base=loads(data["plan_json"])
                base["question"]=data["question"];base["design"].update({"method":data["method"],"size":data["size"],"replicates":data["replicates"]})
                if type(data["entropy"]) is not str or not data["entropy"].isascii() or not data["entropy"].isdigit() or len(data["entropy"])>78: raise ValueError("invalid decimal root entropy")
                base["entropy"]=int(data["entropy"]);base["analysis_family"]=data["analysis_family"]
                plan=ResearchPlan.from_json(canonical(base))
                return self.reply({"plan_json":plan.model_dump_json(indent=2)})
            if path in ("/api/preview","/api/freeze"):
                plan=ResearchPlan.from_json(canonical(data))
                f=materialize(plan)
                with Project(self.server.project_path) as p:
                    p.input_payload(f)
                    if path=="/api/freeze":p.submit(f)
                return self.reply({"campaign":f.id,"design_digest":f.design_digest,"manifest_digest":f.manifest_digest,"planned":len(f.trials),"excluded":len(f.exclusions),"design_summary":design_summary(f),"resource_estimate":{"logical_trials":len(f.trials),"maximum_result_bytes":len(f.trials)*plan.budget.result_bytes,"campaign_budget_s":plan.budget.campaign_s,"artifact_quota":plan.budget.artifact_bytes},"preview":[t.model_dump(mode="json") for t in f.trials[:100]]})
            if path in ("/api/run","/api/retry"):
                if set(data)!={"campaign","workers"}: raise ValueError("invalid run envelope")
                cid=data["campaign"];workers=data["workers"]
                with Project(self.server.project_path) as p: f=p.campaign(cid)
                import os
                if type(workers) is not int or not 1<=workers<=min(f.plan.budget.max_workers,os.cpu_count() or 1): raise ValueError("worker count outside budget")
                self.server.start_run(cid,workers,path=="/api/retry");return self.reply({"started":cid},202)
            if path in ("/api/pause","/api/cancel"):
                if set(data)!={"campaign"}: raise ValueError("invalid command envelope")
                command=self.server.request_control(data["campaign"],path.split("/")[-1])
                return self.reply({"command":command})
            return self.reply({"error":"not found"},404)
        except sqlite3.Error as e:
            return self.reply({"error":"database temporarily unavailable: "+str(e)},503)
        except (ValueError,OSError,ArithmeticError,TypeError,KeyError) as e:
            return self.reply({"error":str(e)},400)

def serve(path,port=8765):
    with Workbench(path,port) as server:
        print(server.origin,flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
