"""Original fixtures. Only the sample's draft contains intentional defects."""
from .schema import Blueprint, Box, Draft, Region

W, H = 900, 660


def node(key, kind, label, row, col, span, coordinates):
    x, y, width, height = coordinates
    return Region(id=key, kind=kind, label=label, row=row, col=col, span=span,
                  box=Box(x=x/W, y=y/H, w=width/W, h=height/H))


SAMPLES = {
    "dashboard": Blueprint(title="Northstar dashboard", mode="dashboard", regions=[
        node("navigation", "navigation", "Navigation", 1, 1, 2, (31, 34, 139, 593)),
        node("header", "header", "Overview", 1, 3, 10, (192, 34, 675, 80)),
        node("revenue", "metric", "Revenue", 2, 3, 3, (192, 136, 202, 93)),
        node("orders", "metric", "Orders", 2, 6, 3, (415, 136, 202, 93)),
        node("conversion", "metric", "Conversion", 2, 9, 4, (639, 136, 228, 93)),
        node("chart", "chart", "Revenue trend", 3, 3, 7, (192, 251, 438, 200)),
        node("activity", "activity", "Activity", 3, 10, 3, (652, 251, 215, 200)),
        node("transactions", "table", "Recent transactions", 4, 3, 10, (192, 473, 675, 154)),
    ]),
    "landing": Blueprint(title="Orbit landing page", mode="landing", regions=[
        node("header", "header", "Orbit Studio", 1, 1, 12, (34, 39, 832, 72)),
        node("hero", "hero", "Make more room for good work", 2, 1, 12, (34, 130, 832, 230)),
        node("features", "feature", "Built for teams", 3, 1, 6, (34, 385, 401, 133)),
        node("tools", "feature", "All your work in one place", 3, 7, 6, (459, 385, 407, 133)),
        node("footer", "footer", "Orbit Studio", 4, 1, 12, (34, 544, 832, 78)),
    ]),
    "form": Blueprint(title="Fieldwork request form", mode="form", regions=[
        node("header", "header", "Fieldwork", 1, 1, 12, (35, 42, 830, 78)),
        node("form", "form", "Send a request", 2, 1, 8, (35, 147, 519, 408)),
        node("panel", "panel", "What happens next?", 2, 9, 4, (579, 147, 286, 240)),
        node("footer", "footer", "Fieldwork support", 3, 1, 12, (35, 581, 830, 47)),
    ]),
}

INFO = {
    "dashboard": ("Dashboard", "8 regions", "A product analytics dashboard with a chart and activity."),
    "landing": ("Landing page", "5 regions", "A hero, a feature grid, and a footer."),
    "form": ("Request form", "4 regions", "A labeled form with an adjacent help panel."),
}


def initial_draft(blueprint: Blueprint, *, sample: bool = False) -> Draft:
    failing_span = {"dashboard": "chart", "landing": "hero", "form": "form"}[blueprint.mode] if sample else None
    adjusted = [
        region.model_copy(update={"span": max(1, region.span - 2)}) if region.id == failing_span else region
        for region in blueprint.regions
        if not (sample and blueprint.mode == "dashboard" and region.id == "transactions")
    ]
    return Draft(regions=adjusted, mobile_fixed_width=sample and blueprint.mode == "dashboard")

