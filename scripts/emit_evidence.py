import sys,hashlib,base64,json
from pathlib import Path
root=Path(sys.argv[1])
for p in sorted(root.glob("*")):
    if p.is_file():
        raw=p.read_bytes()
        print("AETHER_HASH",p.name,hashlib.sha256(raw).hexdigest(),len(raw))
        if p.name in {"workbench.jpg","response.svg","scientific-data.json","benchmark.json","gallery-cli.json","license-inventory.json","packages.json"}:
            encoded=base64.b64encode(raw).decode()
            for i in range(0,len(encoded),3500):
                print("AETHER_ASSET",p.name,i//3500,encoded[i:i+3500])
