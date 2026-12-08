import os,time,json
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
            def freeze(index):
                page.select_option("#gallery",str(index))
                page.click("#preview");expect(page.locator("#previewOut")).to_contain_text("design_digest")
                with page.expect_response(lambda r:r.url.endswith("/api/freeze")) as response:
                    page.click("#freeze")
                cid=response.value.json()["campaign"]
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
            first=freeze(0);command("run",first)
            assert complete(first)["counts"]["succeeded"]==1
            page.click("#analyze");expect(page.locator("#analysis")).to_contain_text('"mean": 5')
            second=freeze(6);assert second!=first
            command("run",second);assert complete(second)["counts"]["succeeded"]==16
            page.click("#chart");expect(page.locator("#plot circle")).to_have_count(16)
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
            fourth=freeze(17);page.fill("#workers","1");command("run",fourth)
            deadline=time.monotonic()+20
            while status(fourth)["counts"]["running"]==0 and time.monotonic()<deadline:
                page.wait_for_timeout(100)
            assert status(fourth)["counts"]["running"]>0, "pause fixture never entered running state"
            command("pause",fourth)
            wait_idle()
            s=status(fourth)
            if not s["completed"]:
                command("run",fourth);assert complete(fourth)["all_succeeded"]
            assert not external,external
            browser.close()
    finally:
        server.shutdown();server.server_close();thread.join()
