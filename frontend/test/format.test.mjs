import { test } from "node:test";
import assert from "node:assert/strict";
import { errorMessage, formatSize, metaLine, validateFile } from "../src/format.js";

test("formatSize", () => {
  assert.equal(formatSize(512), "512 B");
  assert.equal(formatSize(2048), "2 KB");
  assert.equal(formatSize(3 * 1024 * 1024), "3,0 MB");
});

test("validateFile aceita pdf/docx e recusa o resto", () => {
  assert.equal(validateFile({ name: "a.PDF", size: 10 }), "");
  assert.equal(validateFile({ name: "a.docx", size: 10 }), "");
  assert.match(validateFile({ name: "a.txt", size: 10 }), /não é PDF nem DOCX/);
  assert.match(validateFile({ name: "a.pdf", size: 0 }), /vazio/);
  assert.match(validateFile({ name: "a.pdf", size: 26 * 1024 * 1024 }), /limite é 25 MB/);
});

test("errorMessage trata detail string, lista e ausência", () => {
  assert.equal(errorMessage({ detail: "Arquivo maior que 25 MB." }), "Arquivo maior que 25 MB.");
  assert.equal(errorMessage({ detail: [{ msg: "field required" }] }), "field required");
  assert.match(errorMessage({}), /Falha na comunicação/);
  assert.match(errorMessage(null), /Falha na comunicação/);
});

test("metaLine", () => {
  assert.equal(
    metaLine({ format: "pdf", pages: 3, paragraphs: 10, tables: 2, words: 500 }),
    "PDF · 3 pág. · 10 parágrafos · 2 tabelas · 500 palavras",
  );
  assert.equal(metaLine({ format: "docx", paragraphs: 1, tables: 1, words: 1 }),
    "DOCX · 1 parágrafo · 1 tabela · 1 palavra");
  assert.equal(metaLine(null), "");
});
