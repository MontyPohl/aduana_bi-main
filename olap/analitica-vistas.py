from __future__ import annotations

import argparse
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from helpers.aduana_etl.config import DB_PATH


VIEWS_SQL = """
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Crear vistas OLAP desde Python")
    parser.add_argument(
        "--contar",
        action="store_true",
        help="Calcula COUNT(*) de cada vista. Puede tardar varios minutos con millones de filas.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    print("=== CREANDO VISTAS OLAP ===\n")
    print(f"Base DuckDB: {DB_PATH}")
    print("Proceso   : Python + DuckDB + pandas\n")

    con = duckdb.connect(str(DB_PATH))
    try:
        con.execute(VIEWS_SQL)

        views = [
            "olap.vw_kpi_general",
            "olap.vw_temporal_mensual",
            "olap.vw_geografico_pais",
            "olap.vw_producto_ranking",
            "olap.vw_aduana_operacion",
            "olap.vw_relacion_cif_fob",
        ]

        if args.contar:
            resumen = pd.DataFrame(
                [
                    {
                        "vista": view_name,
                        "filas": con.execute(f"SELECT COUNT(*) FROM {view_name}").fetchone()[0],
                    }
                    for view_name in views
                ]
            )
        else:
            resumen = pd.DataFrame(
                [{"vista": view_name, "estado": "creada"} for view_name in views]
            )
        print(resumen.to_string(index=False))

        print("\nVISTAS OLAP OK")
    finally:
        con.close()


if __name__ == "__main__":
    main()
