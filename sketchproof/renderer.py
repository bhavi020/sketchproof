"""A single, typed component tree feeds the verifier and editable React export."""
from dataclasses import dataclass
from html import escape
import json

from .schema import Blueprint, Draft

VOID = {"input"}


@dataclass
class Element:
    tag: str
    attrs: dict[str, str]
    children: tuple

    def markup(self, react=False, level=0):
        aliases = {"class": "className", "for": "htmlFor"}
        if react:
            attrs = "".join(f" {aliases.get(k, k)}={{{json.dumps(v, ensure_ascii=False)}}}"
                            for k, v in self.attrs.items())
        else:
            attrs = "".join(f' {k}="{escape(v, quote=True)}"' for k, v in self.attrs.items())
        pad = "  " * level if react else ""
        if self.tag in VOID:
            return f"{pad}<{self.tag}{attrs}{' />' if react else '>'}"
        if not react:
            inside = "".join(child.markup() if isinstance(child, Element) else escape(str(child))
                             for child in self.children)
            return f"<{self.tag}{attrs}>{inside}</{self.tag}>"
        if len(self.children) == 1 and isinstance(self.children[0], str):
            inside = "{" + json.dumps(self.children[0], ensure_ascii=False) + "}"
            return f"{pad}<{self.tag}{attrs}>{inside}</{self.tag}>"
        lines = [child.markup(True, level+1) if isinstance(child, Element)
                 else "  "*(level+1) + "{" + json.dumps(str(child), ensure_ascii=False) + "}"
                 for child in self.children]
        return "\n".join([f"{pad}<{self.tag}{attrs}>", *lines, f"{pad}</{self.tag}>"])


def el(tag, *children, cls="", **attrs):
    if cls:
        attrs["class"] = cls
    return Element(tag, attrs, children)


def tile(region, mode):
    label = region.label
    key = region.id
    kind = region.kind
    if kind == "navigation":
        menu = [("◫","Overview"),("↗","Analytics"),("▤","Transactions"),("◉","Customers"),("⚙","Settings")]
        return (
            el("div", el("span", "✦", cls="logomark"), el("b", "Northstar"), cls="brand"),
            el("p", "WORKSPACE", cls="menu-label"),
            *(el("div", el("span", icon), title, cls="nav-item"+(" active" if i == 0 else ""))
              for i, (icon,title) in enumerate(menu)),
            el("div", el("span", "AD", cls="avatar"), el("div", el("b","Alex Davis"), el("small","Pro workspace")), cls="profile"),
        )
    if kind == "header":
        description = "Here’s what’s happening with your store." if mode == "dashboard" else "Workspace"
        return (el("div", el("p", "WORKSPACE / ANALYTICS", cls="kicker") if mode == "dashboard" else el("p", "WORKSPACE", cls="kicker"),
                   el("h1",label),el("p",description,cls="summary")),
                el("div", "Last 30 days ▾" if mode=="dashboard" else "Overview", cls="date-pill"))
    if kind == "metric":
        values = {"revenue":("$48,240","+12.8%"), "orders":("1,284","+8.2%"), "conversion":("3.64%","+0.6%")}
        amount, change = values.get(key,("—",""))
        return (el("p",label,cls="section-label"),el("strong",amount,cls="amount"),el("span",change,cls="trend"))
    if kind == "chart":
        bars = [41,55,48,71,59,81,69,88,77,97,83,94]
        return (
            el("div",el("h2",label),el("span","Revenue",cls="chart-key"),cls="row"),
            el("div",el("div",*(el("small",n) for n in ("$12k","$9k","$6k","$3k","$0")),cls="axis"),
               el("div",*(el("div", cls=f"bar b{height}") for height in bars),cls="bars", **{"aria-label":"Revenue bar chart"}),cls="plot"),
            el("div",*(el("span",x) for x in ("Jul 01","Jul 07","Jul 14","Jul 21","Jul 28")),cls="chart-dates"),
        )
    if kind == "activity":
        items = (("↙","New order","Ava Thompson"),("✦","Payment received","Noah Williams"),("↗","New customer","Taylor Chen"))
        return (el("h2",label),*(el("div",el("span",icon,cls="activity-icon"),
                                   el("div",el("b",title),el("small",detail)),cls="activity-row") for icon,title,detail in items))
    if kind == "table":
        records = (("#1052","Ava Thompson","$128.00"),("#1051","Noah Williams","$94.00"),("#1050","Taylor Chen","$210.00"))
        return (el("h2",label),el("table",
                el("thead",el("tr",*(el("th",title,scope="col") for title in ("Order","Customer","Total")))),
                el("tbody",*(el("tr",*(el("td",value) for value in record)) for record in records))))
    if kind == "hero":
        return (el("p","ORBIT STUDIO",cls="kicker"),el("h2",label),el("p","A focused workspace for teams who build together.",cls="summary"),
                el("a","Explore features",href="#features",cls="cta"))
    if kind == "form":
        return (el("h2",label),el("p","Share the details of what you need.",cls="summary"),
                *(el("label",name,el("input",type=field_type,placeholder=hint),cls="field")
                  for name,field_type,hint in (("Name","text","Your name"),("Work email","email","name@example.com"),("Request","text","Tell us what you need"))),
                el("button","Preview request",type="button",cls="cta"))
    if kind == "footer":
        return (el("b",label),el("span","Design prototype",cls="summary"))
    subtitle = "Our team will review your request and follow up with the next steps." if kind == "panel" else "Make work clear, organized, and easy to share."
    return (el("h2",label),el("p",subtitle,cls="summary"))


def tree(blueprint: Blueprint, draft: Draft):
    regions = sorted(draft.regions, key=lambda item: (item.row, item.col, item.id))
    last_row = max(region.row for region in regions)
    return el("main", *(
        el("aside" if area.kind=="navigation" else "header" if area.kind=="header" else "section",
           *tile(area, blueprint.mode),
           cls=f"region {area.kind} column-{area.col} row-{area.row} span-{area.span}"
               + (f" end-{last_row+1}" if area.kind=="navigation" and last_row>1 else ""),
           **{"data-region":area.id, "aria-label":area.label, "id":area.id})
        for area in regions
    ), cls="app-grid" + (" fixed-mobile" if draft.mobile_fixed_width else ""))


def document(blueprint, draft):
    return (
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; img-src data:;">'
        f'<title>{escape(blueprint.title)}</title><style>{CSS}</style><body>{tree(blueprint,draft).markup()}</body></html>'
    )


def react_source(blueprint, draft):
    return 'import React from "react";\nimport "./styles.css";\n\nexport default function App() {\n  return (\n' + tree(blueprint,draft).markup(True,2) + '\n  );\n}\n'


CSS = """
:root{color:#1c2732;background:#f3f5f7;font:14px/1.45 Inter,"Segoe UI",system-ui,sans-serif;color-scheme:light}
*{box-sizing:border-box}
body{margin:0;overflow-wrap:anywhere}
h1,h2,p{margin:0}
.app-grid{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:15px;padding:22px;max-width:1450px;margin:auto;align-items:stretch;min-height:100vh}
.region{min-width:0;min-height:60px;padding:17px;background:white;border:1px solid #e2e7ea;border-radius:12px}
.navigation{border-color:#142b28;background:#142b28;color:#ecf6f1;padding:17px 10px;display:flex;flex-direction:column}
.brand,.profile{display:flex;gap:8px;align-items:center;min-width:0}
.brand{font-size:18px;letter-spacing:-.055em;line-height:1.2;margin:2px 0 39px}
.logomark{background:#bbebd0;color:#153428;height:26px;width:26px;flex:none;display:grid;place-items:center;border-radius:7px}
.menu-label{font-size:9px;letter-spacing:.13em;color:#b5c9be;margin:0 5px 10px}
.nav-item{display:flex;gap:7px;align-items:center;min-height:35px;padding:4px 6px;margin:2px 0;color:#bdcfc5;font-size:12px}
.nav-item.active{background:#314d44;color:#fff;border-radius:6px}
.profile{margin-top:auto;padding-top:20px;font-size:11px}
.profile small,.activity-row small{display:block;color:#60737c;font-size:11px;font-weight:400}
.profile small{color:#bed0c6}
.avatar{background:#b6e6ca;color:#18402e;border-radius:50%;padding:5px;font-size:10px;font-weight:750}
.header{display:flex;align-items:center;justify-content:space-between;gap:12px;background:transparent;border:0;padding:7px 1px 4px}
h1{font-size:clamp(26px,3.3vw,41px);line-height:1.1;letter-spacing:-.055em;margin:4px 0}
h2{font-size:17px;letter-spacing:-.025em;line-height:1.2}
.kicker{color:#47675b;font-size:9px;font-weight:740;letter-spacing:.14em}
.summary{color:#51636c;font-size:13px;margin-top:5px}
.date-pill{padding:8px 10px;background:white;border:1px solid #e0e6e4;border-radius:7px;white-space:nowrap;font-size:11px}
.metric{display:grid;align-content:start;gap:6px;min-height:107px}
.section-label{font-weight:640;color:#52656e;font-size:12px}
.amount{font-size:29px;line-height:1.1;letter-spacing:-.055em}
.trend{color:#206146;background:#dff3e8;width:max-content;font-size:10px;font-weight:750;padding:2px 6px;border-radius:7px}
.row{display:flex;justify-content:space-between;align-items:center;gap:7px}
.chart{min-height:235px}.chart-key{font-size:10px;color:#416e58}.chart-key:before{content:"";display:inline-block;width:7px;height:7px;border-radius:2px;background:#43a77b;margin-right:5px}
.plot{height:155px;display:flex;gap:8px;margin-top:16px}
.axis{display:flex;flex-direction:column;justify-content:space-between;color:#667981}
.bars{flex:1;min-width:0;display:flex;align-items:end;gap:4%;padding:0 5px;border-bottom:1px solid #e1e8e6;background:repeating-linear-gradient(to top,#e9edec 0 1px,transparent 1px 25%)}
.bar{flex:1;background:#80c7a4;border-radius:3px 3px 0 0}.bar:nth-child(3n){background:#369268}
.chart-dates{display:flex;justify-content:space-between;margin:7px 0 0 25px;color:#60737b;font-size:9px;gap:2px}
.activity-row{display:flex;align-items:center;gap:7px;padding:9px 0;border-bottom:1px solid #e9edec;font-size:11px}
.activity-row:last-child{border:0}.activity-icon{flex:none;background:#edf4ef;color:#397652;display:grid;place-items:center;width:24px;height:24px;border-radius:7px}
table{border-collapse:collapse;width:100%;margin-top:11px;font-size:12px}th,td{padding:7px 6px;text-align:left;border-bottom:1px solid #e6ece9}th{color:#576a75}
.hero{display:grid;align-content:center;gap:8px;min-height:250px;padding:28px;background:#e5f2ec}.hero h2{font-size:clamp(29px,5vw,62px);max-width:670px;letter-spacing:-.06em}
.feature,.panel{min-height:120px}.form{display:grid;align-content:start;gap:10px;min-height:325px}.field{display:grid;gap:5px;font-weight:650;font-size:12px}
.field input{padding:9px;border:1px solid #b8c8c0;border-radius:6px;font:inherit;width:100%}
.cta{width:max-content;border:0;border-radius:7px;background:#204b39;color:white;padding:8px 12px;text-decoration:none;font:inherit}
.footer{display:flex;justify-content:space-between;gap:8px;align-items:center}
"""
CSS += "".join(f".column-{i}{{grid-column-start:{i}}}.span-{i}{{grid-column-end:span {i}}}" for i in range(1,13))
CSS += "".join(f".row-{i}{{grid-row-start:{i}}}" for i in range(1,17))
CSS += "".join(f".end-{i}{{grid-row-end:{i}}}" for i in range(3,18))
CSS += "".join(f".b{i}{{height:{i}%}}" for i in (41,55,48,71,59,81,69,88,77,97,83,94))
CSS += """
@media(max-width:640px){
  .app-grid{display:flex;flex-direction:column;padding:14px;gap:10px}
  .app-grid.fixed-mobile{min-width:560px}
  .navigation{display:none}
  .header{align-items:flex-start}
  .date-pill{white-space:normal}
  .metric{min-height:88px}
}
"""

