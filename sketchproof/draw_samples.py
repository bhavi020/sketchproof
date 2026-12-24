"""Create original, reproducible wireframe fixtures from the sample layouts."""
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFont

from .samples import H, SAMPLES, W


def font(size, pen=False):
    options = (
        ["C:/Windows/Fonts/segoepr.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf"]
        if pen else ["C:/Windows/Fonts/consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    )
    for candidate in options:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default(size=size)


def sketch(blueprint, path):
    image = Image.new("RGB", (W, H), "#f5f1e8")
    draw = ImageDraw.Draw(image)
    rng = Random(41)
    pencil = "#565d69"
    faint = "#8a8b93"
    for y in range(13, H, 13):
        for x in range(13, W, 13):
            draw.point((x, y), fill="#c2bbaa")
    for region in blueprint.regions:
        box = region.box
        x, y, w, h = (round(box.x*W), round(box.y*H), round(box.w*W), round(box.h*H))
        outline = [(x, y+2), (x+w-2, y), (x+w, y+h-2), (x+2, y+h), (x, y+2)]
        draw.line(outline, width=2, fill=pencil)
        if h > 90:
            draw.line([(x+2, y+1), (x+w-4, y+2)], width=1, fill=faint)
        draw.text((x+13,y+10), region.label, font=font(22 if w>170 else 17, True), fill=pencil)
        if region.kind == "chart":
            left, top, bottom = x+34, y+60, y+h-27
            draw.line([(left,top),(left,bottom),(x+w-25,bottom)], fill=faint, width=2)
            values = [37,61,49,84,74,103,91,129,111,142]
            points = [(left+12+i*(w-82)/9, bottom-value*.75) for i,value in enumerate(values)]
            draw.line(points, fill="#596687", width=3)
            for px, py in points:
                draw.ellipse((px-3,py-3,px+3,py+3), fill="#596687")
        elif region.kind in {"navigation", "activity", "table", "form", "panel", "hero", "feature"}:
            limit = 7 if region.kind == "navigation" else 5 if region.kind == "form" else 3
            spacing = min(42,max(21,(h-50)//(limit+1)))
            for i in range(limit):
                yy = y+54+spacing*i
                if yy > y+h-15:
                    break
                start = x+14
                if region.kind in {"navigation","activity"}:
                    draw.ellipse((start, yy-5, start+7, yy+2), outline=faint, width=1)
                    start += 14
                length = int(w*rng.uniform(.3,.62))
                draw.line([(start,yy),(start+length,yy+rng.choice((-1,1)))], fill=faint, width=2)
        elif region.kind == "metric":
            draw.text((x+14,y+48), {"Revenue":"$48.2k","Orders":"1,284","Conversion":"3.64%"}.get(region.label,"—"),font=font(22), fill=pencil)
        elif region.kind == "header":
            draw.line([(x+15,y+55),(x+w*0.45,y+54)], fill=faint, width=2)
            draw.rectangle((x+w-99,y+31,x+w-17,y+57), outline=faint, width=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, optimize=True)


if __name__ == "__main__":
    folder = Path(__file__).with_name("assets")
    for key, blueprint in SAMPLES.items():
        sketch(blueprint, folder / f"{key}.png")

