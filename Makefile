# DocDiff — verificação completa (backend + frontend)
.PHONY: verify backend frontend dev

verify: backend frontend

backend:
	cd backend && python -m pytest -q

frontend:
	cd frontend && npm test && npm run build

dev:
	@echo "Backend:  cd backend && uvicorn app:app --reload --port 8000"
	@echo "Frontend: cd frontend && npm run dev   (http://localhost:5173)"
