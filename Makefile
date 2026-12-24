.PHONY: install api web build start test

PY := backend/.venv/bin

install:  ## Install backend and frontend dependencies
	test -d backend/.venv || python3 -m venv backend/.venv
	$(PY)/pip install -q -r backend/requirements-dev.txt
	test -f backend/.env || cp backend/.env.example backend/.env
	cd frontend && npm install

api:  ## Dev: API with auto-reload on http://127.0.0.1:8000 (docs at /docs)
	cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000

web:  ## Dev: frontend with hot reload on http://localhost:5173 (needs `make api`)
	cd frontend && npm run dev

build:  ## Build the frontend into frontend/dist
	cd frontend && npm run build

start: build  ## Daily use: one process serving UI + API on http://127.0.0.1:8000
	cd backend && .venv/bin/uvicorn app.main:app --port 8000

test:  ## Run backend tests (uses a separate solocrm_test database)
	cd backend && .venv/bin/python -m pytest -q
