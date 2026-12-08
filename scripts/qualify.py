"""Native qualification from clean wheel, no-index install and guarded runtime."""
import os,sys,subprocess,venv,hashlib,json,platform,tempfile
from pathlib import Path
from datetime import datetime,timezone
def main():
    root=Path(__file__).resolve().parents[1]
    out=root/"qualification-evidence";out.mkdir(exist_ok=True)
    wheels=root/"wheelhouse";dist=root/"dist";wheels.mkdir(exist_ok=True)
    commands=[]
    def run(args,env=None,cwd=root):
        args=[str(x) for x in args];print("QUALIFY",json.dumps(args),flush=True)
        result=subprocess.run(args,cwd=cwd,env=env)
        commands.append({"command":args,"returncode":result.returncode})
        (out/"commands.json").write_text(json.dumps(commands,indent=2),encoding="utf-8")
        result.check_returncode()
    run([sys.executable,root/"scripts"/"audit_source.py"])
    run([sys.executable,"-m","pip","install","build==1.2.2.post1","wheel","setuptools>=75"])
    run([sys.executable,"-m","build","--wheel","--no-isolation"])
    wheel=next(dist.glob("aetherexperiment-*.whl"))
    run([sys.executable,"-m","pip","download","--only-binary=:all:","-d",wheels,wheel,"pytest==8.4.1","playwright==1.52.0"])
    envdir=root/".qualification-venv";venv.EnvBuilder(with_pip=True,clear=True).create(envdir)
    py=envdir/("Scripts/python.exe" if os.name=="nt" else "bin/python")
    run([py,"-m","pip","install","--no-index","--find-links",wheels,wheel,"pytest==8.4.1","playwright==1.52.0"])
    # Acquisition is explicitly online; runtime below is guarded.
    run([py,"-m","playwright","install",*(["--with-deps"] if os.name!="nt" else []),"chromium"])
    env=dict(os.environ,PYTHONPATH=str(root/"tests/offline_guard"),AETHER_EVIDENCE_DIR=str(out),OPENBLAS_NUM_THREADS="1",OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",PYTHONNOUSERSITE="1")
    with tempfile.TemporaryDirectory() as tmp:
        cwd=Path(tmp)
        run([py,"-c","import aetherexperiment,sys,socket; from pathlib import Path; p=Path(aetherexperiment.__file__).resolve(); assert Path(sys.prefix).resolve() in p.parents; assert 'sitecustomize' in sys.modules; print(p)"],env,cwd)
        run([py,"-m","aetherexperiment.cli","doctor"],env,cwd)
        run([py,"-m","aetherexperiment.cli","evaluators"],env,cwd)
        run([py,"-m","pytest","-q",root/"tests","--junitxml",out/"tests.xml"],env,cwd)
        run([py,"-m","pytest","-q",root/"tests"/"test_a3_identity.py",root/"tests"/"test_b_design_acceptance.py",root/"tests"/"test_d_analysis_acceptance.py",root/"tests"/"test_f_portability.py"],env,cwd)
        inventory=subprocess.check_output([str(py),"-m","pip","list","--format=json"],env=env,cwd=cwd)
        (out/"packages.json").write_bytes(inventory)
    import xml.etree.ElementTree as ET
    report=ET.parse(out/"tests.xml").getroot()
    suites=[report] if report.tag=="testsuite" else list(report)
    counts={k:sum(int(s.attrib.get(k,0)) for s in suites) for k in ("tests","failures","errors","skipped")}
    assert not any(counts[k] for k in ("failures","errors","skipped"))
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [wheel,*out.iterdir()] if p.is_file()}
    manifest={"sha":os.environ.get("GITHUB_SHA"),"platform":platform.platform(),"python":sys.version,"utc":datetime.now(timezone.utc).isoformat(),"counts":counts,"hashes":hashes,"offline_guard":"Python socket/DNS guard and browser request routing; not OS isolation","commands":commands}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf-8")
    print("AETHER_QUALIFICATION",json.dumps(manifest,separators=(",",":")),flush=True)
    for testcase in report.iter("testcase"):
        print("AETHER_TEST",testcase.attrib.get("classname","")+"::"+testcase.attrib.get("name",""),"passed" if not list(testcase) else "details in XML")
if __name__=="__main__":main()
