import os
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from sketchproof.app import app
from sketchproof.renderer import document, react_source
from sketchproof.repair import run_repair
from sketchproof.samples import SAMPLES, initial_draft
from sketchproof.schema import Draft
from sketchproof.verify import verify
from sketchproof.vision import normalize_image, local_regions


class ProjectTests(TestCase):
    def test_renderer_escapes_labels_and_exports_uses_same_tree(self):
        blueprint = SAMPLES["form"].model_copy(deep=True)
        blueprint.regions[0].label = '<img src="x"> & "test"'
        draft = initial_draft(blueprint)
        html = document(blueprint,draft)
        self.assertIn("&lt;img", html)
        self.assertNotIn('<img src="x">', html)
        self.assertIn('data-region={"header"}',react_source(blueprint,draft))

    def test_local_image_analysis_finds_two_independent_regions(self):
        image = Image.new("RGB",(600,400),"white")
        draw = ImageDraw.Draw(image)
        draw.rectangle((50,45,540,110),outline="black",width=3)
        draw.rectangle((50,145,540,320),outline="black",width=3)
        data = BytesIO()
        image.save(data,"PNG")
        _,clean = normalize_image(data.getvalue())
        blueprint = local_regions(clean)
        self.assertEqual(len(blueprint.regions),2)
        self.assertEqual([region.row for region in blueprint.regions],[1,2])

    def test_invalid_upload_and_missing_sample(self):
        with TestClient(app) as client:
            self.assertEqual(client.get("/api/samples/missing").status_code,404)
            self.assertEqual(client.post("/api/analyze",files={"file":("fake.png",b"not an image","image/png")}).status_code,422)

    def test_sample_repair_uses_real_chromium(self):
        blueprint = SAMPLES["dashboard"]
        draft = initial_draft(blueprint,sample=True)
        before = verify(blueprint,draft)
        self.assertSetEqual({row["id"] for row in before["checks"] if not row["passed"]},
                            {"region-chart","region-transactions","mobile-overflow","mobile-order"})
        outcome = run_repair(blueprint,draft,"local")
        self.assertTrue(outcome["accepted"])
        self.assertEqual(outcome["report"]["failed"],0)
        self.assertEqual(len(outcome["changes"]),3)

    def test_regression_is_rejected_even_when_total_improves(self):
        blueprint = SAMPLES["dashboard"]
        initial = initial_draft(blueprint,sample=True)
        candidate = initial_draft(blueprint)
        candidate.regions = [region for region in candidate.regions if region.id!="orders"]
        with patch("sketchproof.repair.plan_repairs",return_value=(candidate,["Modified candidate"],"test fixture")):
            outcome = run_repair(blueprint,initial,"local")
        self.assertFalse(outcome["accepted"])
        self.assertIn("Orders",outcome["regressions"])
        self.assertLess(outcome["report"]["failed"],outcome["before_failed"])

    def test_api_export_delivers_source_and_report(self):
        blueprint = SAMPLES["dashboard"]
        draft = initial_draft(blueprint)
        payload = {"blueprint":blueprint.model_dump(),"draft":draft.model_dump()}
        with TestClient(app) as client:
            response = client.post("/api/export",json=payload)
            self.assertEqual(response.status_code,200,response.text[:200])
            with ZipFile(BytesIO(response.content)) as archive:
                self.assertIn("src/App.jsx",archive.namelist())
                self.assertIn("verification.json",archive.namelist())
                self.assertIn(b'"failed": 0',archive.read("verification.json"))

    def test_vision_plan_rejects_invalid_grid(self):
        from sketchproof.vision import interpret
        blueprint = SAMPLES["form"].model_dump()
        blueprint["regions"][0]["col"] = 11
        with patch("sketchproof.vision.ask_model",return_value=(blueprint,"fake model")):
            with self.assertRaises(ValueError):
                interpret(b"image","")

