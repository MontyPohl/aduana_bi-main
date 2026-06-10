from __future__ import annotations

from pathlib import Path

def sql_literal(value: Path | str) -> str:
    text = str(value).replace("\\", "/").replace("'", "''")
    return f"'{text}'"

def sql_number(column: str) -> str:
    return f"TRY_CAST(REPLACE(REPLACE(NULLIF(TRIM({column}), ''), '.', ''), ',', '.') AS DOUBLE)"

def sql_int(column: str) -> str:
    return f"TRY_CAST({sql_number(column)} AS INTEGER)"

def sql_text(column: str, default: str = "SIN INFORMAR") -> str:
    return f"COALESCE(NULLIF(TRIM(REPLACE(REPLACE({column}, '_x000d_', ' '), CHR(13) || CHR(10), ' ')), ''), '{default}')"

def sql_country_code(column: str) -> str:
    cleaned = sql_text(column)
    return (
        f"CASE WHEN CONTAINS({cleaned}, ' - ') "
        f"THEN SPLIT_PART({cleaned}, ' - ', 1) ELSE {cleaned} END"
    )

def sql_country_desc(column: str) -> str:
    cleaned = sql_text(column)
    return (
        f"CASE WHEN CONTAINS({cleaned}, ' - ') "
        f"THEN SPLIT_PART({cleaned}, ' - ', 2) ELSE {cleaned} END"
    )
