"""Records the demonstration as a video with captions, from a copy of the demonstration data (data/demo stays as it was).

    python scripts/prepare_demo.py                 # once, with Ollama running
    python scripts/record_demo.py                  # writes reports/video/reviewpulse_demo.webm and captions.txt
    python scripts/record_demo.py --pace 0.1 --stop-after round2     # a quick rehearsal without any model

The story is one review from start to end: a five sheet submission with planted errors, the findings and the reviewer's
decisions, the correction letter, the applicant's revision and the next round. Then the part where a language model helps
(a drafted rule, checked before a person approves it), and picture search suggestions on a real public set. Every step
happens in the browser while the video runs. Captions are in English, so a narration can be added over them.
"""

from __future__ import annotations

import argparse
import base64
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PORT = 8766
CAPTION_JS = """([step, text, top]) => {
  let box = document.getElementById('demo-caption');
  if (!box) {
    box = document.createElement('div'); box.id = 'demo-caption';
    box.style.cssText = 'position:fixed;left:24px;bottom:128px;max-width:860px;z-index:99999;display:flex;gap:14px;'
      + 'align-items:flex-start;background:rgba(10,24,20,.95);color:#fff;font:500 17px/1.45 Inter,system-ui,sans-serif;'
      + 'padding:14px 20px;border-radius:12px;border-left:5px solid #e08a4a;box-shadow:0 10px 34px rgba(0,0,0,.4);'
      + 'pointer-events:none';
    document.body.appendChild(box);
  }
  box.innerHTML = '';
  if (step) { const s = document.createElement('b'); s.textContent = step;
    s.style.cssText = 'color:#f2b98a;white-space:nowrap;text-transform:uppercase;font-size:13px;letter-spacing:.06em;'
      + 'padding-top:3px';
    box.appendChild(s); }
  const p = document.createElement('span'); p.textContent = text; box.appendChild(p);
  box.style.display = text ? 'flex' : 'none';
  box.style.top = top ? '118px' : 'auto'; box.style.bottom = top ? 'auto' : '128px';
}"""
ACCEPT_REST_JS = """async (pid) => {
  const said = await (await fetch('/api/auth/session')).json();
  const url = `/api/projects/${pid}/correction-list`;
  for (const item of (await (await fetch(url)).json()).items) {
    if (item.review.action !== 'pending') continue;
    const got = await fetch(`${url}/items/${encodeURIComponent(item.key)}`, { method: 'PUT',
      headers: { 'content-type': 'application/json', 'x-rp-csrf': said.csrf }, body: JSON.stringify({ action: 'accept' }) });
    if (!got.ok) return `${item.key}: ${got.status}`;
  }
  return '';
}"""
CARD = """<html><body style="margin:0;height:100vh;display:flex;align-items:center;justify-content:center;background:#0e3b32;
font-family:Inter,system-ui,sans-serif;color:#f7f6f1"><div style="max-width:980px;padding:40px">
<div style="color:#f2b98a;font-size:15px;letter-spacing:.14em;text-transform:uppercase">{kicker}</div>
<h1 style="font-size:40px;line-height:1.2;margin:14px 0 26px">{title}</h1>{body}</div></body></html>"""


class _Stop(Exception):
    """A rehearsal was asked to stop here."""


def main() -> None:
    from playwright.sync_api import expect, sync_playwright

    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, default=ROOT / "data/demo")
    ap.add_argument("--out", type=Path, default=ROOT / "reports/video")
    ap.add_argument("--browser", default="msedge", help="an installed browser channel: msedge or chrome")
    ap.add_argument("--pace", type=float, default=1.0, help="multiply every pause (0.1 for a quick rehearsal)")
    ap.add_argument("--stop-after", default="", choices=("", "review", "round2", "rule"), help="stop after this part")
    args = ap.parse_args()
    out = args.out
    copy = out / "data"
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(args.data, copy)
    login = (args.data / "DEMO_LOGIN.txt").read_text(encoding="utf-8")
    email, password = (re.search(rf"{k}:\s*(\S+)", login).group(1) for k in ("Email", "Password"))
    revision = args.data / "inputs" / "residence" / "residence_atlas_v2.pdf"

    # nothing is read ahead by a model while the video runs: what the video asks of a model, it asks on screen
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "REVIEWPULSE_PREPARE": "off"}
    env.pop("REVIEWPULSE_LLM", None)
    log = (out / "server.log").open("w", encoding="utf-8")
    server = subprocess.Popen([sys.executable, "-m", "reviewpulse.cli", "serve", "--data", str(copy), "--port", str(PORT)],
                              cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{PORT}"
    marks: list[tuple[int, str]] = []
    video = None
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(base, timeout=2)
                break
            except OSError:
                time.sleep(1)
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=args.browser)
            # the first look at the large set after a start loads its 23 sheets (about 15 s): done before the video begins,
            # as on a server that has been running
            warm = browser.new_context()
            first = warm.new_page()
            first.goto(base)
            first.locator("input[type=email]").fill(email)
            first.locator("input[type=password]").fill(password)
            first.locator("form button").first.click()
            first.wait_for_selector("a[href^='#/submissions/']", timeout=120000)
            first.wait_for_load_state("networkidle", timeout=120000)
            warm.close()
            context = browser.new_context(viewport={"width": 1440, "height": 900}, record_video_dir=str(out),
                                          record_video_size={"width": 1440, "height": 900}, accept_downloads=True)
            context.add_init_script("try { localStorage.setItem('reviewpulse.lang', 'en') } catch (e) {}")
            page = context.new_page()
            page.set_default_timeout(90000)
            video = page.video
            started = time.time()

            def pause(seconds: float) -> None:
                page.wait_for_timeout(int(seconds * args.pace * 1000) + 150)

            def say(step: str, text: str, seconds: float = 5.0, top: bool = False) -> None:
                marks.append((round(time.time() - started), f"[{step}] {text}"))
                page.evaluate(CAPTION_JS, [step, text, top])
                if args.pace < 1:                                   # a rehearsal keeps a picture of every caption to check
                    (out / "frames").mkdir(exist_ok=True)
                    page.wait_for_timeout(500)
                    page.screenshot(path=out / "frames" / f"{len(marks):02d}.png")
                pause(seconds)

            def card(kicker: str, title: str, lines: list[str], seconds: float) -> None:
                body = "".join(f'<p style="font-size:21px;line-height:1.55;margin:10px 0;color:#e7efe9">{x}</p>' for x in lines)
                page.set_content(CARD.format(kicker=kicker, title=title, body=body))
                marks.append((round(time.time() - started), f"[card] {title}"))
                pause(seconds)

            def desk(name: str) -> None:
                page.goto("about:blank")      # after a title card, an address that differs only after # loads nothing
                page.goto(f"{base}/#/")
                page.wait_for_selector("a[href^='#/submissions/']")
                page.locator("a[href^='#/submissions/']", has_text=name).first.click()
                page.locator("a[href$='/review']").first.click()
                page.wait_for_selector("[role=tab]")
                page.wait_for_timeout(2000)

            def item(rule: str):
                return page.locator("li.item").filter(has=page.locator(".head em", has_text=f"{rule}]"))

            def show(rule: str):
                one = item(rule)
                if one.locator(".head").get_attribute("aria-expanded") != "true":
                    one.locator(".head").click()
                page.wait_for_timeout(1100)
                return one

            def drawn() -> None:
                """Waits until the drawing under the marks has arrived: a turned sheet's picture takes longer the first time."""
                page.wait_for_load_state("networkidle")
                page.wait_for_timeout(900)

            def sheet(number: int) -> None:
                page.locator(".filmstrip button").nth(number - 1).click()
                drawn()

            def whole() -> None:
                page.locator("body").press("Escape")
                page.wait_for_timeout(500)

            try:
                # -- opening ----------------------------------------------------------------------------------------
                card("ReviewPulse", "A desk for the person who has to sign off a building plan",
                     ["The tool reads the drawings, measures them and points. <b>The reviewer decides.</b>",
                      "No language model ever decides whether a plan passes.",
                      "The office, the people and the projects with planted errors are made up."], 8)
                page.goto(base)
                page.wait_for_selector("input[type=password]")
                page.locator("input[type=email]").fill(email)
                page.locator("input[type=password]").fill(password)
                page.locator("form button").first.click()
                page.wait_for_selector("a[href^='#/submissions/']")
                say("1 Intake", "The reviewer's work list. Progress counts reviewed requirements, never a compliance score.", 5)

                # -- round 1 ----------------------------------------------------------------------------------------
                desk("Agadir")
                for n in (2, 3, 4, 5, 1):                            # every sheet's picture is fetched before it is spoken of
                    sheet(n)
                say("1 Intake", "Five villa sheets in one PDF, with errors planted on four of them. Sheet 3 has none: it is "
                                "the control.", 5)
                sheet(2)
                pause(3)
                sheet(5)
                say("1 Intake", "Sheets 2 and 5 are turned, and sheet 2 is at another scale. The checks must not depend on "
                                "that.", 5)
                sheet(1)
                page.get_by_role("button", name="What was read", exact=True).click()
                say("Behind", "Lines and text become walls, doors, windows, rooms and routes. A small trained drawing model "
                              "helps find the walls. The scale comes from the written dimensions.", 9, top=True)
                page.get_by_role("button", name="Corrections", exact=True).first.click()
                say("2 Findings", "The built in checks are plain programs: no language model. Each finding says where, what "
                                  "was measured, and what is required.", 6)
                show("C-T1")
                say("2 Findings", "Looks fine at a glance. Followed room by room, Chambre 3 has no way out except through "
                                  "the bathroom. The route is drawn.", 8)
                show("C-T5")
                say("2 Findings", "The walk to the exit, measured around the walls: 24.25 m where at most 15 m is allowed.", 8)
                show("K-A2")
                say("2 Findings", "The drawing says 6.20 m. It is drawn 6.50 m. Trust the written figure and you never see "
                                  "it.", 8)
                show("K-X1")
                say("2 Findings", "Door P6: 0.85 m on the plan, 0.95 m in the door table. Two parts of one set disagree.", 6)
                show("C-V2")
                say("2 Findings", "A wide window nobody can escape through: its height, 0.80 m, is only in the table. At "
                                  "least 1.00 m is required.", 8)
                show("C-D1")
                say("2 Findings", "A door under 0.80 m on sheet 2: a turned page at another scale.", 6)
                whole()
                sheet(3)
                say("2 Findings", "Sheet 3, the control: no finding on it.", 5)
                sheet(1)

                # -- decisions --------------------------------------------------------------------------------------
                one = show("C-T1")
                say("3 Decide", "Nothing is sent without the reviewer: accept, rewrite, or dismiss with a reason.", 4)
                one.get_by_role("button", name=re.compile("^Accept")).click()
                page.wait_for_timeout(900)
                one = show("C-T5")
                say("3 Decide", "Here the reviewer sees more than the tool: the shortest route from Chambre 2 runs through "
                                "the garage.", 7)
                one.get_by_role("button", name=re.compile("^Edit")).click()
                one.get_by_role("textbox", name="Comment wording").fill(
                    "Chambre 3 is 24.25 m from the exit and Chambre 2 17.79 m; at most 15.00 m is allowed. The route measured "
                    "for Chambre 2 crosses the garage: show an exit route through the circulation.")
                say("3 Decide", "The comment is rewritten in the reviewer's own words.", 5)
                one.get_by_role("button", name="Save my wording").click()
                page.wait_for_timeout(1200)
                one = show("K-P1")
                one.get_by_role("button", name=re.compile("^Dismiss")).click()
                one.get_by_role("textbox", name=re.compile("^Why is this not a correction")).fill("No brief with required room areas was submitted for this project.")
                say("3 Decide", "A dismissal needs a reason, and stays on record.", 4)
                one.get_by_role("button", name="Dismiss it").click()
                page.wait_for_timeout(1200)
                for rule in ("C-D2", "K-A2"):
                    one = show(rule)
                    one.get_by_role("button", name=re.compile("^Accept")).click()
                    expect(item(rule).locator(".head .decided")).to_be_visible(timeout=30000)
                # the rest would be the same two clicks each: they are accepted off screen, and the caption says so
                pid = re.search(r"submissions/([0-9a-f]+)", page.url).group(1)
                failed = page.evaluate(ACCEPT_REST_JS, pid)
                if failed:
                    raise RuntimeError(f"accepting the other comments failed: {failed}")
                page.reload()
                page.wait_for_selector("[role=tab]")
                page.wait_for_timeout(2000)
                say("3 Decide", "The other comments are accepted the same way (off screen here).", 4)

                # -- the letter -------------------------------------------------------------------------------------
                whole()
                page.get_by_role("button", name="Sign off and export").click()
                say("4 Send", "Sign off by discipline, then export the letter, the marked drawings or the record.", 6)
                page.goto(f"{base}/api/projects/{pid}/correction-list?format=html")
                page.wait_for_timeout(1000)
                say("4 Send", "The correction letter: numbered comments, each with its requirement, finding and sheet.", 5)
                page.mouse.wheel(0, 700)
                pause(4)
                marked = context.request.get(f"{base}/api/projects/{pid}/correction-list.pdf").body()
                import pymupdf

                with pymupdf.open(stream=marked, filetype="pdf") as doc:
                    png = base64.b64encode(doc[0].get_pixmap(dpi=130).tobytes("png")).decode()
                page.set_content('<body style="margin:0;background:#2b2f2e"><img style="width:100vw;height:100vh;'
                                 f'object-fit:contain" src="data:image/png;base64,{png}"></body>')
                say("4 Send", "And the applicant's own PDF, with a numbered cloud at each place.", 7)
                if args.stop_after == "review":
                    raise _Stop

                # -- round 2 ----------------------------------------------------------------------------------------
                page.goto(f"{base}/#/submissions/{pid}")
                page.wait_for_selector("input[type=file]", state="attached")
                say("5 Revision", "The applicant sends revision B: much repaired, some left, sheet 5 unchanged, one new "
                                  "fault.", 6)
                page.locator("input[type=file]").first.set_input_files(str(revision))
                expect(page.locator(".card.job").first).to_be_visible(timeout=60000)
                say("Behind", "All five sheets are read again from the PDF: walls, openings, rooms, written dimensions and "
                              "the door tables. Then the same checks run.", 12)
                say("Behind", "Missing evidence is never a pass: a check that cannot read what it needs says it was not "
                              "evaluated.", 10)
                expect(page.locator(".card.job")).to_have_count(0, timeout=600000)
                page.locator("a[href$='/review']").first.click()
                page.wait_for_selector("[role=tab]")
                page.get_by_role("tab", name=re.compile("^Resubmission")).click()
                say("5 Revision", "The comments of round 1 were kept. Each is now answered against the new drawings.", 4)
                page.get_by_role("button", name="Check the comments against the new drawings").click()
                answers = page.locator(".resubmission .item.answer")
                expect(answers.first).to_be_visible(timeout=600000)
                pause(1)
                say("Behind", "A comment written by a check is answered by running that check again. A comment the reviewer "
                              "rewrote is compared as text and left to them.", 9)
                say("5 Revision", "Open points come first: not addressed, or changed and still failing.", 5)
                unsure = answers.filter(has_text="Cannot tell").first
                if unsure.count():
                    unsure.scroll_into_view_if_needed()
                    say("5 Revision", "When it cannot be sure, it says so and tells the reviewer what to look at.", 7)
                solved = answers.filter(has_text="Looks resolved").first
                solved.scroll_into_view_if_needed()
                say("Behind", "\"Looks resolved\" needs the check to pass on at least as many things as before. In 40 test "
                              "pairs it was never said of an error still there (0 of 122 comments).", 9)
                page.get_by_role("tab", name=re.compile("^Corrections")).click()
                page.wait_for_timeout(1500)
                if item("P-5").count():
                    show("P-5")
                    say("5 Revision", "The checks also run fresh on revision B and find the new fault: a door with no tag.", 6)
                if args.stop_after == "round2":
                    raise _Stop

                # -- the model's part -------------------------------------------------------------------------------
                card("Where a language model helps", "The office's own requirements become checks, with barriers around "
                     "the model",
                     ["1. The model may only <b>propose</b> a measured rule, from the sentence and what the plan provides.",
                      "2. The proposal is compared with the sentence: numbers, units, direction, what is measured.",
                      "3. The reviewer judges made up cases <b>before</b> seeing the rule's answers, then approves.",
                      "In our test on 301 checklist lines, the automatic comparison (step 2) cut bad rules from 12 to 2, with no right "
                      "rule lost."],
                     11)
                desk("Rabat")
                page.get_by_role("tab", name=re.compile("^Requirements")).click()
                clause = page.locator(".item.clause").filter(
                    has=page.locator(".cid", has_text=re.compile(r"^Art\. 6\.1$")))
                clause.locator(".head").click()
                page.wait_for_timeout(2000)
                clause.locator(".wording").scroll_into_view_if_needed()
                say("6 New rule", "Art. 6.1, written in French: every door is at least 0.80 m wide. The proposal is shown "
                                  "in words, unapproved.", 6)
                second = clause.get_by_role("button", name="Get a second reading")
                if second.count():
                    second.scroll_into_view_if_needed()
                    say("6 New rule", "A second, separate reading looks for what the rule gets wrong. It runs on this "
                                      "laptop.", 3)
                    second.click()
                approve = clause.get_by_role("button", name="Approve this check")
                expect(approve).to_be_visible(timeout=240000)
                if clause.locator(".confirm input[type=checkbox]").count():
                    clause.locator(".confirm input[type=checkbox]").scroll_into_view_if_needed()
                    say("6 New rule", "A small model's notes: some miss the point. They approve nothing. The reviewer must "
                                      "read them before approving.", 7)
                    clause.locator(".confirm input[type=checkbox]").check()
                worked = clause.locator(".worked")
                asked = worked.locator("li:has(fieldset)")
                expect(asked.first).to_be_visible(timeout=60000)
                asked.first.scroll_into_view_if_needed()
                say("Behind", "Worked cases, made by a program below, at and above each limit. The reviewer answers first.", 7)
                for k in range(asked.count()):
                    asked.nth(k).scroll_into_view_if_needed()
                    asked.nth(k).get_by_label("Nothing to correct", exact=True).check()
                    page.wait_for_timeout(500)
                say("6 New rule", "Suppose the answers are careless: nothing to correct, everywhere.", 3)
                check = worked.get_by_role("button", name="Compare with the check")
                check.scroll_into_view_if_needed()
                check.click()
                alert = worked.get_by_role("alert")
                expect(alert).to_be_visible(timeout=60000)
                alert.scroll_into_view_if_needed()
                say("6 New rule", "Rule and reviewer disagree, so it cannot be approved. A wrong rule is stopped the same "
                                  "way.", 6)
                for k in range(asked.count()):
                    if "differs" in (asked.nth(k).get_attribute("class") or ""):
                        asked.nth(k).scroll_into_view_if_needed()
                        asked.nth(k).get_by_label("Needs a correction", exact=True).check()
                        page.wait_for_timeout(700)
                check.scroll_into_view_if_needed()
                check.click()
                expect(worked.get_by_role("status")).to_be_visible(timeout=60000)
                worked.get_by_role("status").scroll_into_view_if_needed()
                say("6 New rule", "Judged with care, they agree. Changed answers stay on record.", 4)
                approve.scroll_into_view_if_needed()
                approve.click()
                expect(page.get_by_role("heading", name="Covered by an approved check")).to_be_visible(timeout=60000)
                say("6 New rule", "Approved in the reviewer's name. From now on it runs without any language model.", 4)
                page.get_by_text("Let the tool propose measured checks").first.click()
                page.get_by_role("button", name="Run the approved checks").click()
                page.wait_for_timeout(1500)
                expect(page.locator(".floating")).to_have_count(0, timeout=300000)
                page.get_by_role("tab", name=re.compile("^Corrections")).click()
                failing = page.locator(".item.bad").first
                expect(failing).to_be_visible(timeout=60000)
                failing.locator(".head").click()
                page.wait_for_timeout(1500)
                say("6 New rule", "The approved rule finds the narrow door, quotes the French requirement and shows the "
                                  "width.", 7)
                if args.stop_after == "rule":
                    raise _Stop

                # -- the real set -----------------------------------------------------------------------------------
                desk("Austin")
                look = page.get_by_role("tab", name="Look here")
                if look.count():
                    say("7 Real set", "A real public set of 23 sheets. Much of what a checklist asks is drawn, never "
                                      "written.", 6)
                    look.click()
                    page.wait_for_selector(".things button")
                    say("7 Real set", "A picture search proposes places and a second model checks each: labelled "
                                      "suggestions, never evidence, never a verdict.", 7)
                    things = page.locator(".things button:not(.none)")
                    for name in ("bed", "stair", "refrigerator"):
                        chosen = things.filter(has_text=re.compile(name, re.I))
                        if chosen.count():
                            chosen.first.click()
                            page.wait_for_timeout(700)
                            page.locator(".places button").first.click()
                            pause(3.5)
                    say("7 Real set", "On two other drawing sets, 82% of the areas shown were right. Not all of them, and "
                                      "the screen says so.", 6)

                # -- close ------------------------------------------------------------------------------------------
                card("How we know", "Pass marks written before the tests, and the misses kept",
                     ["Round 2: of 122 comments whose error was still there, none was called resolved. Repaired ones were "
                      "recognised 83% of the time (15% before).",
                      "Building this demonstration exposed faults with turned tables, extra captions and round 2 answers. "
                      "All three were fixed and measured before and after.",
                      "Not proven: no plan reviewer has used it, and the plans with planted errors come from our own "
                      "generator.",
                      "The full record: docs/RESEARCH_AND_DESIGN.md"], 12)
            except _Stop:
                pass
            except Exception:
                page.screenshot(path=out / "failed.png")          # what was on the screen when a step failed
                raise
            context.close()
            target = out / "reviewpulse_demo.webm"
            target.unlink(missing_ok=True)
            Path(video.path()).rename(target)
            browser.close()
        (out / "captions.txt").write_text("".join(f"{s // 60}:{s % 60:02d}  {text}\n" for s, text in marks), encoding="utf-8")
        print("wrote", target, "and captions.txt; the last caption starts at", f"{marks[-1][0] // 60}:{marks[-1][0] % 60:02d}")
    finally:
        server.terminate()
        server.wait(timeout=30)
        log.close()


if __name__ == "__main__":
    main()
