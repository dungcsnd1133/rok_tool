"""Standalone smoke check with mocked devices and no real game commands."""
from playwright.sync_api import sync_playwright
from pathlib import Path

def check():
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport={"width":375,"height":812})
        sent=[]
        def route(r):
            path=r.request.url.split("8765")[-1]
            if path=="/":
                return r.fulfill(path=str(Path(__file__).resolve().parents[1]/"web/index.html"),content_type="text/html")
            if path=="/api/status":
                return r.fulfill(json={"local":True,"devices":[{"serial":"emulator-5554","status":"idle","task":""}]})
            if path=="/api/run":
                sent.append(r.request.post_data_json)
                return r.fulfill(json={"ok":True})
            r.abort()
        page.route("**/*",route)
        page.on("dialog",lambda d:d.accept())
        page.set_default_timeout(3500)
        page.goto("http://127.0.0.1:8765/")
        page.click('a[href="#catalog"]')
        rows=page.locator("#cards details")
        assert rows.count()==14
        assert page.locator("#meters strong").all_text_contents()==["1","11","2"]
        page.click("#groups button:nth-child(2)")
        assert rows.count()==9
        page.click("#groups button:nth-child(3)")
        assert rows.count()==23
        page.fill("#findCap","tang toc xay dung")
        assert page.locator("#cards details[open]").count()>0
        page.click("#resetCap")
        page.click("#meters button:first-child")
        assert rows.count()==4
        page.click("#roadLink")
        assert page.locator("#road li").count()==4
        for w in (320,375,768,1280):
            page.set_viewport_size({"width":w,"height":812})
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
        page.set_viewport_size({"width":375,"height":812})
        page.click("#backDevices")
        box=page.locator("#speedups")
        assert box.is_checked()
        for value in (False,True):
            box.set_checked(value)
            page.locator("#autoAll").click()
            page.wait_for_timeout(400)
            assert sent[-1]["speedups"] is value
        browser.close()

if __name__=="__main__":
    check()
