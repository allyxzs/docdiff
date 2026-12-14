# DocDiff — Comparador de documentos

![CI](https://github.com/allyxzs/docdiff/actions/workflows/ci.yml/badge.svg)
![Versão](https://img.shields.io/badge/vers%C3%A3o-1.1.0-23395b)
![Python](https://img.shields.io/badge/Python-3.12-3776ab)
![React](https://img.shields.io/badge/React-19-61dafb)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

Compare duas versões de contratos, documentos ou relatórios (**PDF ou DOCX**,
inclusive **PDF × DOCX**) e veja exatamente o que mudou — palavra por palavra,
célula por célula, com histórico de versões e relatório para download.

![DocDiff comparando duas versões de um contrato](docs/assets/cover.png)

![Demonstração do DocDiff](docs/assets/demo.gif)

## O que ele faz

- **Texto**: parágrafos adicionados, removidos e modificados, com o diff
  palavra por palavra dentro de cada parágrafo alterado. Títulos e itens de
  lista do DOCX são reconhecidos.
- **Tabelas**: comparação célula a célula com alinhamento de linhas e
  pareamento de tabelas por conteúdo — inserir uma linha ou uma tabela nova
  não marca todo o resto como alterado.
- **Similaridade honesta**: palavras iguais (texto + células) sobre o maior
  documento. Trocar uma palavra em cem dá 99%, não 0%.
- **Sem alterações falsas**: cabeçalhos, rodapés e números de página do PDF
  são descartados; hifenização de fim de linha, ligaduras, aspas curvas e
  travessões são normalizados antes de comparar.
- **Avisos claros**: PDF com senha dá erro explicando o problema; PDF
  escaneado (sem texto) avisa que não há OCR em vez de comparar vazio.
- **Histórico de versões** em SQLite, agrupado por documento e com busca.
- **Relatórios** HTML autossuficiente (pronto para imprimir) e JSON.
- **CLI** para comparar sem subir servidor.

| Resultado da comparação | Tabelas |
|---|---|
| ![Resultado](docs/assets/resultado.png) | ![Tabelas](docs/assets/tabelas.png) |

| No celular | No terminal |
|---|---|
| ![Mobile](docs/assets/mobile.png) | ![Terminal](docs/assets/terminal.png) |

## Executar

### Docker (um contêiner só)

```bash
docker build -t docdiff .
docker run --rm -p 8000:8000 -v docdiff-data:/app/data docdiff
# abra http://localhost:8000
```

O FastAPI serve a API e o frontend compilado no mesmo processo.

### Desenvolvimento (backend + frontend separados)

```bash
# backend — http://localhost:8000
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload --port 8000

# frontend — http://localhost:5173 (encaminha /api para o backend)
cd frontend
npm install
npm run dev
```

### CLI

```bash
cd backend
python cli.py contrato-v1.docx contrato-v2.docx --html relatorio.html
```

```
DocDiff — contrato-v1.docx → contrato-v2.docx
Similaridade: 79.3%  (palavras 165 → 203, +43 / −5)
Parágrafos: +2 adicionados, −0 removidos, ~3 modificados, 7 sem alteração
Tabelas: 1 comparadas, +0 novas, −0 removidas, 5 célula(s) alterada(s)
```

## Testes

```bash
make verify   # pytest do backend + testes e build do frontend
```

São 35 testes de backend (diff, extração de PDF/DOCX reais gerados na hora,
API, armazenamento, relatório e CLI) e 4 de frontend.

## API

| Método | Rota | Descrição |
|---|---|---|
| GET | `/api/health` | Estado e versão |
| POST | `/api/compare` | Envia `original` e `revised` (multipart, até 25 MB cada) e `document` opcional |
| GET | `/api/history?document=&limit=&offset=` | Lista comparações anteriores |
| GET | `/api/history/{id}` | Detalhes de uma comparação |
| DELETE | `/api/history/{id}` | Remove do histórico (404 se não existir) |
| GET | `/api/report/{id}.html` | Relatório HTML para download |
| GET | `/api/report/{id}.json` | Resultado completo em JSON |

Configuração por variáveis de ambiente:

| Variável | Padrão | Para quê |
|---|---|---|
| `DOCDIFF_DB` | `backend/data/docdiff.db` | Caminho do SQLite do histórico |
| `DOCDIFF_CORS_ORIGINS` | origens locais (5173/4173) | Origens liberadas no CORS, separadas por vírgula |
| `DOCDIFF_FRONTEND_DIST` | `../frontend/dist` | Onde está o frontend compilado (se existir, é servido na raiz) |

## Estrutura

```
backend/    FastAPI + PyMuPDF + python-docx
  app.py        rotas da API e upload com limite
  extractor.py  PDF/DOCX → parágrafos, tabelas, metadados e avisos
  differ.py     diff de parágrafos, palavras e tabelas + similaridade
  storage.py    histórico em SQLite
  report.py     relatório HTML autossuficiente
  cli.py        comparação pelo terminal
frontend/   React + Vite (identidade "mesa de revisão", sem fontes externas)
Dockerfile  contêiner único, usuário sem root, healthcheck
```

## Limites honestos

- **Sem OCR**: PDF escaneado não tem texto extraível; o DocDiff avisa, mas
  não lê a imagem.
- **Formatação não é comparada**: negrito, fonte, cor e layout fora do
  texto/tabelas não entram no diff. A normalização tipográfica inclusive
  iguala aspas curvas e travessões de propósito.
- **PDF em várias colunas** pode sair com a ordem de leitura imperfeita,
  e tabelas de PDF dependem da detecção do PyMuPDF (linhas visíveis ajudam).
- **Notas de rodapé, comentários e revisões marcadas** do DOCX não são
  extraídos; cabeçalhos/rodapés do DOCX também não (de propósito).
- O histórico é **local e sem contas**: quem acessa a instância vê todas as
  comparações. Não exponha na internet sem uma camada de autenticação.

## Licença

MIT — veja [LICENSE](LICENSE).
