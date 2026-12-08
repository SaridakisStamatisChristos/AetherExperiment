import sys,json,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_gallery_oracles import cli_gallery
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as root:
        reports=cli_gallery(root)
    dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
    (dest/"gallery-cli.json").write_text(json.dumps(reports,indent=2),encoding="utf-8")
    print("GALLERY_CLI",json.dumps(reports),flush=True)
