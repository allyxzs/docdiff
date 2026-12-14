from differ import compare, diff_tables, word_diff


def doc(paragraphs=(), tables=()):
    return {"paragraphs": list(paragraphs), "tables": list(tables)}


def test_added_and_removed_paragraphs():
    r = compare(doc(["A", "B"]), doc(["A", "C totalmente novo"]))
    types = [b["type"] for b in r["blocks"]]
    assert "added" in types and "removed" in types


def test_modified_paragraph_word_level():
    parts = word_diff("O prazo é de 30 dias.", "O prazo é de 60 dias.")
    assert {"type": "removed", "text": "30"} in parts
    assert {"type": "added", "text": "60"} in parts


def test_table_cell_change():
    r = compare(doc(tables=[[["Item", "Valor"], ["X", "10"]]]),
                doc(tables=[[["Item", "Valor"], ["X", "12"]]]))
    assert r["summary"]["table_changes"] == 1
    assert r["tables"][0]["rows"][1][1]["status"] == "modified"


def test_empty_documents_are_100_percent_similar():
    r = compare(doc(), doc())
    assert r["summary"]["similarity"] == 100.0


def test_small_change_keeps_high_similarity():
    a = [" ".join(["palavra"] * 100)]
    b = [" ".join(["palavra"] * 99 + ["outra"])]
    r = compare(doc(a), doc(b))
    assert r["summary"]["similarity"] == 99.0
    assert r["summary"]["modified"] == 1


def test_inserted_table_row_does_not_shift_the_rest():
    a = [[["Item", "Valor"], ["X", "10"], ["Y", "20"]]]
    b = [[["Item", "Valor"], ["Novo", "5"], ["X", "10"], ["Y", "20"]]]
    r = compare(doc(tables=a), doc(tables=b))
    assert r["summary"]["table_changes"] == 2
    statuses = [[c["status"] for c in row] for row in r["tables"][0]["rows"]]
    assert statuses == [["equal", "equal"], ["added", "added"],
                        ["equal", "equal"], ["equal", "equal"]]


def test_removed_table_row():
    a = [[["Item", "Valor"], ["X", "10"], ["Y", "20"]]]
    b = [[["Item", "Valor"], ["Y", "20"]]]
    r = compare(doc(tables=a), doc(tables=b))
    assert r["summary"]["table_changes"] == 2


def test_inserted_table_does_not_shift_other_tables():
    a = [[["A", "1"]], [["B", "2"]]]
    b = [[["Nova", "9"]], [["A", "1"]], [["B", "2"]]]
    tables = diff_tables(a, b)
    assert [t["status"] for t in tables] == ["added", "compared", "compared"]
    assert sum(t["changes"] for t in tables) == 2
    assert tables[1]["original_index"] == 1 and tables[1]["revised_index"] == 2


def test_removed_table_is_reported():
    tables = diff_tables([[["A", "1"]]], [])
    assert tables[0]["status"] == "removed"
    assert tables[0]["changes"] == 2


def test_new_table_lowers_similarity_even_without_text_change():
    r = compare(doc(["Mesmo texto."]), doc(["Mesmo texto."], tables=[[["A", "1"]]]))
    assert r["summary"]["similarity"] < 100.0
    assert r["summary"]["tables_added"] == 1


def test_inserted_paragraph_does_not_break_pairing():
    a = ["O prazo de entrega é de trinta dias corridos contados da assinatura "
         "deste contrato pelas partes envolvidas."]
    b = ["Cláusula nova sobre confidencialidade total das informações trocadas "
         "entre as partes durante a vigência.",
         "O prazo de entrega é de sessenta dias corridos contados da assinatura "
         "deste contrato pelas partes envolvidas."]
    r = compare(doc(a), doc(b))
    assert [x["type"] for x in r["blocks"]] == ["added", "modified"]
    assert r["summary"]["words_added"] >= 2  # cláusula nova + "sessenta"


def test_heading_kind_is_preserved():
    a = [{"text": "Contrato", "kind": "heading"}, {"text": "Texto.", "kind": "text"}]
    b = [{"text": "Contrato revisado", "kind": "heading"}, {"text": "Texto.", "kind": "text"}]
    r = compare(doc(a), doc(b))
    assert r["blocks"][0]["type"] == "modified"
    assert r["blocks"][0]["kind"] == "heading"
    assert r["summary"]["unchanged"] == 1


def test_word_diff_merges_adjacent_parts():
    parts = word_diff("a b c", "a x y c")
    types = [p["type"] for p in parts]
    assert types == ["equal", "removed", "added", "equal"]


def test_numbers_with_thousands_separator_are_one_token():
    parts = word_diff("valor de R$ 8.500,00 mensais", "valor de R$ 9.800,00 mensais")
    assert {"type": "removed", "text": "8.500,00"} in parts
    assert {"type": "added", "text": "9.800,00"} in parts
