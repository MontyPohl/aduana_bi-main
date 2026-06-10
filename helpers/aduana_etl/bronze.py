from __future__ import annotations

import platform
from pathlib import Path

platform.machine = lambda: "AMD64"

import pandas as pd

from config import DEFAULT_SUBITEM_CANDIDATES, ITEM_COLUMNS, ROOT_DIR, SIN_INFORMAR, SUBITEM_EXTRA_COLUMNS
from transforms import clean_text_columns, ensure_columns, fill_dimension_defaults, normalize_columns, normalize_types, split_country

def resolve_project_path(value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = ROOT_DIR / path
    return path

def find_subitem_sources(explicit_path: str | None, explicit_dir: str | None) -> list[Path]:
    candidates: list[Path] = []
    if explicit_path:
        path = resolve_project_path(explicit_path)
        return [path]
    if explicit_dir:
        directory = resolve_project_path(explicit_dir)
        if directory.exists():
            candidates.extend(sorted(directory.glob("*.csv")))
            candidates.extend(sorted(directory.glob("*.xlsx")))
        return candidates
    for path in DEFAULT_SUBITEM_CANDIDATES:
        if path.exists():
            if path.is_dir():
                candidates.extend(sorted(path.glob("*.csv")))
                candidates.extend(sorted(path.glob("*.xlsx")))
            else:
                candidates.append(path)
    unique_sources = []
    seen = set()
    for path in candidates:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            unique_sources.append(path)
    return unique_sources

def read_tabular_source(path: Path) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path, sep=None, engine="python", quotechar='"', dtype=str, on_bad_lines="skip")
    if suffix in {".xlsx", ".xls"}:
        return pd.read_excel(path, dtype=str)
    raise ValueError(f"Formato no soportado para subitems: {path}")

def normalize_subitem_frame(df: pd.DataFrame, source_name: str, allow_missing: bool) -> pd.DataFrame:
    df = normalize_columns(df)
    candidate_cols = [col for col in df.columns if col in {"subitem", "nro_subitem", "numero_subitem", "item_subitem"}]
    if not candidate_cols:
        message = f"El archivo {source_name} no contiene una columna de subitem real."
        if allow_missing:
            print(f"AVISO: {message}")
            return pd.DataFrame(columns=ITEM_COLUMNS + SUBITEM_EXTRA_COLUMNS)
        raise ValueError(message)

    subitem_col = candidate_cols[0]
    df = df.rename(columns={subitem_col: "subitem"})
    if "descripcion_subitem" not in df.columns:
        df["descripcion_subitem"] = pd.NA
    df = clean_text_columns(df)
    df = normalize_types(df)
    if "pais_origen" in df.columns:
        df["pais_origen_cod"], df["pais_origen_desc"] = split_country(df["pais_origen"])
    if "pais_procedencia_destino" in df.columns:
        df["pais_destino_cod"], df["pais_destino_desc"] = split_country(df["pais_procedencia_destino"])
    df = ensure_columns(df, ITEM_COLUMNS + SUBITEM_EXTRA_COLUMNS)
    return fill_dimension_defaults(df)

def find_subitem_file(explicit_path: str | None) -> Path | None:
    if explicit_path:
        path = Path(explicit_path)
        if not path.is_absolute():
            path = ROOT_DIR / path
        return path
    for path in DEFAULT_SUBITEM_CANDIDATES:
        if path.exists():
            return path
    return None

def load_subitem_source(sources: list[Path], allow_missing: bool) -> pd.DataFrame:
    existing_sources = [path for path in sources if path.exists()]
    if not existing_sources:
        message = (
            "No se encontraron archivos reales de subitems. Coloque los 12 CSV en "
            "data_lake/001bronze/subitems, o use --subitem-dir/--subitem-file. "
            "No se generan datos ficticios."
        )
        if allow_missing:
            print(f"AVISO: {message}")
            return pd.DataFrame(columns=ITEM_COLUMNS + SUBITEM_EXTRA_COLUMNS)
        raise FileNotFoundError(message)

    frames = []
    for source in existing_sources:
        raw_df = read_tabular_source(source)
        frame = normalize_subitem_frame(raw_df, str(source), allow_missing)
        if not frame.empty:
            frames.append(frame)
    if not frames:
        return pd.DataFrame(columns=ITEM_COLUMNS + SUBITEM_EXTRA_COLUMNS)
    return pd.concat(frames, ignore_index=True)
