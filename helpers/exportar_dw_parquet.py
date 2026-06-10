from pathlib import Path
import os

import duckdb


ROOT_DIR = Path(__file__).resolve().parents[1]
DB_PATH = ROOT_DIR / "db" / "aduana.duckdb"
EXPORT_DIR = ROOT_DIR / "data_lake" / "003gold" / "dw_exports"

TABLES = [
    "dim_acuerdo",
    "dim_aduana",
    "dim_canal",
    "dim_destinacion",
    "dim_fecha",
    "dim_marca",
    "dim_medio_transporte",
    "dim_operacion",
    "dim_pais",
    "dim_producto",
    "dim_regimen",
    "dim_unidad_medida",
    "fact_aduana_item",
]


def sql_path(path: Path) -> str:
    return "'" + str(path).replace("\\", "/").replace("'", "''") + "'"


def main() -> int:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    temp_dir = ROOT_DIR / "data_lake" / "tmp_duckdb"
    temp_dir.mkdir(parents=True, exist_ok=True)
    print(f"Abriendo DuckDB read-only: {DB_PATH}", flush=True)
    con = duckdb.connect(str(DB_PATH), read_only=True)
    try:
        con.execute("SET preserve_insertion_order=false")
        con.execute(f"SET memory_limit='{os.environ.get('ADUANA_DUCKDB_MEMORY', '2GB')}'")
        con.execute(f"SET threads={int(os.environ.get('ADUANA_DUCKDB_THREADS', '4'))}")
        con.execute(f"SET temp_directory='{str(temp_dir).replace(chr(92), '/')}'")
        for table in TABLES:
            output = EXPORT_DIR / f"{table}.parquet"
            filas = con.execute(f"SELECT COUNT(*) FROM dw.{table}").fetchone()[0]
            print(f"Exportando dw.{table} ({filas:,} filas) -> {output}", flush=True)
            if output.exists():
                output.unlink()
            con.execute(f"COPY dw.{table} TO {sql_path(output)} (FORMAT PARQUET)")
            print(f"Exportado dw.{table} -> {output}", flush=True)
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
