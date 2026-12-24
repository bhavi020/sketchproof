"""Run the real UI workflow and capture the interview screenshots."""
from argparse import ArgumentParser
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from sketchproof.verify import launch

parser = ArgumentParser()
parser.add_argument("--base", default="http://127.0.0.1:8774")
parser.add_argument("--screenshots", type=Path, required=True)
args = parser.parse_args()
args.screenshots.mkdir(parents=True,exist_ok=True)

with sync_playwright() as playwright:
    browser = launch(playwright)
    context = browser.new_context(viewport={"width":1680,"height":1000},device_scale_factor=1)
    page = context.new_page()
    errors = []
    page.on("pageerror",lambda error: errors.append(str(error)))
    page.goto(args.base,wait_until="domcontentloaded")
    expect(page.get_by_role("heading",name="Northstar dashboard")).to_be_visible(timeout=20000)
    expect(page.get_by_text("4 checks need review",exact=True)).to_be_visible()
    expect(page.frame_locator("iframe").get_by_role("heading",name="Overview")).to_be_visible()
    page.screenshot(path=args.screenshots/"SketchProof-01-Workspace.png",animations="disabled")

    issue = page.get_by_role("button",name="Mobile viewport fit",exact=False)
    issue.click()
    expect(page.get_by_role("button",name="Mobile",exact=True)).to_have_attribute("aria-pressed","true")
    page.get_by_role("button",name="Desktop",exact=True).click()
    page.get_by_role("button",name="Run verified repair").click()
    expect(page.get_by_text("All checks passed",exact=True)).to_be_visible(timeout=20000)
    expect(page.get_by_text("Revision kept · 4 checks fixed",exact=True)).to_be_visible()
    page.get_by_role("button",name="Compare drafts",exact=True).click()
    expect(page.get_by_text("Baseline · Draft 1",exact=True)).to_be_visible()
    expect(page.get_by_text("Selected · Draft 2",exact=True)).to_be_visible()
    compare = page.get_by_role("dialog",name="Compare drafts")
    expect(compare.frame_locator('iframe[title="Draft 1 desktop React preview"]').get_by_role("heading",name="Overview")).to_be_visible()
    expect(compare.frame_locator('iframe[title="Draft 2 desktop React preview"]').get_by_role("heading",name="Recent transactions")).to_be_visible()
    page.screenshot(path=args.screenshots/"SketchProof-02-Verified-Revision.png",animations="disabled")
    page.get_by_role("button",name="Close",exact=True).click()

    page.get_by_role("button",name="Mobile",exact=True).click()
    expect(page.get_by_role("button",name="Mobile",exact=True)).to_have_attribute("aria-pressed","true")
    page.get_by_role("button",name="Zoom out",exact=True).click()
    page.get_by_role("button",name="Zoom out",exact=True).click()
    expect(page.frame_locator("iframe").get_by_role("heading",name="Overview")).to_be_visible()
    page.screenshot(path=args.screenshots/"SketchProof-03-Mobile-Preview.png",animations="disabled")
    page.get_by_role("button",name="View source",exact=True).click()
    expect(page.get_by_role("dialog",name="React source").locator("code")).to_contain_text("export default function App")
    page.get_by_role("button",name="Close",exact=True).click()
    with page.expect_download(timeout=20000) as download:
        page.get_by_role("button",name="Export React",exact=True).click()
    assert download.value.suggested_filename == "northstar-dashboard.zip"
    download.value.save_as(args.screenshots / "SketchProof-Example-React.zip")

    page.get_by_role("button",name="Upload sketch",exact=True).click()
    page.get_by_label("Sketch image").set_input_files(Path("sketchproof/assets/form.png"))
    page.get_by_role("button",name="Analyze sketch",exact=True).click()
    expect(page.get_by_role("heading",name="Untitled sketch")).to_be_visible(timeout=15000)
    page.get_by_role("button",name="Generate draft",exact=True).click()
    expect(page.frame_locator("iframe").get_by_role("region").first).to_be_visible(timeout=20000)

    assert not errors, errors
    print("Browser demo passed: sample, verification, repair, comparison, mobile, React source and export, and image upload.")
    context.close()
    browser.close()

