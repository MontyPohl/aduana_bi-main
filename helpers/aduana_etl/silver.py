from __future__ import annotations

import platform
import shutil
from pathlib import Path

platform.machine = lambda: "AMD64"

import duckdb
import pandas as pd

from config import ITEM_COLUMNS, ROOT_DIR, SILVER_DIR, SUBITEM_COLUMNS, SUBITEM_EXTRA_COLUMNS, SUBITEM_SILVER_FILE, SUBITEM_SILVER_PARTS_DIR
from sql_helpers import sql_country_code, sql_country_desc, sql_int, sql_literal, sql_number, sql_text

def write_empty_subitem_silver() -> None:
    if SUBITEM_SILVER_PARTS_DIR.exists():
        shutil.rmtree(SUBITEM_SILVER_PARTS_DIR)
    SUBITEM_SILVER_PARTS_DIR.mkdir(parents=True, exist_ok=True)
    empty_df = pd.DataFrame(
        columns=ITEM_COLUMNS + SUBITEM_EXTRA_COLUMNS
    )
    con = duckdb.connect()
    try:
        con.register("empty_df", empty_df)
        con.execute("COPY empty_df TO ? (FORMAT PARQUET)", [str(SUBITEM_SILVER_PARTS_DIR / "_empty.parquet")])
    finally:
        con.close()

def write_subitem_silver_from_csv(sources: list[Path]) -> None:
    if len(sources) == 1 and sources[0].is_dir():
        source_sql = sql_literal(sources[0] / "*.csv")
    else:
        csv_sources = [path for path in sources if path.suffix.lower() == ".csv"]
        if not csv_sources:
            raise ValueError("No hay CSV de subitems para carga masiva con DuckDB.")
        source_sql = "[" + ", ".join(sql_literal(path) for path in csv_sources) + "]"

    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    temp_dir = ROOT_DIR / "data_lake" / "tmp_duckdb"
    temp_dir.mkdir(parents=True, exist_ok=True)
    output = sql_literal(SUBITEM_SILVER_FILE)
    con = duckdb.connect()
    try:
        con.execute("SET preserve_insertion_order=false")
        con.execute("SET memory_limit='768MB'")
        con.execute("SET threads=1")
        con.execute("SET temp_directory=?", [str(temp_dir)])
        con.execute(
            f"""
            COPY (
                SELECT
                    {sql_text('"DESPACHO CIFRADO"')} AS despacho_cifrado,
                    {sql_text('"OPERACION"')} AS operacion,
                    {sql_text('"DESTINACION"')} AS destinacion,
                    {sql_text('"REGIMEN"')} AS regimen,
                    COALESCE(TRY_STRPTIME("OFICIALIZACION", '%d/%m/%Y')::DATE, DATE '1900-01-01') AS oficializacion,
                    COALESCE(TRY_STRPTIME("CANCELACION", '%d/%m/%Y')::DATE, DATE '1900-01-01') AS cancelacion,
                    {sql_int('"AÑO"')} AS anio,
                    {sql_text('"MES"')} AS mes,
                    {sql_text('"ADUANA"')} AS aduana,
                    {sql_number('"COTIZACION"')} AS cotizacion,
                    {sql_text('"MEDIO TRANSPORTE"')} AS medio_transporte,
                    {sql_text('"CANAL"')} AS canal,
                    {sql_int('"ITEM"')} AS item,
                    {sql_text('"PAIS ORIGEN"')} AS pais_origen,
                    {sql_text('"PAIS PROCEDENCIA/DESTINO"')} AS pais_procedencia_destino,
                    {sql_country_code('"PAIS ORIGEN"')} AS pais_origen_cod,
                    {sql_country_desc('"PAIS ORIGEN"')} AS pais_origen_desc,
                    {sql_country_code('"PAIS PROCEDENCIA/DESTINO"')} AS pais_destino_cod,
                    {sql_country_desc('"PAIS PROCEDENCIA/DESTINO"')} AS pais_destino_desc,
                    {sql_text('"USO"')} AS uso,
                    {sql_text('"UNIDAD MEDIDA ESTADISTICA"')} AS unidad_medida_estadistica,
                    {sql_number('"CANTIDAD ESTADISTICA"')} AS cantidad_estadistica,
                    {sql_number('"KILO NETO"')} AS kilo_neto,
                    {sql_number('"KILO BRUTO"')} AS kilo_bruto,
                    {sql_number('"FOB DOLAR"')} AS fob_dolar,
                    {sql_number('"FLETE DOLAR"')} AS flete_dolar,
                    {sql_number('"SEGURO DOLAR"')} AS seguro_dolar,
                    {sql_number('"IMPONIBLE DOLAR"')} AS imponible_dolar,
                    {sql_number('"IMPONIBLE GS"')} AS imponible_gs,
                    {sql_number('"AJUSTE A INCLUIR"')} AS ajuste_a_incluir,
                    {sql_number('"AJUSTE A DEDUCIR"')} AS ajuste_a_deducir,
                    {sql_text('"POSICION"')} AS posicion,
                    {sql_text('"RUBRO"')} AS rubro,
                    {sql_text('"DESC CAPITULO"')} AS desc_capitulo,
                    {sql_text('"DESC POSICION"')} AS desc_posicion,
                    {sql_text('"DESC PARTIDA"')} AS desc_partida,
                    {sql_text('"MERCADERIA"')} AS mercaderia,
                    {sql_text('"MARCA ITEM"')} AS marca_item,
                    {sql_text('"ACUERDO"')} AS acuerdo,
                    {sql_number('"DERECHO"')} AS derecho,
                    {sql_number('"ISC"')} AS isc,
                    {sql_number('"SERVICIO"')} AS servicio,
                    {sql_number('"RENTA"')} AS renta,
                    {sql_number('"IVA"')} AS iva,
                    {sql_number('"OTROS"')} AS otros,
                    {sql_number('"TOTAL"')} AS total,
                    {sql_int('"NUMERO SUBITEM"')} AS subitem,
                    {sql_number('"CANTIDAD SUBITEM"')} AS cantidad_subitem,
                    {sql_number('"PRECION UNITARIO SUBITEM"')} AS precio_unitario_subitem,
                    {sql_text('"DESC SUBITEM"')} AS descripcion_subitem,
                    {sql_text('"MARCA SUBITEM"')} AS marca_subitem
                FROM read_csv(
                    {source_sql},
                    header=true,
                    all_varchar=true,
                    union_by_name=true,
                    delim=',',
                    quote='"',
                    ignore_errors=true
                )
            ) TO {output} (FORMAT PARQUET);
            """
        )
    finally:
        con.close()

def write_subitem_silver_from_csv_parts(sources: list[Path]) -> None:
    csv_sources = [path for path in sources if path.suffix.lower() == ".csv"]
    if not csv_sources:
        raise ValueError("No hay CSV de subitems para carga masiva con DuckDB.")

    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    if SUBITEM_SILVER_PARTS_DIR.exists():
        shutil.rmtree(SUBITEM_SILVER_PARTS_DIR)
    SUBITEM_SILVER_PARTS_DIR.mkdir(parents=True, exist_ok=True)

    temp_dir = ROOT_DIR / "data_lake" / "tmp_duckdb"
    temp_dir.mkdir(parents=True, exist_ok=True)
    for index, source in enumerate(csv_sources, start=1):
        con = duckdb.connect()
        con.execute("SET preserve_insertion_order=false")
        con.execute("SET memory_limit='768MB'")
        con.execute("SET threads=1")
        con.execute("SET temp_directory=?", [str(temp_dir)])
        try:
            source_sql = sql_literal(source)
            output = sql_literal(SUBITEM_SILVER_PARTS_DIR / f"{source.stem}.parquet")
            print(f"  [{index}/{len(csv_sources)}] Normalizando {source.name}")
            con.execute(
                f"""
                COPY (
                    SELECT
                        {sql_text('"DESPACHO CIFRADO"')} AS despacho_cifrado,
                        {sql_text('"OPERACION"')} AS operacion,
                        {sql_text('"DESTINACION"')} AS destinacion,
                        {sql_text('"REGIMEN"')} AS regimen,
                        COALESCE(TRY_STRPTIME("OFICIALIZACION", '%d/%m/%Y')::DATE, DATE '1900-01-01') AS oficializacion,
                        COALESCE(TRY_STRPTIME("CANCELACION", '%d/%m/%Y')::DATE, DATE '1900-01-01') AS cancelacion,
                        TRY_CAST(REGEXP_EXTRACT(filename, '([0-9]{4})', 1) AS INTEGER) AS anio,
                        {sql_text('"MES"')} AS mes,
                        {sql_text('"ADUANA"')} AS aduana,
                        {sql_number('"COTIZACION"')} AS cotizacion,
                        {sql_text('"MEDIO TRANSPORTE"')} AS medio_transporte,
                        {sql_text('"CANAL"')} AS canal,
                        {sql_int('"ITEM"')} AS item,
                        {sql_text('"PAIS ORIGEN"')} AS pais_origen,
                        {sql_text('"PAIS PROCEDENCIA/DESTINO"')} AS pais_procedencia_destino,
                        {sql_country_code('"PAIS ORIGEN"')} AS pais_origen_cod,
                        {sql_country_desc('"PAIS ORIGEN"')} AS pais_origen_desc,
                        {sql_country_code('"PAIS PROCEDENCIA/DESTINO"')} AS pais_destino_cod,
                        {sql_country_desc('"PAIS PROCEDENCIA/DESTINO"')} AS pais_destino_desc,
                        {sql_text('"USO"')} AS uso,
                        {sql_text('"UNIDAD MEDIDA ESTADISTICA"')} AS unidad_medida_estadistica,
                        {sql_number('"CANTIDAD ESTADISTICA"')} AS cantidad_estadistica,
                        {sql_number('"KILO NETO"')} AS kilo_neto,
                        {sql_number('"KILO BRUTO"')} AS kilo_bruto,
                        {sql_number('"FOB DOLAR"')} AS fob_dolar,
                        {sql_number('"FLETE DOLAR"')} AS flete_dolar,
                        {sql_number('"SEGURO DOLAR"')} AS seguro_dolar,
                        {sql_number('"IMPONIBLE DOLAR"')} AS imponible_dolar,
                        {sql_number('"IMPONIBLE GS"')} AS imponible_gs,
                        {sql_number('"AJUSTE A INCLUIR"')} AS ajuste_a_incluir,
                        {sql_number('"AJUSTE A DEDUCIR"')} AS ajuste_a_deducir,
                        {sql_text('"POSICION"')} AS posicion,
                        {sql_text('"RUBRO"')} AS rubro,
                        {sql_text('"DESC CAPITULO"')} AS desc_capitulo,
                        {sql_text('"DESC POSICION"')} AS desc_posicion,
                        {sql_text('"DESC PARTIDA"')} AS desc_partida,
                        {sql_text('"MERCADERIA"')} AS mercaderia,
                        {sql_text('"MARCA ITEM"')} AS marca_item,
                        {sql_text('"ACUERDO"')} AS acuerdo,
                        {sql_number('"DERECHO"')} AS derecho,
                        {sql_number('"ISC"')} AS isc,
                        {sql_number('"SERVICIO"')} AS servicio,
                        {sql_number('"RENTA"')} AS renta,
                        {sql_number('"IVA"')} AS iva,
                        {sql_number('"OTROS"')} AS otros,
                        {sql_number('"TOTAL"')} AS total,
                        {sql_int('"NUMERO SUBITEM"')} AS subitem,
                        {sql_number('"CANTIDAD SUBITEM"')} AS cantidad_subitem,
                        {sql_number('"PRECION UNITARIO SUBITEM"')} AS precio_unitario_subitem,
                        {sql_text('"DESC SUBITEM"')} AS descripcion_subitem,
                        {sql_text('"MARCA SUBITEM"')} AS marca_subitem
                    FROM read_csv(
                        {source_sql},
                        header=true,
                        all_varchar=true,
                        union_by_name=true,
                        filename=true,
                        delim=',',
                        quote='"',
                        ignore_errors=true
                    )
                ) TO {output} (FORMAT PARQUET);
                """
            )
        finally:
            con.close()

    if SUBITEM_SILVER_FILE.exists():
        SUBITEM_SILVER_FILE.unlink()

def write_subitem_silver_from_parts() -> None:
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    if not SUBITEM_SILVER_PARTS_DIR.exists():
        raise FileNotFoundError(f"No existe la carpeta de subitems silver: {SUBITEM_SILVER_PARTS_DIR}")

    parquet_files = sorted(SUBITEM_SILVER_PARTS_DIR.glob("*.parquet"))
    if not parquet_files:
        raise FileNotFoundError(f"No hay Parquet de subitems en: {SUBITEM_SILVER_PARTS_DIR}")

    columns = ",\n                    ".join(SUBITEM_COLUMNS)
    source = sql_literal(SUBITEM_SILVER_PARTS_DIR / "*.parquet")
    output = sql_literal(SUBITEM_SILVER_FILE)

    con = duckdb.connect()
    try:
        temp_dir = ROOT_DIR / "data_lake" / "tmp_duckdb"
        temp_dir.mkdir(parents=True, exist_ok=True)
        con.execute("SET preserve_insertion_order=false")
        con.execute("SET memory_limit='768MB'")
        con.execute("SET threads=1")
        con.execute("SET temp_directory=?", [str(temp_dir)])
        con.execute(
            f"""
            COPY (
                SELECT
                    {columns}
                FROM read_parquet({source})
            ) TO {output} (FORMAT PARQUET);
            """
        )
    finally:
        con.close()
