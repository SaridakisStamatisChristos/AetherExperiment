"""Record actual package metadata and embedded notices; not legal clearance."""
import importlib.metadata as md,json,sys,hashlib,zipfile
from pathlib import Path
def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    records=[]
    for d in sorted(md.distributions(),key=lambda d:d.metadata["Name"].lower()):
        m=d.metadata
        notices=[str(p) for p in (d.files or []) if any(t in p.name.lower() for t in ("license","licence","copying","notice")) and ".dist-info" in str(p)]
        records.append({"name":m["Name"],"version":d.version,"license_expression":m.get("License-Expression"),"license":m.get("License"),"classifiers":[x for x in m.get_all("Classifier",[]) if x.startswith("License ::")],"notice_paths":notices})
    wheel=next(Path("dist").glob("aetherexperiment-*.whl"))
    with zipfile.ZipFile(wheel) as z:
        names=z.namelist()
        assert all(x.startswith(("aetherexperiment/","aetherexperiment-")) for x in names)
        assert any("license" in x.lower() for x in names)
        assert not any(x.lower().endswith((".dll",".so",".pyd",".exe")) for x in names)
    data={"scope":"actual installed distributions and original project wheel; upstream wheels and Chromium are not redistributed","distributions":records,"wheel":{"name":wheel.name,"sha256":hashlib.sha256(wheel.read_bytes()).hexdigest(),"contents":names}}
    (out/"license-inventory.json").write_text(json.dumps(data,indent=2),encoding="utf-8")
    print("LICENSE_INVENTORY",json.dumps({"packages":len(records),"wheel":data["wheel"],"missing_declared_license":[r["name"] for r in records if not (r["license_expression"] or r["license"] or r["classifiers"] or r["notice_paths"])]}),flush=True)
if __name__=="__main__":main()
