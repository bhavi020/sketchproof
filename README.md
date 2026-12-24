# SketchProof

SketchProof turns a wireframe image into an editable React page. It renders the page in Chromium, reports measurable layout problems, then verifies proposed repairs against the original requirements before accepting them.

![SketchProof workspace with the original sketch, generated React preview, and browser verification findings](docs/workspace.png)

## What you can do

- Upload a PNG, JPEG, or WebP sketch, or open an original dashboard, landing page, or form sample.
- Draw or edit regions on the sketch and confirm their component types, order, and grid placement.
- Compare the original sketch with a React preview at desktop and mobile widths. Select a finding to highlight its region.
- Run a repair, compare drafts, inspect the generated JSX, or export an editable React project and the verification report.

## Run locally

You need Python 3.13, Node.js 24 with npm, and Git. These PowerShell commands build the editor and start the Python server.

```powershell
git clone https://github.com/bhavi020/sketchproof.git
cd sketchproof
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium

cd web
npm ci
npm run build
cd ..

.\.venv\Scripts\python.exe run.py
```

Open [SketchProof on port 8774](http://127.0.0.1:8774/) while the server is running. If you already have Google Chrome, you can set `$env:SKETCHPROOF_BROWSER_CHANNEL = "chrome"` before starting the server to use it as the verifier. For frontend development, run `npm run dev` from `web` with the Python server running on port 8774. Vite proxies the API.

## Try the dashboard demo

1. Open **Northstar dashboard**. Draft 1 intentionally has four failing checks. Select **Revenue trend** to see the measured width mismatch, or **Mobile viewport fit** to see the overflow.
2. Click **Run verified repair**. The app widens the chart, restores the transactions section, and removes the mobile minimum width. Chromium remeasures the result. Draft 2 passes all 12 checks.
3. Open **Compare drafts**, switch to **Mobile**, or click **Export React**. The downloaded ZIP includes JSX, CSS, the confirmed design reference, and a JSON verification report.

[Before and after the repair](docs/verified-revision.png) · [Verified mobile preview](docs/mobile-preview.png)

## Architecture

```mermaid
flowchart LR
    A["Sketch image"] --> B["Region detection"]
    B --> C["User-confirmed blueprint"]
    C --> D["React draft"]
    D --> E["Chromium renders at 1080px and 390px"]
    E --> F["Python evaluates layout checks"]
    F -->|Issues found| G["Propose a targeted repair"]
    G --> E
    F -->|Draft selected| H["Export React source and report"]
```

The blueprint captures the user's intended layout. Each draft is checked against that same reference. Python accepts a repair only when it reduces the number of failures and preserves every previously passing check. The report includes measured positions, widths, overflow, and reading order. The HTML preview and editable JSX export share the same component tree.

| Technology | What it does |
| --- | --- |
| **React, TypeScript, Vite, Lucide** | Builds the editor, sketch overlays, responsive preview, history, and source viewer. |
| **Python, FastAPI, Pydantic** | Serves the API and validates uploads, blueprints, drafts, and repair requests. |
| **Pillow** | Normalizes images and detects connected regions in local mode. Users can refine the suggested labels and bounds. |
| **OpenAI Responses API** | Optionally interprets images and proposes structured layout changes. |
| **Python Playwright and Chromium** | Render the draft and measure the DOM at desktop and mobile widths. |
| **Docker and GitHub Actions** | Package the application and automate builds and tests. |

### Local analysis and live vision

The demo and local region detection work without a model key. To enable live vision, set `OPENAI_API_KEY` in the server environment, restart FastAPI, and choose **Vision model** in the upload dialog. The default model is `gpt-5-mini`, configurable through `SKETCHPROOF_MODEL`. In this mode the uploaded image is sent to the configured provider. Python validates the model's structured layout and repair suggestions before rendering.

The delivered browser demo used local detection and rule-based repair. Verifying live provider behavior requires a configured key.

## Testing and results

```powershell
python -m unittest discover -s tests -v
python -m sketchproof.benchmark
python -m tests.studio_demo --screenshots captures
```

Activate the virtual environment before running these commands, or use its Python executable. Start the studio before running `studio_demo`. The benchmark uses three original fixtures with intentionally injected baseline defects.

| Fixture | Failed checks before repair | Failed checks after repair |
| --- | ---: | ---: |
| Dashboard | 4 | 0 |
| Landing page | 1 | 0 |
| Request form | 1 | 0 |

The benchmark measures the local verification and repair rules on known fixtures. Arbitrary uploads and model output quality need their own evaluation. The current workspace supports single-page layouts from a defined component set, and editor state is session-scoped. The source ZIP is the durable handoff.
