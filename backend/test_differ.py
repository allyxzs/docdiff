from differ import compare, word_diff


def test_added_and_removed_paragraphs():
    r = compare({"paragraphs": ["A", "B"], "tables": []}, {"paragraphs": ["A", "C totalmente novo"], "tables": []})
    types = [b["type"] for b in r["blocks"]]
    assert "added" in types and "removed" in types


def test_modified_paragraph_word_level():
    parts = word_diff("O prazo é de 30 dias.", "O prazo é de 60 dias.")
    assert {"type": "removed", "text": "30"} in parts
    assert {"type": "added", "text": "60"} in parts


def test_table_cell_change():
    r = compare({"paragraphs": [], "tables": [[["Item", "Valor"], ["X", "10"]]]},
                {"paragraphs": [], "tables": [[["Item", "Valor"], ["X", "12"]]]})
    assert r["summary"]["table_changes"] == 1
    assert r["tables"][0]["rows"][1][1]["status"] == "modified"
