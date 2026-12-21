"""Run from the repository root with playwright and its Chromium browser installed."""

import os
import shutil
import sys
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from wait_ready import wait_ready
from playwright.sync_api import sync_playwright
from PIL import Image


def verify():
    with TemporaryDirectory() as tmp, sync_playwright() as pw:
        root = Path(tmp)
        db = root / "practice.vf4"
        shutil.copy("case-studies/training.vf4", db)
        Image.new("RGB", (300, 120), "blue").save(root / "picture.png")
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "vaptforge",
                "--db",
                str(db),
                "serve",
                "--port",
                "8964",
            ]
        )
        try:
            browser = pw.chromium.launch(executable_path=os.getenv("VAPT_CHROMIUM"))
            page = browser.new_page(
                viewport={"width": 1440, "height": 1050}, reduced_motion="reduce"
            )
            errors = []
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            wait_ready(server,8964)
            page.goto("http://127.0.0.1:8964")

            def button(name):
                page.get_by_role("button", name=name, exact=True).last.click()

            def field(name, value):
                page.locator(f'[name="{name}"]').fill(value)

            button("Unlock vault")
            field("actor", "Test reviewer")
            field("password", "Training-only-4!")
            button("Unlock vault")
            page.locator("aside").wait_for()
            for name in [
                "Engagement",
                "Insights",
                "Integrity",
                "Assets",
                "Methodology",
                "Findings",
                "Evidence",
                "Risk",
                "Advisories",
                "Knowledge base",
                "Remediation",
                "Retesting",
                "Reports",
                "Activity log",
            ]:
                page.locator("aside").get_by_role(
                    "button", name=name, exact=True
                ).click()
                page.locator("h1").get_by_text(name, exact=True).wait_for()
                if name == "Integrity":
                    button("Verify workspace")
                    page.get_by_text("Checks passed",exact=True).wait_for()
                    with page.expect_download() as manifest:
                        button("Download manifest")
                    assert b'"ok": true' in manifest.value.path().read_bytes()
                if name == "Reports":
                    with page.expect_download() as dl:
                        button("Export PDF")
                    assert dl.value.path().read_bytes().startswith(b"%PDF")
            button("Findings")
            page.locator("tbody tr").first.click()
            page.get_by_text("Risk, CVSS and classification").click()
            field("vector", "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H")
            button("Calculate")
            page.get_by_text("9.8", exact=True).wait_for()
            field("note", "Existing rationale reviewed by test operator")
            button("Save review")
            page.locator("dialog").wait_for(state="hidden")
            button("Evidence")
            button("Attach image")
            page.locator("dialog input[type=file]").set_input_files(
                root / "picture.png"
            )
            canvas = page.locator("canvas")
            canvas.drag_to(
                canvas,
                source_position={"x": 12, "y": 12},
                target_position={"x": 80, "y": 60},
            )
            field("caption", "Redaction sample")
            button("Save image")
            page.locator(".photo img").wait_for()
            page.set_viewport_size({"width": 390, "height": 844})
            for name in [
                "Overview",
                "Insights",
                "Integrity",
                "Findings",
                "Evidence",
                "Reports",
                "Methodology",
                "Remediation",
                "Activity log",
                "Assets",
            ]:
                button("Menu")
                page.locator("aside").get_by_role(
                    "button", name=name, exact=True
                ).click()
                page.locator("h1").get_by_text(name, exact=True).wait_for()
                assert page.evaluate("document.body.scrollWidth<=innerWidth"), name
            button("Menu")
            button("Lock vault")
            page.get_by_text("Unlock vault", exact=True).wait_for()
            assert not errors, errors
            print("Browser checks passed.")
        finally:
            server.terminate()
            server.wait()


if __name__ == "__main__":
    verify()
