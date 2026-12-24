"""Verification uses layout measured in Chromium at two fixed viewports."""
from functools import lru_cache
import os
import sys
from time import perf_counter

from playwright.sync_api import Error as BrowserError, sync_playwright

from .renderer import document
from .schema import Blueprint, Draft

VIEWPORTS = {"desktop": {"width": 1080, "height": 740}, "mobile": {"width": 390, "height": 844}}
MEASURE = """
() => {
  const grid = document.querySelector('.app-grid');
  const style = getComputedStyle(grid);
  const bounds = grid.getBoundingClientRect();
  const regions = Object.fromEntries([...document.querySelectorAll('[data-region]')].flatMap(node => {
    const r = node.getBoundingClientRect();
    return r.width && r.height
      ? [[node.dataset.region,{x:r.left,y:r.top,w:r.width,h:r.height,kind:node.classList.item(1)}]]
      : [];
  }));
  return {regions, viewport:innerWidth, scroll:document.documentElement.scrollWidth,
          content:bounds.width-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight),
          left:bounds.left+parseFloat(style.paddingLeft), gap:parseFloat(style.columnGap)||0};
}
"""


def launch(playwright):
    channel = os.environ.get("SKETCHPROOF_BROWSER_CHANNEL")
    if channel:
        return playwright.chromium.launch(channel=channel)
    try:
        return playwright.chromium.launch()
    except BrowserError:
        if sys.platform == "win32":
            return playwright.chromium.launch(channel="chrome")
        raise


def measure(page, viewport, html):
    page.set_viewport_size(viewport)
    page.set_content(html, wait_until="domcontentloaded")
    return page.evaluate(MEASURE)


@lru_cache(maxsize=48)
def _measure_cached(blueprint_json, draft_json):
    before = perf_counter()
    blueprint = Blueprint.model_validate_json(blueprint_json)
    draft = Draft.model_validate_json(draft_json)
    html = document(blueprint, draft)
    with sync_playwright() as playwright:
        browser = launch(playwright)
        try:
            context = browser.new_context(service_workers="block", offline=True)
            try:
                page = context.new_page()
                readings = {name: measure(page, viewport, html) for name, viewport in VIEWPORTS.items()}
            finally:
                context.close()
        finally:
            browser.close()
    return readings, round((perf_counter() - before)*1000)


def overlaps(regions):
    items = list(regions.items())
    for i, (left_id, left) in enumerate(items):
        for right_id, right in items[i+1:]:
            width = min(left["x"]+left["w"], right["x"]+right["w"]) - max(left["x"], right["x"])
            height = min(left["y"]+left["h"], right["y"]+right["h"]) - max(left["y"], right["y"])
            if width > 2 and height > 2:
                return left_id, right_id
    return None


def evaluate(blueprint: Blueprint, readings: dict) -> list[dict]:
    checks = []
    desktop, mobile = readings["desktop"], readings["mobile"]
    gap = desktop["gap"]
    unit = (desktop["content"] - gap*11)/12

    def add(key, label, passed, detail, viewport="desktop", region_id=None, repair=None):
        checks.append(dict(id=key, title=label, passed=bool(passed), detail=detail,
                           viewport=viewport, region_id=region_id, repair=repair))

    ordered = sorted(blueprint.regions, key=lambda item:(item.row,item.col,item.id))
    for region in ordered:
        observed = desktop["regions"].get(region.id)
        if observed is None:
            add("region-"+region.id, region.label, False, "Required region is missing from the desktop draft.",
                region_id=region.id, repair="place")
            continue
        expected = unit*region.span + gap*(region.span-1)
        expected_left = desktop["left"] + (region.col-1)*(unit+gap)
        known = region.kind == observed["kind"]
        same_x = abs(expected_left-observed["x"]) < 3
        same_width = abs(expected-observed["w"]) < 3
        earlier = [item for item in ordered if item.row < region.row and item.kind != "navigation"
                   and item.id in desktop["regions"]]
        last_earlier_y = max((desktop["regions"][item.id]["y"] for item in earlier), default=-1)
        correct_order = observed["y"] > last_earlier_y + 2 if earlier else True
        if not known:
            detail = f"Expected {region.kind}; browser rendered {observed['kind']}."
        elif not correct_order:
            detail = "The region appears above or alongside a required earlier row."
        elif not same_x:
            detail = f"Expected x={expected_left:.0f}px; measured x={observed['x']:.0f}px."
        else:
            detail = f"Expected {expected:.0f}px · measured {observed['w']:.0f}px."
        add("region-"+region.id, region.label, known and same_x and same_width and correct_order,
            detail, region_id=region.id, repair="place")
    for device, reading in readings.items():
        hit = overlaps(reading["regions"])
        add("overlap-"+device, "No overlapping regions", hit is None,
            "All measured regions are visually separate." if hit is None else f"{hit[0]} overlaps {hit[1]}.",
            device, hit[0] if hit else None)
    mobile_overflow = max(0,mobile["scroll"]-mobile["viewport"])
    add("mobile-overflow","Mobile viewport fit",mobile_overflow<=1,
        f"Page fits within {mobile['viewport']}px." if mobile_overflow<=1
        else f"{mobile_overflow}px horizontal overflow at {mobile['viewport']}px.",
        "mobile", repair="responsive")
    mobile_expected = [region for region in ordered if region.kind != "navigation"]
    mobile_missing = [region for region in mobile_expected if region.id not in mobile["regions"]]
    mobile_positions = [mobile["regions"][r.id]["y"] for r in mobile_expected if r.id in mobile["regions"]]
    mobile_order = all(b > a for a,b in zip(mobile_positions,mobile_positions[1:]))
    add("mobile-order", "Mobile reading order", not mobile_missing and mobile_order,
        f"Missing {', '.join(r.label for r in mobile_missing)}." if mobile_missing
        else "Required sections follow the expected top-to-bottom order." if mobile_order
        else "Visible sections appear in a different order.",
        "mobile", mobile_missing[0].id if mobile_missing else None)
    return checks


def verify(blueprint: Blueprint, draft: Draft) -> dict:
    measurements, elapsed = _measure_cached(blueprint.model_dump_json(), draft.model_dump_json())
    checks = evaluate(blueprint, measurements)
    passed = sum(check["passed"] for check in checks)
    return dict(checks=checks, passed=passed, failed=len(checks)-passed,
                elapsed_ms=elapsed, measurements=measurements)

