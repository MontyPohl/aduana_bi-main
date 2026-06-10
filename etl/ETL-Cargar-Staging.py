from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

ROOT_DIR = Path(__file__).resolve().parents[1]
HELPERS_DIR = ROOT_DIR / "helpers" / "aduana_etl"
if str(HELPERS_DIR) not in sys.path:
    sys.path.insert(0, str(HELPERS_DIR))

import duckdb

from bronze import find_subitem_sources, load_subitem_source
from config import DB_PATH, SILVER_DIR, SUBITEM_SILVER_FILE, SUBITEM_SILVER_PARTS_DIR
from silver import (
    write_empty_subitem_silver,
    write_subitem_silver_from_parts,
    write_subitem_silver_from_csv_parts,
)
from warehouse import load_staging


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ETL 1 - Cargar staging de Aduana")
    parser.add_argument("--subitem-file", help="Ruta a un CSV/XLSX fuente de DNIT a nivel subitem")
    parser.add_argument(
        "--subitem-dir",
        default=None,
        help="Carpeta con CSV/XLSX fuente de DNIT a nivel subitem. Por defecto: data_lake/001bronze/subitems",
    )
    parser.add_argument(
        "--allow-missing-subitem",
        action="store_true",
        help="Permite crear staging vacio si no existen archivos reales de subitems",
    )
    return parser.parse_args()


def preparar_silver(args: argparse.Namespace) -> None:
    subitem_sources = find_subitem_sources(args.subitem_file, args.subitem_dir)
    csv_subitem_sources = [path for path in subitem_sources if path.suffix.lower() == ".csv"]

    if csv_subitem_sources:
        print(f"Normalizando subitems CSV: {len(csv_subitem_sources)} archivo(s)")
        write_subitem_silver_from_csv_parts(csv_subitem_sources)
    else:
        subitem_df = load_subitem_source(subitem_sources, args.allow_missing_subitem)
        if subitem_df.empty:
            write_empty_subitem_silver()
        else:
            if SUBITEM_SILVER_PARTS_DIR.exists():
                shutil.rmtree(SUBITEM_SILVER_PARTS_DIR)
            SUBITEM_SILVER_PARTS_DIR.mkdir(parents=True, exist_ok=True)
            con = duckdb.connect()
            try:
                con.register("subitem_df", subitem_df)
                con.execute(
                    "COPY subitem_df TO ? (FORMAT PARQUET)",
                    [str(SUBITEM_SILVER_PARTS_DIR / "subitems.xlsx.parquet")],
                )
            finally:
                con.close()

    print("Consolidando subitem clean desde subitems")
    write_subitem_silver_from_parts()
    limpiar_intermedios_subitem()


def limpiar_intermedios_subitem() -> None:
    if SUBITEM_SILVER_PARTS_DIR.exists():
        shutil.rmtree(SUBITEM_SILVER_PARTS_DIR)


def main() -> int:
    args = parse_args()
    try:
        print("ETL 1/3 - Cargar staging")
        preparar_silver(args)
        load_staging()
        print("STAGING OK")
        print(f"Base DuckDB: {DB_PATH}")
        print(f"Silver: {SILVER_DIR}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
