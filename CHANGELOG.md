# Changelog

Todas as mudanças relevantes do DocDiff, da mais nova para a mais antiga.
O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o versionamento é [SemVer](https://semver.org/lang/pt-BR/).

## [1.1.0] — 2026-12-14

### Corrigido
- **Similaridade** era a fração de parágrafos intactos: dois documentos
  vazios davam 0% e trocar uma palavra em cem também. Agora conta palavras
  iguais (texto e células de tabela) sobre o maior documento — vazios
  idênticos dão 100% e uma palavra em cem dá 99%.
- **Linha inserida numa tabela** deslocava todas as seguintes, que eram
  marcadas como alteradas. As linhas agora são alinhadas por conteúdo
  antes da comparação célula a célula.
- **Tabela inserida** deslocava o pareamento de todas as outras tabelas
  (comparação era só pela posição). Tabelas agora são pareadas por
  semelhança de conteúdo.
- **Parágrafo inserido** numa região alterada quebrava o pareamento dos
  demais (era posicional): o parágrafo modificado virava removido +
  adicionado. O pareamento agora escolhe o par mais parecido.
- **Células mescladas do DOCX** repetiam o texto em todas as colunas.
- **Cabeçalhos, rodapés e números de página do PDF** entravam como
  parágrafos e viravam alterações falsas a cada página.
- **Hifenização de fim de linha** ("informa- ção"), ligaduras, aspas
  curvas e travessões geravam diferenças falsas, sobretudo em PDF × DOCX:
  o texto agora é normalizado antes de comparar.
- **PDF protegido por senha** vazava a mensagem interna da biblioteca;
  **PDF escaneado** (sem texto) comparava em silêncio como documento
  vazio. Agora há erro claro no primeiro caso e aviso de "sem OCR" no
  segundo.
- `DELETE /api/history/{id}` respondia sucesso para id inexistente
  (agora 404); upload era lido inteiro na memória antes da checagem de
  tamanho (agora corta ao passar de 25 MB); CORS era `*` (agora só
  origens locais, configurável por `DOCDIFF_CORS_ORIGINS`).
- Erros de validação da API apareciam como "[object Object]" na tela.
- Números como `8.500,00` eram quebrados em vários tokens no diff.

### Adicionado
- CLI sem servidor: `python cli.py original.pdf revisado.docx`
  (com `--html` e `--json`).
- Metadados por documento (formato, páginas, parágrafos, tabelas,
  palavras) e avisos de extração na tela, no relatório e na CLI.
- Títulos e itens de lista do DOCX são reconhecidos e destacados.
- Busca no histórico, botão de trocar original/revisada, limpar,
  validação de arquivo no navegador e barra de similaridade.
- `GET /api/health`, histórico com filtro/limite no SQL
  (`?document=&limit=&offset=`), banco configurável por `DOCDIFF_DB`.
- Relatório HTML com data em pt-BR, metadados, avisos e CSS de impressão.
- Dockerfile de contêiner único (FastAPI serve API + frontend),
  `make verify`, CI e suíte de testes ampliada (35 backend + 4 frontend).

### Alterado
- Identidade visual própria de "mesa de revisão" (papel pautado, lápis
  vermelho, carimbo), sem fontes externas.
- Dependências atualizadas: FastAPI 0.168, PyMuPDF 2.2, python-docx 1.2,
  React 19.3, Vite 8.4 (com lockfile).

## [1.0.0] — 2026

- Primeira versão: comparação PDF/DOCX (inclusive PDF × DOCX), diff por
  palavra, tabelas célula a célula, histórico em SQLite e relatórios
  HTML/JSON.
