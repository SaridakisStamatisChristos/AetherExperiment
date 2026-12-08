"""Minimal reproducible source/dependency boundary audit, not a penetration test."""
import ast,hashlib,json,re,sys,tomllib
from pathlib import Path
def main():
    root=Path(__file__).resolve().parents[1]
    src=root/"src"/"aetherexperiment"
    imports=set();violations=[];inventory={}
    for path in sorted(src.rglob("*")):
        if not path.is_file() or "__pycache__" in path.parts:continue
        rel=path.relative_to(root).as_posix();raw=path.read_bytes()
        inventory[rel]=hashlib.sha256(raw).hexdigest()
        if path.suffix==".py":
            tree=ast.parse(raw,filename=rel)
            for n in ast.walk(tree):
                if isinstance(n,ast.Import):
                    imports.update(x.name.split(".")[0] for x in n.names)
                if isinstance(n,ast.ImportFrom) and n.level==0 and n.module:
                    imports.add(n.module.split(".")[0])
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ("eval","exec","__import__"):
                    violations.append(f"{rel}:{n.lineno}: dynamic executable input")
        if path.suffix in (".html",".css"):
            if re.search(rb'(?:src|href)\s*=\s*["\']https?://|@import\s+|url\(\s*["\']?https?://',raw,re.I):
                violations.append(rel+": remote static resource")
    allowed={"numpy","scipy","pydantic","matplotlib"}
    dependencies=tomllib.loads((root/"pyproject.toml").read_text(encoding="utf-8"))["project"]["dependencies"]
    actual={x.split("==")[0] for x in dependencies}
    external=imports-set(sys.stdlib_module_names)-{"aetherexperiment","__future__"}
    if actual!=allowed or not external<=allowed:violations.append("unexpected dependency or import")
    report={"scope":"source AST and static asset boundary; native offline runtime tested separately","imports":sorted(imports),"external_imports":sorted(external),"runtime_dependencies":dependencies,"source_hashes":inventory,"violations":violations}
    print("SOURCE_AUDIT",json.dumps(report,sort_keys=True),flush=True)
    if violations:raise SystemExit(1)
if __name__=="__main__":main()
