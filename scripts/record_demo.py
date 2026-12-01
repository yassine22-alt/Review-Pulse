"""Records the demonstration as a video with captions, from a copy of the demonstration data (data/demo stays as it was).

    python scripts/prepare_demo.py                 # once, with Ollama running
    python scripts/record_demo.py                  # writes reports/video/reviewpulse_demo.webm

The flow is the real one: the second reading is asked of the local model while the video runs, the reviewer's answers to the
worked cases are given in the browser, and the approved check is run on the plan. The interface is in French; the captions are
in English, so a narration can be added over them.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from ui_strings import french  # noqa: E402

PORT = 8766
CAPTION_JS = """(text) => {
  let box = document.getElementById('demo-caption');
  if (!box) {
    box = document.createElement('div'); box.id = 'demo-caption';
    box.style.cssText = 'position:fixed;left:50%;bottom:18px;transform:translateX(-50%);max-width:820px;z-index:99999;'
      + 'background:rgba(10,24,20,.94);color:#fff;font:500 17px/1.45 Inter,system-ui,sans-serif;padding:12px 20px;'
      + 'border-radius:10px;border:1px solid #d9a066;box-shadow:0 8px 30px rgba(0,0,0,.35);text-align:center;pointer-events:none';
    document.body.appendChild(box);
  }
  box.textContent = text; box.style.display = text ? 'block' : 'none';
}"""


def main() -> None:
    from playwright.sync_api import expect, sync_playwright

    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data/demo")
    ap.add_argument("--out", type=Path, default=ROOT / "reports/video")
    ap.add_argument("--browser", default="msedge", help="an installed browser channel: msedge or chrome")
    args = ap.parse_args()
    out = args.out
    copy = out / "data"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(args.data, copy)
    login = (args.data / "DEMO_LOGIN.txt").read_text(encoding="utf-8")
    email, password = (re.search(rf"{k}:\s*(\S+)", login).group(1) for k in ("Email", "Password"))
    fr = french()

    def F(english: str) -> str:
        return fr[english]

    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8"}
    env.pop("REVIEWPULSE_LLM", None)
    log = (out / "server.log").open("w", encoding="utf-8")
    server = subprocess.Popen([sys.executable, "-m", "reviewpulse.cli", "serve", "--data", str(copy), "--port", str(PORT)],
                              cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{PORT}"
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(base, timeout=2)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=args.browser)
            context = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(out),
                                          record_video_size={"width": 1440, "height": 900})
            page = context.new_page()
            started = time.time()
            marks = []

            def say(text: str, seconds: float = 5.0) -> None:
                marks.append((round(time.time() - started), text))
                page.evaluate(CAPTION_JS, text)
                page.wait_for_timeout(int(seconds * 1000))

            page.goto(base)
            page.wait_for_selector("input[type=password]")
            say("ReviewPulse: a desk for plan reviewers. Each office checks plans against its own requirements.", 5)
            page.locator("input[type=email]").fill(email)
            page.locator("input[type=password]").fill(password)
            page.locator("form button").first.click()
            page.wait_for_selector("a[href^='#/submissions/']")
            say("The office and the person are made up. Progress counts reviewed requirements, never compliance.", 6)

            page.locator("a[href^='#/submissions/']", has_text="Villa").first.click()
            say("A French metric plan, generated for this demo with one planted error: a door that is too narrow.", 5)
            page.locator("a[href$='/review']").first.click()
            page.wait_for_selector("[role=tab]")
            page.wait_for_timeout(2500)
            page.get_by_role("tab", name=re.compile(F("Requirements"))).click()
            card = page.locator(".item.clause").filter(has=page.locator(".cid", has_text=re.compile(r"^Art\. 6\.1$")))
            card.locator(".head").click()
            page.wait_for_timeout(2500)
            say("Art. 6.1: every door is at least 0.80 m wide. The tool shows where to look. The reviewer decides.", 6)
            wording = card.locator(".wording")
            wording.scroll_into_view_if_needed()
            say("A language model may only PROPOSE a measured rule. It never decides pass or fail.", 6)

            second = card.get_by_role("button", name=F("Get a second reading"))
            if second.count():
                second.scroll_into_view_if_needed()
                say("A second, independent reading looks for what the rule gets wrong. It runs on this laptop.", 4)
                second.click()
            approve = card.get_by_role("button", name=F("Approve this check"))
            expect(approve).to_be_visible(timeout=240000)
            if card.locator(".confirm input[type=checkbox]").count():
                card.locator(".confirm input[type=checkbox]").scroll_into_view_if_needed()
                say("Every note must be read before the rule can be approved.", 5)
                card.locator(".confirm input[type=checkbox]").check()
            worked = card.locator(".worked")
            cases = worked.locator("li:has(fieldset)")
            expect(cases.first).to_be_visible(timeout=60000)
            cases.first.scroll_into_view_if_needed()
            say("Then the reviewer judges made up cases BEFORE seeing the rule's answers.", 6)
            for k in range(cases.count()):
                cases.nth(k).scroll_into_view_if_needed()
                cases.nth(k).get_by_label(F("Nothing to correct"), exact=True).check()
                page.wait_for_timeout(700)
            say("Here the answers are careless: nothing to correct, everywhere.", 3)
            compare = worked.get_by_role("button", name=F("Compare with the check"))
            compare.scroll_into_view_if_needed()
            compare.click()
            alert = worked.get_by_role("alert")
            expect(alert).to_be_visible(timeout=60000)
            alert.scroll_into_view_if_needed()
            say("The rule disagrees, so it cannot be approved. The same happens when the rule is the one that is wrong.", 7)
            differing = [k for k in range(cases.count()) if "differs" in (cases.nth(k).get_attribute("class") or "")]
            for k in differing:
                cases.nth(k).scroll_into_view_if_needed()
                cases.nth(k).get_by_label(F("Needs a correction"), exact=True).check()
                page.wait_for_timeout(900)
            compare.scroll_into_view_if_needed()
            compare.click()
            expect(worked.get_by_role("status")).to_be_visible(timeout=60000)
            worked.get_by_role("status").scroll_into_view_if_needed()
            say("Judged with care, rule and reviewer agree. Changed answers stay on record.", 5)
            approve.scroll_into_view_if_needed()
            approve.click()
            expect(page.get_by_role("heading", name=F("Covered by an approved check"))).to_be_visible(timeout=60000)
            say("The check is approved in the reviewer's name.", 3)

            page.get_by_text(F("Let the tool propose measured checks ({n} approved)").split("(")[0].strip()).first.click()
            page.get_by_role("button", name=F("Run the approved checks")).click()
            page.wait_for_timeout(1500)
            expect(page.locator(".floating")).to_have_count(0, timeout=300000)
            page.get_by_role("tab", name=re.compile("Corrections")).click()
            failing = page.locator(".item.bad").first
            expect(failing).to_be_visible(timeout=60000)
            say("Approved rules run with no model, on facts measured from the drawing.", 5)
            failing.locator(".head").click()
            page.wait_for_timeout(2000)
            say("The narrow door: marked on the plan, with the quoted requirement and the measured width.", 7)
            page.locator("body").press("a")
            say("The reviewer accepts, edits or dismisses each comment. A dismissal needs a reason.", 5)

            page.goto(f"{base}/#/")
            page.wait_for_selector("a[href^='#/submissions/']")
            page.locator("a[href^='#/submissions/']", has_text="Austin").first.click()
            page.locator("a[href$='/review']").first.click()
            page.wait_for_selector("[role=tab]")
            page.wait_for_timeout(3000)
            look = page.get_by_role("tab", name=F("Look here"))
            if look.count():
                say("A real public drawing set (23 sheets). Much of what a checklist asks is drawn, never written.", 6)
                look.click()
                page.wait_for_selector(".things button")
                say("A picture search proposes places and a second model checks each one: labelled suggestions, never evidence.", 7)
                things = page.locator(".things button:not(.none)")
                for name in ("bed", "stair", "refrigerator"):
                    chosen = things.filter(has_text=re.compile(re.escape(fr.get(name, name)), re.I))
                    if chosen.count():
                        chosen.first.click()
                        page.wait_for_timeout(800)
                        page.locator(".places button").first.click()
                        page.wait_for_timeout(3500)
                say("On two other drawing sets, 82% of the areas shown were right. Not all of them, and the screen says so.", 6)
            page.goto(f"{base}/#/")
            page.wait_for_selector("a[href^='#/submissions/']")
            say("Every design choice was tested against pass marks written first. We kept the misses: docs/RESEARCH_AND_DESIGN.md", 7)
            video = page.video
            context.close()
            target = out / "reviewpulse_demo.webm"
            target.unlink(missing_ok=True)
            Path(video.path()).rename(target)
            browser.close()
        (out / "captions.txt").write_text("".join(f"{s // 60}:{s % 60:02d}  {text}\n" for s, text in marks), encoding="utf-8")
        print("wrote", target, "and captions.txt with the time of each caption")
    finally:
        server.terminate()
        server.wait(timeout=30)
        log.close()


if __name__ == "__main__":
    main()
