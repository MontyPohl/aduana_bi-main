from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).with_name("analitica-vistas.py")
SPEC = importlib.util.spec_from_file_location("analitica_vistas", MODULE_PATH)

if SPEC is None or SPEC.loader is None:
    raise ImportError(f"No se pudo cargar {MODULE_PATH}")

module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)

VIEWS_SQL = module.VIEWS_SQL
