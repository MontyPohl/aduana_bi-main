from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from helpers.aduana_etl.config import DB_PATH
from olap.analitica_vistas_import import VIEWS_SQL


AGG_SQL = """
CREATE SCHEMA IF NOT EXISTS olap;

CREATE OR REPLACE TABLE olap.agg_temporal_mensual AS
SELECT
    anio,
    mes_numero,
    mes_nombre,
    anio_mes,
    operacion,
    SUM(cantidad_items) AS cantidad_items,
    SUM(cantidad_despachos) AS cantidad_despachos,
    SUM(fob_usd) AS fob_usd,
    SUM(imponible_usd) AS cif_aproximado_usd,
    SUM(total_tributos_gs) AS total_tributos_gs
FROM olap.vw_temporal_mensual
GROUP BY 1, 2, 3, 4, 5;

CREATE OR REPLACE TABLE olap.agg_geografico_pais AS
SELECT
    operacion,
    pais_origen_cod,
    pais_origen,
    pais_destino_cod,
    pais_destino,
    SUM(cantidad_items) AS cantidad_items,
    SUM(kilo_neto) AS kilo_neto,
    SUM(fob_usd) AS fob_usd,
    SUM(imponible_usd) AS cif_aproximado_usd,
    SUM(total_tributos_gs) AS total_tributos_gs
FROM olap.vw_geografico_pais
GROUP BY 1, 2, 3, 4, 5;

CREATE OR REPLACE TABLE olap.agg_producto_ranking AS
SELECT
    posicion_ncm,
    rubro,
    desc_capitulo,
    SUM(cantidad_items) AS cantidad_items,
    SUM(cantidad_estadistica) AS cantidad_estadistica,
    SUM(kilo_neto) AS kilo_neto,
    SUM(fob_usd) AS fob_usd,
    SUM(imponible_usd) AS cif_aproximado_usd,
    SUM(total_tributos_gs) AS total_tributos_gs,
    RANK() OVER (ORDER BY SUM(fob_usd) DESC) AS ranking_fob
FROM olap.vw_producto_ranking
GROUP BY 1, 2, 3;

CREATE OR REPLACE TABLE olap.agg_aduana_operacion AS
SELECT
    aduana,
    operacion,
    regimen,
    canal,
    SUM(cantidad_items) AS cantidad_items,
    SUM(cantidad_despachos) AS cantidad_despachos,
    SUM(kilo_bruto) AS kilo_bruto,
    SUM(fob_usd) AS fob_usd,
    SUM(imponible_usd) AS cif_aproximado_usd,
    SUM(total_tributos_gs) AS total_tributos_gs
FROM olap.vw_aduana_operacion
GROUP BY 1, 2, 3, 4;

CREATE OR REPLACE TABLE olap.agg_cif_fob AS
SELECT
    operacion,
    posicion_ncm,
    rubro,
    pais_destino,
    SUM(fob_usd) AS fob_usd,
    SUM(cif_aproximado_usd) AS cif_aproximado_usd,
    CASE
        WHEN SUM(fob_usd) = 0 THEN NULL
        ELSE SUM(cif_aproximado_usd) / SUM(fob_usd)
    END AS ratio_cif_fob
FROM olap.vw_relacion_cif_fob
GROUP BY 1, 2, 3, 4;
"""


def main() -> None:
    print("=== CREANDO TABLAS AGREGADAS OLAP ===\n")
    print(f"Base DuckDB: {DB_PATH}")
    print("Proceso   : Python + DuckDB + pandas\n")

    con = duckdb.connect(str(DB_PATH))
    try:
        con.execute(VIEWS_SQL)
        con.execute(AGG_SQL)

        tables = [
            ("olap.agg_temporal_mensual", "anio + mes + operacion"),
            ("olap.agg_geografico_pais", "operacion + pais origen/destino"),
            ("olap.agg_producto_ranking", "producto NCM"),
            ("olap.agg_aduana_operacion", "aduana + operacion + regimen + canal"),
            ("olap.agg_cif_fob", "operacion + NCM + pais destino"),
        ]

        resumen = pd.DataFrame(
            [
                {
                    "tabla": table_name,
                    "filas": con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0],
                    "grano": grain,
                }
                for table_name, grain in tables
            ]
        )
        print(resumen.to_string(index=False))

        print("\nTABLAS AGREGADAS OLAP OK")
    finally:
        con.close()


if __name__ == "__main__":
    main()
