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

from config import DB_PATH, GOLD_DIR
from warehouse import load_facts


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="ETL 3 - Cargar fact principal y vistas OLAP")
    parser.add_argument(
        "--reset-gold",
        action="store_true",
        help="Elimina data_lake/003gold antes de regenerar salidas finales",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        print("ETL 3/3 - Cargar tabla de hechos")
        if args.reset_gold and GOLD_DIR.exists():
            shutil.rmtree(GOLD_DIR)
        load_facts()
        print("FACT/OLAP OK")
        print(f"Base DuckDB: {DB_PATH}")
        print(f"Gold: {GOLD_DIR}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
