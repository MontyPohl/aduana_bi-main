from __future__ import annotations

import os
from pathlib import Path
from datetime import datetime

import duckdb

from config import DB_PATH, GOLD_DIR, ROOT_DIR, SILVER_DIR


LOG_DIR = ROOT_DIR / "logs"
LOG_FILE = LOG_DIR / "etl_progress.log"

SCHEMA_SQL = """
CREATE SCHEMA IF NOT EXISTS dw;
CREATE SCHEMA IF NOT EXISTS olap;

DROP TABLE IF EXISTS dw.fact_aduana_subitem;
DROP TABLE IF EXISTS dw.fact_aduana_item;
DROP TABLE IF EXISTS dw.dim_fecha;
DROP TABLE IF EXISTS dw.dim_marca;
DROP TABLE IF EXISTS dw.dim_acuerdo;
DROP TABLE IF EXISTS dw.dim_unidad_medida;
DROP TABLE IF EXISTS dw.dim_canal;
DROP TABLE IF EXISTS dw.dim_medio_transporte;
DROP TABLE IF EXISTS dw.dim_producto;
DROP TABLE IF EXISTS dw.dim_pais;
DROP TABLE IF EXISTS dw.dim_aduana;
DROP TABLE IF EXISTS dw.dim_regimen;
DROP TABLE IF EXISTS dw.dim_destinacion;
DROP TABLE IF EXISTS dw.dim_operacion;
DROP VIEW IF EXISTS dw.stg_aduana_subitem;
DROP TABLE IF EXISTS dw.stg_aduana_subitem;
DROP TABLE IF EXISTS dw.stg_aduana_item;
DROP TABLE IF EXISTS dw.stg_aduana;

CREATE TABLE dw.stg_aduana (
    despacho_cifrado VARCHAR,
    operacion VARCHAR,
    destinacion VARCHAR,
    regimen VARCHAR,
    oficializacion DATE,
    cancelacion DATE,
    anio INTEGER,
    mes VARCHAR,
    aduana VARCHAR,
    cotizacion DOUBLE,
    medio_transporte VARCHAR,
    canal VARCHAR,
    item INTEGER,
    pais_origen VARCHAR,
    pais_procedencia_destino VARCHAR,
    pais_origen_cod VARCHAR,
    pais_origen_desc VARCHAR,
    pais_destino_cod VARCHAR,
    pais_destino_desc VARCHAR,
    uso VARCHAR,
    unidad_medida_estadistica VARCHAR,
    cantidad_estadistica DOUBLE,
    kilo_neto DOUBLE,
    kilo_bruto DOUBLE,
    fob_dolar DOUBLE,
    flete_dolar DOUBLE,
    seguro_dolar DOUBLE,
    imponible_dolar DOUBLE,
    imponible_gs DOUBLE,
    ajuste_a_incluir DOUBLE,
    ajuste_a_deducir DOUBLE,
    posicion VARCHAR,
    rubro VARCHAR,
    desc_capitulo VARCHAR,
    desc_posicion VARCHAR,
    desc_partida VARCHAR,
    mercaderia VARCHAR,
    marca_item VARCHAR,
    acuerdo VARCHAR,
    derecho DOUBLE,
    isc DOUBLE,
    servicio DOUBLE,
    renta DOUBLE,
    iva DOUBLE,
    otros DOUBLE,
    total DOUBLE,
    subitem INTEGER,
    cantidad_subitem DOUBLE,
    precio_unitario_subitem DOUBLE,
    descripcion_subitem VARCHAR,
    marca_subitem VARCHAR
);

CREATE TABLE dw.dim_operacion (
    id_operacion INTEGER PRIMARY KEY,
    operacion VARCHAR UNIQUE,
    es_importacion BOOLEAN,
    es_exportacion BOOLEAN
);

CREATE TABLE dw.dim_destinacion (
    id_destinacion INTEGER PRIMARY KEY,
    cod_destinacion VARCHAR UNIQUE,
    descripcion_dest VARCHAR,
    tipo_regimen_base VARCHAR,
    tipo_operacion_base VARCHAR
);

CREATE TABLE dw.dim_regimen (
    id_regimen INTEGER PRIMARY KEY,
    regimen VARCHAR UNIQUE
);

CREATE TABLE dw.dim_aduana (
    id_aduana INTEGER PRIMARY KEY,
    aduana VARCHAR UNIQUE
);

CREATE TABLE dw.dim_pais (
    id_pais INTEGER PRIMARY KEY,
    codigo_pais VARCHAR UNIQUE,
    descripcion_pais VARCHAR
);

CREATE TABLE dw.dim_producto (
    id_producto INTEGER PRIMARY KEY,
    posicion_ncm VARCHAR UNIQUE,
    rubro VARCHAR,
    desc_capitulo VARCHAR,
    desc_posicion VARCHAR,
    desc_partida VARCHAR,
    mercaderia_referencial VARCHAR
);

CREATE TABLE dw.dim_medio_transporte (
    id_medio_transporte INTEGER PRIMARY KEY,
    medio_transporte VARCHAR UNIQUE
);

CREATE TABLE dw.dim_canal (
    id_canal INTEGER PRIMARY KEY,
    canal VARCHAR UNIQUE
);

CREATE TABLE dw.dim_unidad_medida (
    id_unidad_medida INTEGER PRIMARY KEY,
    unidad_medida VARCHAR UNIQUE
);

CREATE TABLE dw.dim_acuerdo (
    id_acuerdo INTEGER PRIMARY KEY,
    acuerdo VARCHAR UNIQUE
);

CREATE TABLE dw.dim_marca (
    id_marca INTEGER PRIMARY KEY,
    marca VARCHAR UNIQUE
);

CREATE TABLE dw.dim_fecha (
    id_fecha INTEGER PRIMARY KEY,
    fecha DATE UNIQUE,
    anio INTEGER,
    mes_numero INTEGER,
    mes_nombre VARCHAR,
    trimestre INTEGER,
    anio_mes VARCHAR
);

CREATE TABLE dw.fact_aduana_item (
    id_fact INTEGER PRIMARY KEY,
    despacho_cifrado VARCHAR,
    item INTEGER,
    subitem INTEGER,
    id_operacion INTEGER,
    id_destinacion INTEGER,
    id_regimen INTEGER,
    id_aduana INTEGER,
    id_pais_origen INTEGER,
    id_pais_destino INTEGER,
    id_producto INTEGER,
    id_medio_transporte INTEGER,
    id_canal INTEGER,
    id_unidad_medida INTEGER,
    id_acuerdo INTEGER,
    id_marca INTEGER,
    id_fecha_oficializacion INTEGER,
    id_fecha_cancelacion INTEGER,
    anio_archivo INTEGER,
    mes_archivo VARCHAR,
    mes_numero_archivo INTEGER,
    uso VARCHAR,
    cantidad_estadistica DOUBLE,
    kilo_neto DOUBLE,
    kilo_bruto DOUBLE,
    fob_usd DOUBLE,
    flete_usd DOUBLE,
    seguro_usd DOUBLE,
    imponible_usd DOUBLE,
    imponible_gs DOUBLE,
    ajuste_incluir DOUBLE,
    ajuste_deducir DOUBLE,
    derecho DOUBLE,
    isc DOUBLE,
    servicio DOUBLE,
    renta DOUBLE,
    iva DOUBLE,
    otros DOUBLE,
    total DOUBLE,
    cantidad_subitem DOUBLE,
    precio_unitario_subitem DOUBLE,
    valor_fob_subitem DOUBLE,
    descripcion_subitem VARCHAR,
    marca_subitem VARCHAR
);
"""

OLAP_VIEWS_SQL = """
CREATE SCHEMA IF NOT EXISTS olap;

CREATE OR REPLACE VIEW olap.vw_kpi_general AS
WITH item_fact AS (
    SELECT *
    FROM (
        SELECT
            f.*,
            ROW_NUMBER() OVER (
                PARTITION BY despacho_cifrado, item
                ORDER BY subitem NULLS LAST, id_fact
            ) AS rn
        FROM dw.fact_aduana_item f
    ) t
    WHERE rn = 1
)
SELECT
    (SELECT COUNT(*) FROM dw.fact_aduana_item) AS cantidad_subitems,
    COUNT(*) AS cantidad_items,
    COUNT(DISTINCT despacho_cifrado) AS cantidad_despachos,
    SUM(cantidad_estadistica) AS cantidad_estadistica,
    SUM(kilo_neto) AS kilo_neto,
    SUM(kilo_bruto) AS kilo_bruto,
    SUM(fob_usd) AS fob_usd,
    SUM(flete_usd) AS flete_usd,
    SUM(seguro_usd) AS seguro_usd,
    SUM(imponible_usd) AS imponible_usd,
    SUM(imponible_gs) AS imponible_gs,
    SUM(total) AS total_tributos_gs
FROM item_fact;

CREATE OR REPLACE VIEW olap.vw_temporal_mensual AS
WITH item_fact AS (
    SELECT *
    FROM (
        SELECT
            f.*,
            ROW_NUMBER() OVER (
                PARTITION BY despacho_cifrado, item
                ORDER BY subitem NULLS LAST, id_fact
            ) AS rn
        FROM dw.fact_aduana_item f
    ) t
    WHERE rn = 1
)
SELECT
    f.anio_archivo AS anio,
    f.mes_numero_archivo AS mes_numero,
    f.mes_archivo AS mes_nombre,
    CAST(f.anio_archivo AS VARCHAR) || '-' || LPAD(CAST(f.mes_numero_archivo AS VARCHAR), 2, '0') AS anio_mes,
    op.operacion,
    COUNT(*) AS cantidad_items,
    COUNT(DISTINCT f.despacho_cifrado) AS cantidad_despachos,
    SUM(f.fob_usd) AS fob_usd,
    SUM(f.imponible_usd) AS imponible_usd,
    SUM(f.total) AS total_tributos_gs
FROM item_fact f
JOIN dw.dim_operacion op ON f.id_operacion = op.id_operacion
GROUP BY 1, 2, 3, 4, 5;

CREATE OR REPLACE VIEW olap.vw_geografico_pais AS
WITH item_fact AS (
    SELECT *
    FROM (
        SELECT
            f.*,
            ROW_NUMBER() OVER (
                PARTITION BY despacho_cifrado, item
                ORDER BY subitem NULLS LAST, id_fact
            ) AS rn
        FROM dw.fact_aduana_item f
    ) t
    WHERE rn = 1
)
SELECT
    op.operacion,
    po.codigo_pais AS pais_origen_cod,
    po.descripcion_pais AS pais_origen,
    pd.codigo_pais AS pais_destino_cod,
    pd.descripcion_pais AS pais_destino,
    COUNT(*) AS cantidad_items,
    SUM(f.kilo_neto) AS kilo_neto,
    SUM(f.fob_usd) AS fob_usd,
    SUM(f.imponible_usd) AS imponible_usd,
    SUM(f.total) AS total_tributos_gs
FROM item_fact f
JOIN dw.dim_operacion op ON f.id_operacion = op.id_operacion
JOIN dw.dim_pais po ON f.id_pais_origen = po.id_pais
JOIN dw.dim_pais pd ON f.id_pais_destino = pd.id_pais
GROUP BY 1, 2, 3, 4, 5;

CREATE OR REPLACE VIEW olap.vw_producto_ranking AS
WITH item_fact AS (
    SELECT *
    FROM (
        SELECT
            f.*,
            ROW_NUMBER() OVER (
                PARTITION BY despacho_cifrado, item
                ORDER BY subitem NULLS LAST, id_fact
            ) AS rn
        FROM dw.fact_aduana_item f
    ) t
    WHERE rn = 1
)
SELECT
    p.posicion_ncm,
    p.rubro,
    p.desc_capitulo,
    COUNT(*) AS cantidad_items,
    SUM(f.cantidad_estadistica) AS cantidad_estadistica,
    SUM(f.kilo_neto) AS kilo_neto,
    SUM(f.fob_usd) AS fob_usd,
    SUM(f.imponible_usd) AS imponible_usd,
    SUM(f.total) AS total_tributos_gs
FROM item_fact f
JOIN dw.dim_producto p ON f.id_producto = p.id_producto
GROUP BY 1, 2, 3;

CREATE OR REPLACE VIEW olap.vw_aduana_operacion AS
WITH item_fact AS (
    SELECT *
    FROM (
        SELECT
            f.*,
            ROW_NUMBER() OVER (
                PARTITION BY despacho_cifrado, item
                ORDER BY subitem NULLS LAST, id_fact
            ) AS rn
        FROM dw.fact_aduana_item f
    ) t
    WHERE rn = 1
)
SELECT
    a.aduana,
    op.operacion,
    r.regimen,
    c.canal,
    COUNT(*) AS cantidad_items,
    COUNT(DISTINCT f.despacho_cifrado) AS cantidad_despachos,
    SUM(f.kilo_bruto) AS kilo_bruto,
    SUM(f.fob_usd) AS fob_usd,
    SUM(f.imponible_usd) AS imponible_usd,
    SUM(f.total) AS total_tributos_gs
FROM item_fact f
JOIN dw.dim_aduana a ON f.id_aduana = a.id_aduana
JOIN dw.dim_operacion op ON f.id_operacion = op.id_operacion
JOIN dw.dim_regimen r ON f.id_regimen = r.id_regimen
JOIN dw.dim_canal c ON f.id_canal = c.id_canal
GROUP BY 1, 2, 3, 4;

CREATE OR REPLACE VIEW olap.vw_relacion_cif_fob AS
WITH item_fact AS (
    SELECT *
    FROM (
        SELECT
            f.*,
            ROW_NUMBER() OVER (
                PARTITION BY despacho_cifrado, item
                ORDER BY subitem NULLS LAST, id_fact
            ) AS rn
        FROM dw.fact_aduana_item f
    ) t
    WHERE rn = 1
)
SELECT
    op.operacion,
    p.posicion_ncm,
    p.rubro,
    pd.descripcion_pais AS pais_destino,
    SUM(f.fob_usd) AS fob_usd,
    SUM(f.imponible_usd) AS cif_aproximado_usd,
    CASE
        WHEN SUM(f.fob_usd) = 0 THEN NULL
        ELSE SUM(f.imponible_usd) / SUM(f.fob_usd)
    END AS ratio_cif_fob
FROM item_fact f
JOIN dw.dim_operacion op ON f.id_operacion = op.id_operacion
JOIN dw.dim_producto p ON f.id_producto = p.id_producto
JOIN dw.dim_pais pd ON f.id_pais_destino = pd.id_pais
GROUP BY 1, 2, 3, 4;
"""


def log_progress(message: str) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    text = f"{datetime.now().isoformat(timespec='seconds')} {message}"
    print(message, flush=True)
    with LOG_FILE.open("a", encoding="utf-8") as log_file:
        log_file.write(text + "\n")


def sql_string(value: Path) -> str:
    return "'" + str(value).replace("\\", "/").replace("'", "''") + "'"


def connect_database() -> duckdb.DuckDBPyConnection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = ROOT_DIR / "data_lake" / "tmp_duckdb"
    temp_dir.mkdir(parents=True, exist_ok=True)
    log_progress(f"Abriendo DuckDB: {DB_PATH}")
    con = duckdb.connect(str(DB_PATH))
    log_progress("DuckDB abierto")
    con.execute("SET preserve_insertion_order=false")
    log_progress("SET preserve_insertion_order=false")
    con.execute(f"SET memory_limit='{os.environ.get('ADUANA_DUCKDB_MEMORY', '2GB')}'")
    log_progress("SET memory_limit")
    con.execute(f"SET threads={int(os.environ.get('ADUANA_DUCKDB_THREADS', '4'))}")
    log_progress("SET threads")
    con.execute(f"SET temp_directory={sql_string(temp_dir)}")
    log_progress("SET temp_directory")
    return con


def register_staging(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        "INSERT INTO dw.stg_aduana SELECT * FROM read_parquet(?)",
        [str(SILVER_DIR / "aduana_subitem_clean.parquet")],
    )


def insert_dates(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        INSERT INTO dw.dim_fecha
        SELECT
            ROW_NUMBER() OVER (ORDER BY fecha) AS id_fecha,
            fecha,
            EXTRACT(YEAR FROM fecha)::INTEGER AS anio,
            EXTRACT(MONTH FROM fecha)::INTEGER AS mes_numero,
            CASE EXTRACT(MONTH FROM fecha)::INTEGER
                WHEN 1 THEN 'ENERO' WHEN 2 THEN 'FEBRERO' WHEN 3 THEN 'MARZO'
                WHEN 4 THEN 'ABRIL' WHEN 5 THEN 'MAYO' WHEN 6 THEN 'JUNIO'
                WHEN 7 THEN 'JULIO' WHEN 8 THEN 'AGOSTO' WHEN 9 THEN 'SEPTIEMBRE'
                WHEN 10 THEN 'OCTUBRE' WHEN 11 THEN 'NOVIEMBRE' WHEN 12 THEN 'DICIEMBRE'
            END AS mes_nombre,
            CAST(FLOOR((EXTRACT(MONTH FROM fecha)::INTEGER - 1) / 3) + 1 AS INTEGER) AS trimestre,
            STRFTIME(fecha, '%Y-%m') AS anio_mes
        FROM (
            SELECT oficializacion AS fecha FROM dw.stg_aduana WHERE oficializacion IS NOT NULL
            UNION
            SELECT cancelacion AS fecha FROM dw.stg_aduana WHERE cancelacion IS NOT NULL
        ) d
        ORDER BY fecha;
        """
    )


def insert_dimensions(con: duckdb.DuckDBPyConnection) -> None:
    log_progress("  dim_operacion")
    con.execute(
        """
        INSERT INTO dw.dim_operacion
        SELECT
            ROW_NUMBER() OVER (ORDER BY operacion) AS id_operacion,
            operacion,
            UPPER(operacion) = 'IMPORTACION' AS es_importacion,
            UPPER(operacion) = 'EXPORTACION' AS es_exportacion
        FROM (SELECT DISTINCT operacion FROM dw.stg_aduana) t;
        """
    )
    log_progress("  dim_destinacion")
    con.execute(
        """
        INSERT INTO dw.dim_destinacion
        SELECT
            ROW_NUMBER() OVER (ORDER BY destinacion) AS id_destinacion,
            destinacion AS cod_destinacion,
            destinacion AS descripcion_dest,
            ARG_MAX(regimen, LENGTH(COALESCE(regimen, ''))) AS tipo_regimen_base,
            ARG_MAX(operacion, LENGTH(COALESCE(operacion, ''))) AS tipo_operacion_base
        FROM dw.stg_aduana
        GROUP BY destinacion
        ORDER BY destinacion;
        """
    )
    simple_dims = [
        ("dim_regimen", "id_regimen", "regimen", "regimen"),
        ("dim_aduana", "id_aduana", "aduana", "aduana"),
        ("dim_medio_transporte", "id_medio_transporte", "medio_transporte", "medio_transporte"),
        ("dim_canal", "id_canal", "canal", "canal"),
        ("dim_unidad_medida", "id_unidad_medida", "unidad_medida", "unidad_medida_estadistica"),
        ("dim_acuerdo", "id_acuerdo", "acuerdo", "acuerdo"),
        ("dim_marca", "id_marca", "marca", "marca_item"),
    ]
    for table, id_col, dim_col, source_col in simple_dims:
        log_progress(f"  {table}")
        con.execute(
            f"""
            INSERT INTO dw.{table}
            SELECT
                ROW_NUMBER() OVER (ORDER BY {source_col}) AS {id_col},
                {source_col} AS {dim_col}
            FROM (SELECT DISTINCT {source_col} FROM dw.stg_aduana) t;
            """
        )
    log_progress("  dim_pais")
    con.execute(
        """
        INSERT INTO dw.dim_pais
        SELECT
            ROW_NUMBER() OVER (ORDER BY codigo_pais) AS id_pais,
            codigo_pais,
            MAX(descripcion_pais) AS descripcion_pais
        FROM (
            SELECT pais_origen_cod AS codigo_pais, pais_origen_desc AS descripcion_pais FROM dw.stg_aduana
            UNION ALL
            SELECT pais_destino_cod AS codigo_pais, pais_destino_desc AS descripcion_pais FROM dw.stg_aduana
        ) p
        GROUP BY codigo_pais
        ORDER BY codigo_pais;
        """
    )
    log_progress("  dim_producto")
    con.execute(
        """
        INSERT INTO dw.dim_producto
        SELECT
            ROW_NUMBER() OVER (ORDER BY posicion) AS id_producto,
            posicion AS posicion_ncm,
            ARG_MAX(rubro, LENGTH(COALESCE(rubro, ''))) AS rubro,
            ARG_MAX(desc_capitulo, LENGTH(COALESCE(desc_capitulo, ''))) AS desc_capitulo,
            ARG_MAX(desc_posicion, LENGTH(COALESCE(desc_posicion, ''))) AS desc_posicion,
            ARG_MAX(desc_partida, LENGTH(COALESCE(desc_partida, ''))) AS desc_partida,
            ARG_MAX(mercaderia, LENGTH(COALESCE(mercaderia, ''))) AS mercaderia_referencial
        FROM (
            SELECT posicion, rubro, desc_capitulo, desc_posicion, desc_partida, mercaderia
            FROM dw.stg_aduana
        ) productos
        GROUP BY posicion
        ORDER BY posicion;
        """
    )
    log_progress("  dim_fecha")
    insert_dates(con)


def insert_fact_item(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(
        """
        INSERT INTO dw.fact_aduana_item (
            id_fact,
            despacho_cifrado,
            item,
            subitem,
            id_operacion,
            id_destinacion,
            id_regimen,
            id_aduana,
            id_pais_origen,
            id_pais_destino,
            id_producto,
            id_medio_transporte,
            id_canal,
            id_unidad_medida,
            id_acuerdo,
            id_marca,
            id_fecha_oficializacion,
            id_fecha_cancelacion,
            anio_archivo,
            mes_archivo,
            mes_numero_archivo,
            uso,
            cantidad_estadistica,
            kilo_neto,
            kilo_bruto,
            fob_usd,
            flete_usd,
            seguro_usd,
            imponible_usd,
            imponible_gs,
            ajuste_incluir,
            ajuste_deducir,
            derecho,
            isc,
            servicio,
            renta,
            iva,
            otros,
            total,
            cantidad_subitem,
            precio_unitario_subitem,
            valor_fob_subitem,
            descripcion_subitem,
            marca_subitem
        )
        SELECT
            ROW_NUMBER() OVER (ORDER BY s.despacho_cifrado, s.item, s.subitem) AS id_fact,
            s.despacho_cifrado,
            s.item,
            s.subitem,
            o.id_operacion,
            d.id_destinacion,
            r.id_regimen,
            a.id_aduana,
            po.id_pais AS id_pais_origen,
            pd.id_pais AS id_pais_destino,
            p.id_producto,
            mt.id_medio_transporte,
            c.id_canal,
            um.id_unidad_medida,
            ac.id_acuerdo,
            m.id_marca,
            fo.id_fecha AS id_fecha_oficializacion,
            fc.id_fecha AS id_fecha_cancelacion,
            s.anio AS anio_archivo,
            s.mes AS mes_archivo,
            CASE UPPER(s.mes)
                WHEN 'ENERO' THEN 1
                WHEN 'FEBRERO' THEN 2
                WHEN 'MARZO' THEN 3
                WHEN 'ABRIL' THEN 4
                WHEN 'MAYO' THEN 5
                WHEN 'JUNIO' THEN 6
                WHEN 'JULIO' THEN 7
                WHEN 'AGOSTO' THEN 8
                WHEN 'SEPTIEMBRE' THEN 9
                WHEN 'OCTUBRE' THEN 10
                WHEN 'NOVIEMBRE' THEN 11
                WHEN 'DICIEMBRE' THEN 12
                ELSE NULL
            END AS mes_numero_archivo,
            s.uso,
            s.cantidad_estadistica,
            s.kilo_neto,
            s.kilo_bruto,
            s.fob_dolar,
            s.flete_dolar,
            s.seguro_dolar,
            s.imponible_dolar,
            s.imponible_gs,
            s.ajuste_a_incluir,
            s.ajuste_a_deducir,
            s.derecho,
            s.isc,
            s.servicio,
            s.renta,
            s.iva,
            s.otros,
            s.total,
            s.cantidad_subitem,
            s.precio_unitario_subitem,
            s.cantidad_subitem * s.precio_unitario_subitem AS valor_fob_subitem,
            s.descripcion_subitem,
            s.marca_subitem
        FROM dw.stg_aduana s
        JOIN dw.dim_operacion o ON s.operacion = o.operacion
        JOIN dw.dim_destinacion d ON s.destinacion = d.cod_destinacion
        JOIN dw.dim_regimen r ON s.regimen = r.regimen
        JOIN dw.dim_aduana a ON s.aduana = a.aduana
        JOIN dw.dim_pais po ON s.pais_origen_cod = po.codigo_pais
        JOIN dw.dim_pais pd ON s.pais_destino_cod = pd.codigo_pais
        JOIN dw.dim_producto p ON s.posicion = p.posicion_ncm
        JOIN dw.dim_medio_transporte mt ON s.medio_transporte = mt.medio_transporte
        JOIN dw.dim_canal c ON s.canal = c.canal
        JOIN dw.dim_unidad_medida um ON s.unidad_medida_estadistica = um.unidad_medida
        JOIN dw.dim_acuerdo ac ON s.acuerdo = ac.acuerdo
        JOIN dw.dim_marca m ON s.marca_item = m.marca
        JOIN dw.dim_fecha fo ON s.oficializacion = fo.fecha
        JOIN dw.dim_fecha fc ON s.cancelacion = fc.fecha;
        """
    )


def ensure_fact_period_columns(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("ALTER TABLE dw.fact_aduana_item ADD COLUMN IF NOT EXISTS anio_archivo INTEGER")
    con.execute("ALTER TABLE dw.fact_aduana_item ADD COLUMN IF NOT EXISTS mes_archivo VARCHAR")
    con.execute("ALTER TABLE dw.fact_aduana_item ADD COLUMN IF NOT EXISTS mes_numero_archivo INTEGER")


def reset_dimensions_and_facts(con: duckdb.DuckDBPyConnection) -> None:
    tables = [
        "fact_aduana_item",
        "dim_fecha",
        "dim_marca",
        "dim_acuerdo",
        "dim_unidad_medida",
        "dim_canal",
        "dim_medio_transporte",
        "dim_producto",
        "dim_pais",
        "dim_aduana",
        "dim_regimen",
        "dim_destinacion",
        "dim_operacion",
    ]
    for table in tables:
        con.execute(f"DELETE FROM dw.{table}")


def validate_model(con: duckdb.DuckDBPyConnection) -> None:
    stg_count = con.execute("SELECT COUNT(*) FROM dw.stg_aduana").fetchone()[0]
    fact_count = con.execute("SELECT COUNT(*) FROM dw.fact_aduana_item").fetchone()[0]
    if stg_count != fact_count:
        raise AssertionError(f"Granularidad invalida: staging={stg_count}, fact={fact_count}")

    duplicate_products = con.execute(
        """
        SELECT COUNT(*)
        FROM (
            SELECT posicion_ncm
            FROM dw.dim_producto
            GROUP BY 1
            HAVING COUNT(*) > 1
        ) d;
        """
    ).fetchone()[0]
    if duplicate_products:
        raise AssertionError(f"dim_producto tiene {duplicate_products} posiciones NCM duplicadas")

    null_fk_total = con.execute(
        """
        SELECT
            SUM((id_operacion IS NULL)::INTEGER) +
            SUM((id_destinacion IS NULL)::INTEGER) +
            SUM((id_regimen IS NULL)::INTEGER) +
            SUM((id_aduana IS NULL)::INTEGER) +
            SUM((id_pais_origen IS NULL)::INTEGER) +
            SUM((id_pais_destino IS NULL)::INTEGER) +
            SUM((id_producto IS NULL)::INTEGER) +
            SUM((id_medio_transporte IS NULL)::INTEGER) +
            SUM((id_canal IS NULL)::INTEGER) +
            SUM((id_unidad_medida IS NULL)::INTEGER) +
            SUM((id_acuerdo IS NULL)::INTEGER) +
            SUM((id_marca IS NULL)::INTEGER) +
            SUM((id_fecha_oficializacion IS NULL)::INTEGER) +
            SUM((id_fecha_cancelacion IS NULL)::INTEGER)
        FROM dw.fact_aduana_item;
        """
    ).fetchone()[0]
    if null_fk_total:
        raise AssertionError(f"Existen {null_fk_total} claves foraneas nulas en fact_aduana_item")


def clean_gold_outputs() -> None:
    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    for parquet_file in GOLD_DIR.glob("*.parquet"):
        parquet_file.unlink()


def load_staging() -> None:
    con = connect_database()
    try:
        print("Creando esquema DW")
        con.execute(SCHEMA_SQL)
        print("Registrando staging")
        register_staging(con)
    finally:
        con.close()


def load_dimensions() -> None:
    con = connect_database()
    try:
        log_progress("Cargando dimensiones")
        reset_dimensions_and_facts(con)
        log_progress("Dimensiones/fact limpiadas")
        insert_dimensions(con)
        log_progress("Dimensiones cargadas")
    finally:
        con.close()


def load_facts() -> None:
    con = connect_database()
    try:
        ensure_fact_period_columns(con)
        con.execute("DELETE FROM dw.fact_aduana_item")
        log_progress("Cargando fact_aduana_item")
        insert_fact_item(con)
        log_progress("Creando vistas OLAP")
        con.execute(OLAP_VIEWS_SQL)
        log_progress("Validando modelo")
        validate_model(con)
        clean_gold_outputs()
        log_progress("Fact/OLAP validado")
    finally:
        con.close()


def build_database() -> None:
    load_staging()
    load_dimensions()
    load_facts()
