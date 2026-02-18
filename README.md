# FastAPI CV Service (Dev Container + Docker)

A beginner-friendly FastAPI project for object detection using RF-DETR.

This repository is set up so you can use:
- **Dev mode** with VS Code Dev Containers and auto-reload
- **Production mode** with Docker Compose
- **Runtime model weight download** (weights are not committed to git and not baked into the Docker image)

---

## Table of Contents

1. [What this project does](#what-this-project-does)
2. [How model weights work](#how-model-weights-work)
3. [Quick start](#quick-start)
4. [API routers and endpoints](#api-routers-and-endpoints)
5. [Data models and response format](#data-models-and-response-format)
6. [Services layer](#services-layer)
7. [Scripts](#scripts)
8. [Tests](#tests)
9. [Project structure](#project-structure)
10. [Configuration and environment variables](#configuration-and-environment-variables)
11. [Dev container and Docker setup details](#dev-container-and-docker-setup-details)
12. [Pre-commit hooks](#pre-commit-hooks)
13. [Troubleshooting](#troubleshooting)
14. [License](#license)

---

## What this project does

This API provides object detection from images in two ways:

1. **Image URL detection**: send a public image URL, get detection results.
2. **Image upload detection**: upload an image file, get detection results.

Each detection includes:
- Bounding box coordinates
- Numeric class id
- Human-readable class label
- Confidence score

The model is initialized in a way that is friendly for development and deployment:
- Weights are downloaded only when missing.
- Weights are stored in a runtime location (cache/volume), not in source control.

---

## How model weights work

### Goal

Keep model files **out of git** and **out of Docker image layers** while still making startup reliable.

### Current behavior

- On app startup, FastAPI runs a startup lifecycle step.
- That step ensures `rf-detr-medium.pth` exists locally.
- If missing, weights are downloaded automatically.
- The model is then warmed up.

### Storage location

- If `MODEL_WEIGHTS_DIR` is set, that directory is used.
- Otherwise, default location is `~/.cache/rfdetr`.

### In production

`docker-compose.yml` mounts a named volume at `/home/appuser/model-weights` and sets:

- `MODEL_WEIGHTS_DIR=/home/appuser/model-weights`

This means weights are reused across container restarts.

---

## Quick start

## Prerequisites

- Docker Desktop
- Visual Studio Code
- VS Code Dev Containers extension

### Option A: Dev Container (recommended for local development)

1. Open this folder in VS Code.
2. Reopen in container when prompted.
3. Wait for container setup (`postCreateCommand` runs `uv sync`).
4. Start API server:
   - VS Code task: **Run FastAPI Dev Server**
   - or command:
     ```bash
     uv run fastapi dev app/main.py --host 0.0.0.0
     ```
5. Open:
   - App: `http://localhost:8000`
   - Swagger docs: `http://localhost:8000/docs`

### Option B: Production-like run with Docker Compose

```bash
docker-compose up --build
```

The API is exposed on `http://localhost:8000`.

---

## API routers and endpoints

There are two router layers:

1. **Top-level app routes** in `app/main.py`
2. **Computer vision routes** in `app/api/routers/cv_router.py`

### 1) Top-level app endpoints

#### `GET /`
- Purpose: basic connectivity check.
- Response:
  ```json
  {"message": "Hello World"}
  ```

#### `GET /health`
- Purpose: health endpoint (good for monitoring/check probes).
- Response:
  ```json
  {"status": "healthy"}
  ```

#### `GET /test`
- Purpose: simple endpoint used in tests.
- Response:
  ```json
  {"message": "This is a test endpoint"}
  ```

### 2) Computer vision endpoints (`/cv` prefix)

#### `GET /cv/ping`
- Purpose: confirms CV router is available.
- Response:
  ```json
  {"message": "CV router is available"}
  ```

#### `POST /cv/detect`
- Purpose: run detection on an image URL.
- Request body (JSON):
  ```json
  {
    "image_url": "https://media.roboflow.com/dog.jpg",
    "threshold": 0.5
  }
  ```
- Notes:
  - `image_url` is required and validated as a URL.
  - `threshold` is optional; default is `0.5`.
- Response (example shape):
  ```json
  {
    "detections": [
      {
        "bbox": [10.0, 20.0, 100.0, 200.0],
        "class_id": 18,
        "label": "dog",
        "confidence": 0.92
      }
    ],
    "count": 1
  }
  ```

#### `POST /cv/detect/upload`
- Purpose: run detection on an uploaded image.
- Request type: `multipart/form-data`
- Fields:
  - `file` (required image file)
  - `threshold` (optional float, default `0.5`)
- Response format: same as `/cv/detect`.

---

## Data models and response format

### Request model: `DetectRequest`

Defined in `app/api/routers/cv_router.py`:

- `image_url: HttpUrl`
- `threshold: float = 0.5`

This model is used for `POST /cv/detect` request validation.

### Detection item format

Each detection object in `detections` has:

- `bbox`: `[x1, y1, x2, y2]`
- `class_id`: integer class id
- `label`: class name from COCO labels
- `confidence`: float rounded to 4 decimal places

---

## Services layer

### `app/services/cv_inference.py`

Responsibilities:
- Lazily initialize the RF-DETR model
- Run prediction from URL or uploaded image
- Convert raw model output to API response format

Key functions:
- `predict_from_url(image_url, threshold=0.5)`
- `predict_from_image(image, threshold=0.5)`
- `warmup_model()`

### `app/services/model_weights.py`

Responsibilities:
- Resolve where weights should be stored
- Ensure weight file exists
- Download weights if missing

Key functions:
- `get_weights_dir()`
- `get_weights_path()`
- `ensure_weights_downloaded()`

---

## Scripts

### `scripts/download_weights.py`

Purpose: optional manual prefetch utility.

What it does:
- Calls `ensure_weights_downloaded()`
- Prints the resolved local weight path

Usage:

```bash
uv run python scripts/download_weights.py
```

Custom location example:

```bash
MODEL_WEIGHTS_DIR=/tmp/model-weights uv run python scripts/download_weights.py
```

When this is useful:
- Pre-downloading weights before first API request
- Verifying storage location and download permissions

---

## Tests

Run all tests:

```bash
uv run pytest
```

### `tests/test_main.py`

Covers:
- `GET /`
- `GET /health`
- `GET /test`

### `tests/test_cv.py`

Covers:
- URL prediction behavior and output mapping
- Threshold forwarding behavior
- Empty/multi-detection scenarios
- `POST /cv/detect` endpoint behavior
- `POST /cv/detect/upload` endpoint behavior
- Validation errors (`422`) for invalid/missing input

---

## Copy/Paste API examples (curl)

Use these commands after the server is running on `http://localhost:8000`.

### Basic endpoints

Health check:

```bash
curl -s http://localhost:8000/health
```

Root endpoint:

```bash
curl -s http://localhost:8000/
```

CV router ping:

```bash
curl -s http://localhost:8000/cv/ping
```

### Detect from image URL

```bash
curl -s -X POST http://localhost:8000/cv/detect \
  -H "Content-Type: application/json" \
  -d '{
    "image_url": "https://media.roboflow.com/dog.jpg",
    "threshold": 0.5
  }'
```

### Detect from uploaded file

```bash
curl -s -X POST http://localhost:8000/cv/detect/upload \
  -F "file=@/absolute/path/to/your/image.jpg" \
  -F "threshold=0.5"
```

### Pretty-print JSON output (optional)

If `jq` is installed, append `| jq` to any command, for example:

```bash
curl -s http://localhost:8000/health | jq
```

---

## Project structure

```text
.
├── .devcontainer/
│   └── devcontainer.json
├── .vscode/
│   └── tasks.json
├── app/
│   ├── main.py
│   ├── api/
│   │   └── routers/
│   │       ├── __init__.py
│   │       └── cv_router.py
│   └── services/
│       ├── __init__.py
│       ├── cv_inference.py
│       └── model_weights.py
├── scripts/
│   └── download_weights.py
├── tests/
│   ├── test_main.py
│   └── test_cv.py
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── uv.lock
└── README.md
```

Note: `weights/` may appear locally at runtime in some setups, but weights are ignored and not expected to be committed.

---

## Configuration and environment variables

### `MODEL_WEIGHTS_DIR`

Controls where weights are stored.

- Example:
  ```bash
  MODEL_WEIGHTS_DIR=/home/appuser/model-weights
  ```

### `MODEL_BOOTSTRAP_ON_STARTUP`

Controls startup warmup/download behavior.

- Default: enabled (`true`)
- Disable with: `false`, `0`, or `no`

Example:

```bash
MODEL_BOOTSTRAP_ON_STARTUP=false uv run fastapi dev app/main.py --host 0.0.0.0
```

---

## Dev container and Docker setup details

### Dev Container (`.devcontainer/devcontainer.json`)

- Builds `Dockerfile` with target `development`
- Mounts your local workspace into `/app`
- Forwards port `8000`
- Runs `uv sync` after container creation
- Includes VS Code extensions for Python/Ruff/Ty

### VS Code task (`.vscode/tasks.json`)

Task: **Run FastAPI Dev Server**

Command:

```bash
uv run fastapi dev app/main.py --host 0.0.0.0
```

### Dockerfile stages

- `base`: Python + uv + dependency files
- `development`: all dependencies + dev tools
- `production`: non-root user, no dev deps, app code only

Production stage sets:
- `MODEL_WEIGHTS_DIR=/home/appuser/model-weights`

### Docker Compose

- Builds `production` target
- Publishes port `8000:8000`
- Sets `MODEL_WEIGHTS_DIR`
- Mounts named volume `model_weights` for persistent model files

---

## Pre-commit hooks

This repository includes `.pre-commit-config.yaml` with:

- `sync-with-uv`
- `ruff-check`
- `ruff-format`
- `gitleaks`
- `bandit`

Install and run:

```bash
uv tool install pre-commit
pre-commit install
pre-commit run --all-files
```

---

## Troubleshooting

### App fails on first startup while downloading weights

- Confirm outbound network access from the container/runtime.
- Confirm `MODEL_WEIGHTS_DIR` is writable.
- Run manual check:

```bash
uv run python scripts/download_weights.py
```

### Port 8000 already in use

Stop the process using port `8000` or change published port mapping.

### API changes not visible in dev mode

- Ensure server is started with `fastapi dev`.
- Check logs for reload events.
- Hard refresh browser.

---

## License

MIT (see `LICENSE`).
