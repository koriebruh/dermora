# Dermora — common tasks. Run `make` (or `make help`) to list them.
# Secrets come from .env (never printed). Python via uv, browser tools via Node.

SHELL := /bin/bash
.DEFAULT_GOAL := help
ENV    := set -a; [ -f .env ] && . ./.env; set +a;
PORT   ?= 8766
APP    ?= http://localhost:$(PORT)
CHROME ?= $(HOME)/.cache/ms-playwright/chromium_headless_shell-1254/chrome-headless-shell-linux64/chrome-headless-shell
CAM    := data/e2e/cam.y4m
FACE   := app/static/img/wajah-ai-1.jpg

.PHONY: help install install-train db dev test scenarios e2e e2e-prod css report models onnx \
        check-images bpom deploy deploy-preview video-record video-render clean

help: ## List the tasks
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-16s\033[0m %s\n",$$1,$$2}'

# ---------------------------------------------------------------- setup
install: ## Install runtime + dev dependencies (ONNX runtime, no torch)
	uv sync

install-train: ## Also install the training stack (torch, ultralytics, timm) for export/parity/training
	uv sync --all-groups

db: ## Start the local Postgres (docker compose)
	docker compose up -d db

models: ## Download the MediaPipe browser models into app/static/models
	uv run --no-sync python scripts/download_web_models.py

onnx: ## Re-export detector + classifier to app/models/*.onnx (needs install-train and the trained runs)
	uv run --no-sync python scripts/export_onnx.py

# ---------------------------------------------------------------- run & test
dev: ## Run the web app locally with auto-reload (http://localhost:8766)
	$(ENV) uv run --no-sync uvicorn app.main:app --port $(PORT) --reload --reload-dir app

test: ## Unit/integration tests
	$(ENV) uv run --no-sync pytest -q

scenarios: ## The 10 report test scenarios (expected vs actual)
	$(ENV) uv run --no-sync python scripts/run_scenarios.py

$(CAM): $(FACE) scripts/video/cam_filter.txt
	@mkdir -p $(dir $@)
	ffmpeg -v error -y -loop 1 -framerate 15 -i $(FACE) -filter_complex_script scripts/video/cam_filter.txt -t 20 -r 15 $@

e2e: $(CAM) ## Browser E2E (45 checks) against $(APP); start `make dev` first
	cd scripts/browser && APP_URL=$(APP) CHROME=$(CHROME) node e2e.js ../../$(CAM) ../../$(FACE)

e2e-prod: ## Browser E2E against production
	$(MAKE) e2e APP=https://dermora-rho.vercel.app

# ---------------------------------------------------------------- build
css: ## Rebuild Tailwind into app/static/css/tw.css (after adding new classes)
	./scripts/build_css.sh

report: ## Build the UAS report (DOCX + PDF) into docs/laporan/out/
	uv run --no-sync --with python-docx python scripts/laporan/build.py

# ---------------------------------------------------------------- data
check-images: ## Report dead product photo URLs (add ARGS=--apply to clear them)
	$(ENV) uv run --no-sync python scripts/check_product_images.py $(ARGS)

bpom: ## Re-match products to BPOM / halal records (slow, polite: 1 request/s)
	$(ENV) uv run --no-sync python scripts/match_bpom.py $(ARGS)

# ---------------------------------------------------------------- deploy
deploy-preview: ## Deploy a preview to Vercel (CLI only: the ONNX models are not in git)
	vercel deploy --yes

deploy: ## Deploy to production on Vercel
	vercel deploy --prod --yes

# ---------------------------------------------------------------- video
video-record: ## Re-record the demo clips from production (CLIPS="01_beranda 05_skincare" for some)
	cd scripts/video && node record.js $(CLIPS)

video-render: ## Render the UAS video with Remotion (voice, captions, music) to video/out/
	node scripts/video/render.mjs full

clean: ## Remove caches and generated test inputs (keeps data, models, videos)
	rm -rf .pytest_cache data/e2e
	find . -name __pycache__ -type d -prune -not -path './.venv/*' -exec rm -rf {} +
