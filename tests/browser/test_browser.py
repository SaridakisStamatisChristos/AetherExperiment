import os,time,json,sys,subprocess
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
from aetherexperiment.workbench import Workbench

def test_native_browser_workstation(tmp_path):
    server=Workbench(tmp_path,0)
    thread=Thread(target=server.serve_forever,daemon=True);thread.start()
    external=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(headless=True)
            page=browser.new_page(viewport={"width":1440,"height":920},device_scale_factor=1)
            def route(r):
                if r.request.url.startswith(server.origin+"/"):r.continue_()
                else:external.append(r.request.url);r.abort()
            page.route("**/*",route)
            page.goto(server.origin)
            expect(page.locator("#gallery option")).to_have_count(19,timeout=15000)
            def freeze(index=None):
                if index is not None:page.select_option("#gallery",str(index))
                with page.expect_response(lambda r:r.url.endswith("/api/preview")) as response:
                    page.click("#preview")
                preview=response.value.json();assert response.value.ok,preview
                expect(page.locator("#previewOut")).to_contain_text("design_digest")
                with page.expect_response(lambda r:r.url.endswith("/api/freeze")) as response:
                    page.click("#freeze")
                assert response.value.ok,response.value.text()
                frozen=response.value.json();assert frozen==preview
                cid=frozen["campaign"]
                expect(page.locator("#campaign")).to_have_value(cid,timeout=10000)
                return cid
            def status(cid):
                return page.evaluate("""async cid=>{const t=document.querySelector('meta[name=aether-token]').content;return await (await fetch('/api/status?campaign='+cid,{headers:{'X-Aether-Token':t}})).json()}""",cid)
            def complete(cid):
                limit=time.monotonic()+120
                while time.monotonic()<limit:
                    s=status(cid)
                    if s["completed"]:return s
                    page.wait_for_timeout(400)
                raise AssertionError(f"campaign did not complete: {s}; selected={page.locator('#campaign').input_value()}; server={server.active!r}; error={server.last_error!r}")
            def wait_idle():
                deadline=time.monotonic()+20
                while time.monotonic()<deadline:
                    state=page.evaluate("""async ()=>{const t=document.querySelector('meta[name=aether-token]').content;const r=await fetch('/api/execution',{headers:{'X-Aether-Token':t}});if(!r.ok)throw Error('execution status '+r.status);return await r.json()}""")
                    if state["active"] is None and server.active is None:return
                    page.wait_for_timeout(200)
                raise AssertionError(f"scheduler not idle: {state}; server={server.active!r}; error={server.last_error!r}")
            def command(op,cid):
                expect(page.locator("#campaign")).to_have_value(cid)
                if op=="run":
                    wait_idle()
                with page.expect_response(lambda r:r.url.endswith("/api/"+op),timeout=10000) as response:
                    page.locator("#"+op).click()
                reply=response.value
                assert reply.ok, (op,reply.status,reply.text())
                return reply.json()
            original=page.locator("#plan").input_value()
            page.fill("#replicates","0")
            with page.expect_response(lambda r:r.url.endswith("/api/form")) as response:page.click("#apply")
            assert response.value.status==400 and "design.replicates" in response.value.text()
            assert page.locator("#plan").input_value()==original
            page.fill("#replicates","1");page.fill("#question","Edited arithmetic plan")
            with page.expect_response(lambda r:r.url.endswith("/api/form")) as response:page.click("#apply")
            assert response.value.ok
            edited=response.value.json()["plan_json"]
            assert json.loads(edited)["question"]=="Edited arithmetic plan"
            expect(page.locator("#plan")).to_have_value(edited)
            plan_json=page.locator("#plan").input_value()
            payload=json.loads(plan_json);payload["evaluator"]="os.system"
            page.fill("#plan",json.dumps(payload))
            with page.expect_response(lambda r:r.url.endswith("/api/freeze")) as response:page.click("#freeze")
            assert response.value.status==400 and "unresolved evaluator" in response.value.text()
            payload=json.loads(plan_json);payload["code"]="__import__('os')"
            page.fill("#plan",json.dumps(payload))
            with page.expect_response(lambda r:r.url.endswith("/api/freeze")) as response:page.click("#freeze")
            assert response.value.status==400 and "code" in response.value.text()
            page.fill("#plan",plan_json)
            first=freeze()
            # Replace the live editor first so a no-op load cannot satisfy this check.
            page.fill("#plan",'{"question":"unsaved scratch edit"}')
            with page.expect_response(lambda r:"/api/plan?" in r.url) as response:
                page.click("#load")
            assert response.value.ok,response.value.text()
            loaded=response.value.json()["plan_json"]
            assert json.loads(loaded)["question"]=="Edited arithmetic plan"
            expect(page.locator("#plan")).to_have_value(loaded)
            assert json.loads(loaded)==json.loads(plan_json)
            source=tmp_path/"browser-plan.json";source.write_text(page.locator("#plan").input_value(),encoding="utf-8")
            cli=subprocess.run([sys.executable,"-m","aetherexperiment.cli","plan",str(source)],capture_output=True,text=True,check=True)
            assert json.loads(cli.stdout)["id"]==first
            command("run",first)
            assert complete(first)["counts"]["succeeded"]==1
            page.click("#analyze");expect(page.locator("#analysis")).to_contain_text('"mean": 5')
            second=freeze(6);assert second!=first
            command("run",second);assert complete(second)["counts"]["succeeded"]==16
            page.click("#chart");expect(page.locator("#plot circle")).to_have_count(16)
            page.locator("#plot circle").first.focus();page.keyboard.press("Enter");expect(page.locator("#plotSelection")).to_contain_text('"ordinal": 0')
            page.click("#zoomIn");expect(page.locator("#plot circle")).to_have_count(8)
            page.click("#zoomReset");expect(page.locator("#plot circle")).to_have_count(16)
            page.click("#saveAnalysis");expect(page.locator("#analysis")).to_contain_text('"id":')
            page.locator("summary",has_text="Exploratory analysis revision").click()
            page.fill("#analysisPoint","0");page.fill("#analysisNote","Browser post-hoc cell")
            page.click("#reviseAnalysis");expect(page.locator("#analysis")).to_contain_text('"revision_kind": "exploratory"')
            page.click("#provenance");expect(page.locator("#analysis")).to_contain_text("replay_status")
            page.click("#analyze");expect(page.locator("#analysis")).to_contain_text("independent sampled logical trial")
            evidence=os.environ.get("AETHER_EVIDENCE_DIR")
            if evidence:
                p=Path(evidence);p.mkdir(parents=True,exist_ok=True)
                page.screenshot(path=str(p/"workbench.jpg"),type="jpeg",quality=45,full_page=False)
            third=freeze(16);assert third not in (first,second)
            command("run",third);s=complete(third)
            assert s["counts"]["succeeded"]==1 and s["counts"]["failed"]==1
            page.click("#analyze");expect(page.locator("#analysis")).to_contain_text('"failed": 1')
            page.click("#chart");expect(page.locator("#plot circle")).to_have_count(1)
            page.click("#attempts");expect(page.locator("#artifact")).to_contain_text("controlled diagnostic failure")
            page.fill("#otherCampaign",third);page.click("#crossCompare");expect(page.locator("#analysis")).to_contain_text('"delta": 0')
            expect(page.locator("#comparisonView svg")).to_have_count(2)
            expect(page.locator("#comparisonView svg circle")).to_have_count(2)
            expect(page.locator("#comparisonView svg text")).to_have_count(2)
            page.select_option("#gallery","17")
            delayed=json.loads(page.locator("#plan").input_value());delayed["factors"][0]["levels"]=["delay","ok"]
            page.fill("#plan",json.dumps(delayed));fourth=freeze()
            page.fill("#workers","1");command("run",fourth)
            deadline=time.monotonic()+20
            while status(fourth)["counts"]["running"]==0 and time.monotonic()<deadline:
                page.wait_for_timeout(100)
            assert status(fourth)["counts"]["running"]>0, "pause fixture never entered running state"
            command("pause",fourth)
            wait_idle()
            s=status(fourth)
            assert s["counts"]["succeeded"]==1 and s["counts"]["queued"]==1
            command("run",fourth);assert complete(fourth)["all_succeeded"]
            wait_idle()
            # Close the old browser document and its polling requests before replacing the server.
            # Keep the route policy strict; a stale request must not be reclassified as external.
            page.close()
            server.shutdown();server.server_close();thread.join()
            server=Workbench(tmp_path,0);thread=Thread(target=server.serve_forever,daemon=True);thread.start()
            page=browser.new_page(viewport={"width":1440,"height":920},device_scale_factor=1)
            page.route("**/*",route)
            page.goto(server.origin);expect(page.locator("#gallery option")).to_have_count(19,timeout=15000)
            expect(page.locator("#campaign option")).to_have_count(4,timeout=15000)
            page.select_option("#campaign",fourth);assert status(fourth)["all_succeeded"]
            expect(page.locator("#counts")).to_contain_text("succeeded")
            print("E2_BROWSER_EVIDENCE",json.dumps({"paused":s,"restored":status(fourth),"external_requests":external}))
            assert not external,external
            browser.close()
    finally:
        server.shutdown();server.server_close();thread.join()
