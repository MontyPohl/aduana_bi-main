from __future__ import annotations

import os
from datetime import date
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BRONZE_DIR = ROOT_DIR / "data_lake" / "001bronze"
SILVER_DIR = ROOT_DIR / "data_lake" / "002silver"
GOLD_DIR = ROOT_DIR / "data_lake" / "003gold"
DB_PATH = Path(os.environ.get("ADUANA_DB_PATH", ROOT_DIR / "db" / "aduana.duckdb"))

DEFAULT_SUBITEM_CANDIDATES = [
    BRONZE_DIR / "subitems",
]
SUBITEM_SILVER_FILE = SILVER_DIR / "aduana_subitem_clean.parquet"
SUBITEM_SILVER_PARTS_DIR = SILVER_DIR / "subitems_parts"

SIN_INFORMAR = "SIN INFORMAR"
UNKNOWN_DATE = date(1900, 1, 1)

DATE_COLUMNS = ["oficializacion", "cancelacion"]
INTEGER_COLUMNS = ["anio", "item", "subitem"]
NUMERIC_COLUMNS = [
    "cotizacion",
    "cantidad_estadistica",
    "kilo_neto",
    "kilo_bruto",
    "fob_dolar",
    "flete_dolar",
    "seguro_dolar",
    "imponible_dolar",
    "imponible_gs",
    "ajuste_a_incluir",
    "ajuste_a_deducir",
    "derecho",
    "isc",
    "servicio",
    "renta",
    "iva",
    "otros",
    "total",
    "cantidad_subitem",
    "precio_unitario_subitem",
]

ITEM_COLUMNS = [
    "despacho_cifrado",
    "operacion",
    "destinacion",
    "regimen",
    "oficializacion",
    "cancelacion",
    "anio",
    "mes",
    "aduana",
    "cotizacion",
    "medio_transporte",
    "canal",
    "item",
    "pais_origen",
    "pais_procedencia_destino",
    "pais_origen_cod",
    "pais_origen_desc",
    "pais_destino_cod",
    "pais_destino_desc",
    "uso",
    "unidad_medida_estadistica",
    "cantidad_estadistica",
    "kilo_neto",
    "kilo_bruto",
    "fob_dolar",
    "flete_dolar",
    "seguro_dolar",
    "imponible_dolar",
    "imponible_gs",
    "ajuste_a_incluir",
    "ajuste_a_deducir",
    "posicion",
    "rubro",
    "desc_capitulo",
    "desc_posicion",
    "desc_partida",
    "mercaderia",
    "marca_item",
    "acuerdo",
    "derecho",
    "isc",
    "servicio",
    "renta",
    "iva",
    "otros",
    "total",
]
SUBITEM_EXTRA_COLUMNS = [
    "subitem",
    "cantidad_subitem",
    "precio_unitario_subitem",
    "descripcion_subitem",
    "marca_subitem",
]
SUBITEM_COLUMNS = ITEM_COLUMNS + SUBITEM_EXTRA_COLUMNS
