import os
from threading import Thread
from http.server import HTTPServer
from urllib.request import urlopen
import json

import pytest
from playwright.sync_api import sync_playwright

from solid.bundle import verify
from solid.server import Editor


@pytest.fixture
def site():
    with HTTPServer(("127.0.0.1", 0), Editor) as server:
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}"
        finally:
            server.shutdown()
            worker.join()


def test_resources(site):
    assert "clip" in json.loads(urlopen(site + "/templates").read())
    for name in ("/", "/app.js", "/view.js", "/style.css", "/measure.js"):
        assert urlopen(site + name).status == 200


@pytest.mark.skipif(
    not os.getenv("SOLID_BROWSER"), reason="Set SOLID_BROWSER to a Chromium binary."
)
def test_editor(site, tmp_path):
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(
            executable_path=os.environ["SOLID_BROWSER"], args=["--enable-unsafe-swiftshader"]
        )
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.set_default_timeout(6500)
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(site)
        page.wait_for_selector("text=Mesh verified")
        assert page.locator("#field-width").is_disabled()
        assert page.locator("#fit strong").inner_text() == "6.6 mm"
        assert page.locator("#mesh").is_visible()
        page.locator("#text").fill("change clearance to .5mm")
        page.locator("#prompt .primary").click()
        page.wait_for_selector("text=7 mm")
        page.locator("#undo").click()
        page.wait_for_selector("text=6.6 mm")
        page.locator("#redo").click()
        page.wait_for_selector("text=7 mm")
        page.reload()
        page.wait_for_selector("text=7 mm")
        page.locator("#text").fill("change width to 18mm")
        page.locator("#prompt .primary").click()
        page.wait_for_selector("text=Rejected")
        assert page.locator('[data-name="width"]').evaluate("e=>e.classList.contains('bad')")
        page.locator("#text").fill("change clearance to .5mm")
        page.locator("#prompt .primary").click()
        page.wait_for_selector("text=Mesh verified")
        if os.getenv("SOLID_CAPTURE"):
            page.screenshot(path=os.environ["SOLID_CAPTURE"])
        page.locator('[data-view="front"]').click()
        assert page.locator("#sketch").is_visible()
        page.locator("#features button").last.click()
        assert page.locator("#mesh").is_visible()
        page.locator("#reset").click()
        page.locator('[data-view="support"]').click()
        assert page.locator("#cut").is_hidden()
        page.locator('[data-view="top"]').click()
        assert page.locator("#cut").is_visible()
        with page.expect_download() as result:
            page.locator("#save").click()
        path = tmp_path / "output.zip"
        result.value.save_as(path)
        assert verify(path.read_bytes())["program"]["values_um"]["width"] == 24000
        page.locator("#text").fill("Change diameter to 6.2mm and clearance to .45mm per side")
        page.locator("#prompt .primary").click()
        page.wait_for_selector("text=7.1 mm")
        assert page.locator("#field-width").input_value() == "24"
        assert page.locator("#field-width").is_disabled()
        page.locator("#text").fill("clip")
        page.locator("#prompt .primary").click()
        page.wait_for_selector("text=Needs input")
        assert page.locator("#save").is_disabled()
        page.locator("#template").select_option("enclosure")
        page.locator("#prompt .primary").click()
        page.wait_for_selector("text=2 shells")
        page.locator("#profile").select_option("petg")
        page.wait_for_selector("text=Needs input")
        page.wait_for_selector("text=key recess")
        assert page.locator("#save").is_disabled()
        page.locator("#profile").select_option("pla")
        page.wait_for_selector("text=Mesh verified")
        page.locator("#text").fill("clip width 24mm depth 12mm height 8mm wall 2mm clearance .3mm")
        page.locator("#prompt .primary").click()
        page.wait_for_selector("text=Measured cable diameter")
        page.wait_for_selector("text=Needs input")
        page.locator("#field-diameter").fill("6")
        page.locator("#field-diameter").press("Tab")
        page.wait_for_selector("text=Mesh verified")
        page.locator("#drawing summary").click()
        image = page.evaluate("""() => {
            const c=document.createElement('canvas')
            c.width=300
            c.height=100
            return c.toDataURL().split(',')[1]
        }""")
        from base64 import b64decode

        page.locator("#photo").set_input_files(
            {"name": "scale.png", "mimeType": "image/png", "buffer": b64decode(image)}
        )
        page.locator("#image").wait_for()
        page.locator("#scale").fill("12")
        for x in (12, 132, 20, 90):
            page.locator("#image").click(position={"x": x, "y": 12})
        page.locator("#target").select_option("diameter")
        page.locator("#use").click()
        page.wait_for_selector("text=7.6 mm")
        assert page.locator("#field-diameter").input_value() == "7"
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        assert not errors
        browser.close()
