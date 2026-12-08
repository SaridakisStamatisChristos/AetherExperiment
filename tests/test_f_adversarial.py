"""Adversarial closure: exercise identity after a malicious manifest is rehashed."""
import json,zipfile,hashlib
from importlib.resources import files
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.designs import materialize
from aetherexperiment.canonical import canonical
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential
from aetherexperiment.bundles import create_bundle,verify_bundle
import pytest

def test_rehashed_trial_type_mutation_rejected(tmp_path):
    p=ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery","02.json").read_text())["plan"]))
    f=materialize(p)
    with Project(tmp_path/"lab") as q:
        q.submit(f);run_sequential(q,f.id);create_bundle(q,f.id,tmp_path/"original.zip")
    with zipfile.ZipFile(tmp_path/"original.zip") as z:
        entries={name:z.read(name) for name in z.namelist()}
    rows=json.loads(entries["trials.json"]);rows[0]["spec"]["parameters"][0]=True
    entries["trials.json"]=canonical(rows)
    manifest=json.loads(entries["manifest.json"])
    for item in manifest["entries"]:
        if item["path"]=="trials.json":
            item["bytes"]=len(entries["trials.json"]);item["sha256"]=hashlib.sha256(entries["trials.json"]).hexdigest()
    entries["manifest.json"]=canonical(manifest)
    with zipfile.ZipFile(tmp_path/"forged.zip","w") as z:
        for name,raw in entries.items():z.writestr(name,raw)
    with pytest.raises(ValueError,match="logical trial state mismatch"):verify_bundle(tmp_path/"forged.zip")

def test_offline_guard_if_enabled():
    import sys,socket
    if "sitecustomize" in sys.modules and "offline_guard" in str(getattr(sys.modules["sitecustomize"],"__file__","")):
        with pytest.raises(OSError,match="external DNS blocked"):socket.getaddrinfo("outside.invalid",80)
        with socket.socket() as sock:
            with pytest.raises(OSError,match="external network blocked"):sock.connect(("192.0.2.1",80))
