from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")

ROOT_DIR = Path(__file__).resolve().parents[1]
HELPERS_DIR = ROOT_DIR / "helpers" / "aduana_etl"
if str(HELPERS_DIR) not in sys.path:
    sys.path.insert(0, str(HELPERS_DIR))

from config import DB_PATH
from warehouse import load_dimensions


def main() -> int:
    try:
        print("ETL 2/3 - Cargar dimensiones", flush=True)
        load_dimensions()
        print("DIMENSIONES OK", flush=True)
        print(f"Base DuckDB: {DB_PATH}", flush=True)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
