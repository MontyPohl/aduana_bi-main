from __future__ import annotations

import platform
import re
import unicodedata
from typing import Iterable

platform.machine = lambda: "AMD64"

import pandas as pd

from config import DATE_COLUMNS, INTEGER_COLUMNS, NUMERIC_COLUMNS, SIN_INFORMAR, UNKNOWN_DATE

def normalize_column_name(name: object) -> str:
    text = "" if name is None else str(name)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    aliases = {
        "ao": "anio",
        "ano": "anio",
        "cod": "cod_destinacion",
        "sub_item": "subitem",
        "nro_sub_item": "subitem",
        "nro_subitem": "subitem",
        "numero_sub_item": "subitem",
        "numero_subitem": "subitem",
        "item_sub_item": "subitem",
        "item_subitem": "subitem",
        "descripcion_sub_item": "descripcion_subitem",
        "desc_subitem": "descripcion_subitem",
        "desc_sub_item": "descripcion_subitem",
        "pais_procedencia_destino": "pais_procedencia_destino",
        "pais_procedenciadestino": "pais_procedencia_destino",
        "unidad_medida_est": "unidad_medida_estadistica",
        "fob_usd": "fob_dolar",
        "flete_usd": "flete_dolar",
        "seguro_usd": "seguro_dolar",
        "imponible_usd": "imponible_dolar",
        "ajuste_incluir": "ajuste_a_incluir",
        "ajuste_deducir": "ajuste_a_deducir",
        "descripcin": "descripcion_dest",
        "descripcion": "descripcion_dest",
        "cd": "cod_destinacion",
        "import_export": "tipo_operacion_base",
        "import_export_": "tipo_operacion_base",
        "import_exportacion": "tipo_operacion_base",
        "suspensivo_definitivo_temporal": "tipo_regimen_base",
    }
    return aliases.get(text, text)

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [normalize_column_name(col) for col in df.columns]
    return df

def clean_text(value: object) -> object:
    if pd.isna(value):
        return pd.NA
    text = str(value).replace("_x000d_", " ").replace("\r", " ").replace("\n", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text if text else pd.NA

def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    text_columns = [col for col in df.columns if col not in NUMERIC_COLUMNS + INTEGER_COLUMNS + DATE_COLUMNS]
    for col in text_columns:
        df[col] = df[col].map(clean_text)
    return df

def parse_number(value: object) -> float | pd.NA:
    if pd.isna(value):
        return pd.NA
    text = str(value).strip()
    if text == "":
        return pd.NA
    text = text.replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")
    else:
        text = text.replace(",", ".")
    return pd.to_numeric(text, errors="coerce")

def normalize_types(df: pd.DataFrame) -> pd.DataFrame:
    for col in DATE_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce", dayfirst=True).dt.date
            df[col] = df[col].fillna(UNKNOWN_DATE)
    for col in NUMERIC_COLUMNS:
        if col in df.columns:
            df[col] = df[col].map(parse_number).astype("Float64")
    for col in INTEGER_COLUMNS:
        if col in df.columns:
            df[col] = df[col].map(parse_number).astype("Int64")
    return df

def split_country(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    values = series.fillna(SIN_INFORMAR).astype(str).str.strip()
    parts = values.str.split(" - ", n=1, expand=True)
    code = parts[0].replace("", SIN_INFORMAR).fillna(SIN_INFORMAR)
    desc = parts[1] if parts.shape[1] > 1 else pd.Series([SIN_INFORMAR] * len(values))
    desc = desc.replace("", SIN_INFORMAR).fillna(SIN_INFORMAR)
    return code, desc

def ensure_columns(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    df = df.copy()
    for col in columns:
        if col not in df.columns:
            df[col] = pd.NA
    return df[list(columns)]

def fill_dimension_defaults(df: pd.DataFrame) -> pd.DataFrame:
    default_columns = [
        "operacion",
        "destinacion",
        "regimen",
        "aduana",
        "medio_transporte",
        "canal",
        "unidad_medida_estadistica",
        "posicion",
        "rubro",
        "desc_capitulo",
        "desc_posicion",
        "desc_partida",
        "mercaderia",
        "marca_item",
        "acuerdo",
        "uso",
        "pais_origen",
        "pais_procedencia_destino",
        "pais_origen_cod",
        "pais_origen_desc",
        "pais_destino_cod",
        "pais_destino_desc",
    ]
    for col in default_columns:
        if col in df.columns:
            df[col] = df[col].fillna(SIN_INFORMAR).replace("", SIN_INFORMAR)
    return df
