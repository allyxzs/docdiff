# DocDiff — Comparador inteligente de documentos

Compare duas versões de contratos, documentos ou relatórios (PDF ou DOCX) e veja exatamente o que mudou.

## Funcionalidades
- Comparação de PDFs (PyMuPDF) e DOCX (python-docx), inclusive PDF × DOCX
- Destaque de textos adicionados e removidos, palavra por palavra
- Comparação de tabelas célula a célula
- Histórico de versões (SQLite)
- Relatório das alterações em HTML e JSON para download

## Estrutura
```
backend/   API em Python (FastAPI + PyMuPDF + python-docx)
frontend/  Interface em React (Vite)
```

## Executar localmente

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Acesse http://localhost:5173. O frontend encaminha `/api` para `http://localhost:8000`.

### Testes
```bash
cd backend && pip install pytest && pytest
```

## API
| Método | Rota | Descrição |
|---|---|---|
| POST | `/api/compare` | Envia `original` e `revised` (multipart) e retorna a comparação |
| GET | `/api/history` | Lista comparações anteriores |
| GET | `/api/history/{id}` | Detalhes de uma comparação |
| DELETE | `/api/history/{id}` | Remove do histórico |
| GET | `/api/report/{id}.html` | Relatório HTML |
| GET | `/api/report/{id}.json` | Relatório JSON |

## Licença
MIT
