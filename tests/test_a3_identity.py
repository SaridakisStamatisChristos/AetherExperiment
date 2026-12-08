"""A3 acceptance: independent identities, order, retry and pinned RNG."""
from dataclasses import replace
import json,os
from importlib.resources import files
from aetherexperiment.contracts import ResearchPlan
from aetherexperiment.canonical import canonical,digest
from aetherexperiment.registry import builtin_registry,Registry
from aetherexperiment.designs import materialize
from aetherexperiment.store import Project
from aetherexperiment.engine import run_sequential,run_local
from aetherexperiment.seeds import generator,stream_id

def plan():
    return ResearchPlan.from_json(canonical(json.loads(files("aetherexperiment").joinpath("gallery","12.json").read_text())["plan"]))

def semantic(rows):
    return digest("a3-observation-set",sorted((r["id"],r["spec"]["stream"],r["result"]) for r in rows))

def test_a3_mutations():
    p=plan();original=materialize(p)
    e=builtin_registry().validate(p)
    reg=Registry();reg.register(replace(e,code_identity=e.code_identity+"-mutation"))
    mutations=[materialize(p,reg),materialize(p.model_copy(update={"factors":(p.factors[0].model_copy(update={"levels":(3,)}),)})),materialize(p.model_copy(update={"metrics":(p.metrics[0].model_copy(update={"atol":1e-8}),)}))]
    for f in mutations:
        assert f.id!=original.id and f.design_digest!=original.design_digest
        assert {t.id for t in f.trials}.isdisjoint(t.id for t in original.trials)
    assert len({t.stream for t in original.trials})==len(original.trials)
    assert len({stream_id(k,42,"x") for k in ("design","order","evaluation","analysis")})==4

def test_a3_cross_order_worker_retry(tmp_path):
    p=plan();f=materialize(p)
    shuffled=materialize(p.model_copy(update={"design":p.design.model_copy(update={"randomize":True})}))
    assert f.id==shuffled.id and f.trials==shuffled.trials and f.order!=shuffled.order
    with Project(tmp_path/"original") as q:
        q.submit(f);expected=semantic(run_sequential(q,f.id))
    with Project(tmp_path/"shuffled") as q:
        q.submit(shuffled)
        t=shuffled.trials[0]
        with q.scheduler_lock():
            first=q.claim(t.id,3)
            draw=generator(t.stream).normal()
            q.finish(t.id,first,"failed",diagnostic="injected transient failure after draw")
        run_local(q,f.id,min(2,os.cpu_count() or 1),retry=True)
        assert q.status(f.id)["all_succeeded"]
        actual=semantic(q.results(f.id))
        assert actual==expected
        row=next(r for r in q.results(f.id) if r["id"]==t.id)
        assert row["attempt"]==2
        assert row["result"]["y"]==t.parameters[0]+draw
        print("A3_EVIDENCE",json.dumps({"design":f.design_digest,"entropy":p.entropy,"sampler":f.sampler_version,"trials":len(f.trials),"seed_manifest":[{"id":t.id,"stream":t.stream} for t in f.trials],"serial_hash":expected,"shuffled_retry_hash":actual},sort_keys=True))
