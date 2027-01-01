import pytest

from src.ingestion.load_source import SCHEMA_FILE, TABLES, clean_value, read_rows


@pytest.mark.parametrize(
    ("column", "value", "expected"),
    [
        ("customer_zip_code_prefix", "1037", "01037"),
        ("customer_zip_code_prefix", "14409", "14409"),
        ("customer_zip_code_prefix", "", None),
        ("order_approved_at", "", None),
        ("review_comment_title", " ", " "),
        ("price", "58.9", "58.9"),
    ],
)
def test_clean_value(column, value, expected):
    assert clean_value(column, value) == expected


def test_read_rows_drops_bom_and_keeps_multiline_text(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_bytes(b'\xef\xbb\xbfid,comment\n1,"two\nlines, ""quoted"""\n2,\n')
    assert list(read_rows(path)) == [["id", "comment"], ["1", 'two\nlines, "quoted"'], ["2", None]]


def test_read_rows_rejects_short_rows(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text("a,b\n1\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 2"):
        list(read_rows(path))


def test_schema_defines_tables_in_load_order():
    schema = SCHEMA_FILE.read_text(encoding="utf-8")
    positions = [schema.index(f"exists shop.{table}(") for table in TABLES]
    assert positions == sorted(positions)
