# Bearing Engineering Studio — Hybrid Web Platform

## Architecture

- **Static frontend:** `web/`, deployed to GitHub Pages by `.github/workflows/deploy-pages.yml`.
- **Python API:** `api/main.py`, a thin FastAPI adapter around existing toolkit domain models and calculation functions.
- **Optional backend host:** `render.yaml` describes a Render web service. The frontend can also run without a backend; its first bearing-frequency calculation is implemented in browser JavaScript using the same documented kinematic equations.
- **External solvers:** Ansys Mechanical and Fluent are not executed by GitHub Pages or by this initial API. Solver jobs require a separately secured worker with licensed Ansys installation, job isolation, queueing, and explicit resource controls.

## GitHub Pages deployment

1. Merge the web-platform pull request into `main`.
2. In GitHub, open **Settings → Pages** and set **Build and deployment → Source** to **GitHub Actions**.
3. The Pages workflow deploys the contents of `web/` after a push to `main` that changes the frontend or workflow, or when manually dispatched.
4. The expected project site URL is `https://ducanh1105-da.github.io/BearingEngineeringToolkit/`.
5. Confirm the Pages deployment environment and site URL in the Actions run. If the account/repository Pages setting is disabled or restricted, enable it before rerunning the workflow.

## Python API deployment on Render

1. Create a new Blueprint from this repository and select `render.yaml`, or create a Python web service using the same build and start commands.
2. The API health endpoint is `/health`; interactive OpenAPI docs are at `/docs`.
3. Set `FRONTEND_ORIGINS` to the exact deployed Pages origin (for a project site, `https://ducanh1105-da.github.io`). The initial Blueprint uses `*` to simplify first deployment; restrict it before production use.
4. Copy the HTTPS service URL into the web app via **Configure API**. The URL is stored only in that browser's local storage.
5. Check `GET /health` and submit the Bearing analysis form. The result label should change to **PYTHON ENGINE** when the API response is used.

## Current API contract

- `GET /health`: service readiness and package version.
- `GET /api/v1`: API capabilities.
- `POST /api/v1/bearing/frequencies`: validates bearing geometry using `BearingGeometry` and returns FTF, BPFO, BPFI, and BSF from `calculate_bearing_frequencies`.

## Safety and engineering scope

- The browser-only frequency calculation is a convenience calculation, not a solver.
- The API currently exposes one analytical calculation only; it does not accept arbitrary Python, shell commands, uploaded solver projects, or Ansys launch requests.
- Do not expose Ansys license variables, filesystem paths, or solver credentials to the browser.
- Before enabling uploaded files or long-running simulations, add authentication, per-user authorization, upload limits, isolated job workers, timeouts, quotas, audit logs, and retention controls.
- Characteristic frequencies assume a ball bearing, inner-ring rotation, stationary outer ring, and ideal pure rolling. They are not a standalone fault diagnosis.

## Local checks

Open `web/index.html` in a browser or serve the folder with any static HTTP server. Browser-only calculation works without Python. For the API, install `.[web]` and run:

    uvicorn bearing_toolkit.web_api:app --reload

Then open `http://127.0.0.1:8000/docs` and configure `http://127.0.0.1:8000` in the frontend. Browser CORS is enabled by `FRONTEND_ORIGINS`.
