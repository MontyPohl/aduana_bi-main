from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))

from helpers.aduana_etl.config import DB_PATH
from olap.analitica_vistas_import import VIEWS_SQL


QUERIES = [
    (
        "1. FOB mensual por operacion",
        """
        SELECT anio_mes, operacion, SUM(fob_usd) AS fob_usd
        FROM olap.vw_temporal_mensual
        GROUP BY 1, 2
        ORDER BY 1, 2
        """,
    ),
    (
        "2. Despachos por mes",
        """
        SELECT anio_mes, SUM(cantidad_despachos) AS despachos
        FROM olap.vw_temporal_mensual
        GROUP BY 1
        ORDER BY 1
        """,
    ),
    (
        "3. Top paises origen por FOB",
        """
        SELECT pais_origen, SUM(fob_usd) AS fob_usd
        FROM olap.vw_geografico_pais
        GROUP BY 1
        ORDER BY fob_usd DESC
        LIMIT 10
        """,
    ),
    (
        "4. Top paises destino por CIF aproximado",
        """
        SELECT pais_destino, SUM(imponible_usd) AS cif_aproximado_usd
        FROM olap.vw_geografico_pais
        GROUP BY 1
        ORDER BY cif_aproximado_usd DESC
        LIMIT 10
        """,
    ),
    (
        "5. Top productos por FOB",
        """
        SELECT posicion_ncm, rubro, SUM(fob_usd) AS fob_usd
        FROM olap.vw_producto_ranking
        GROUP BY 1, 2
        ORDER BY fob_usd DESC
        LIMIT 10
        """,
    ),
    (
        "6. Top productos por tributos",
        """
        SELECT posicion_ncm, rubro, SUM(total_tributos_gs) AS tributos_gs
        FROM olap.vw_producto_ranking
        GROUP BY 1, 2
        ORDER BY tributos_gs DESC
        LIMIT 10
        """,
    ),
    (
        "7. Aduanas con mas despachos",
        """
        SELECT aduana, operacion, SUM(cantidad_despachos) AS despachos
        FROM olap.vw_aduana_operacion
        GROUP BY 1, 2
        ORDER BY despachos DESC
        LIMIT 10
        """,
    ),
    (
        "8. FOB por regimen",
        """
        SELECT regimen, SUM(fob_usd) AS fob_usd
        FROM olap.vw_aduana_operacion
        GROUP BY 1
        ORDER BY fob_usd DESC
        LIMIT 10
        """,
    ),
    (
        "9. Distribucion por canal",
        """
        SELECT canal, SUM(cantidad_despachos) AS despachos, SUM(total_tributos_gs) AS tributos_gs
        FROM olap.vw_aduana_operacion
        GROUP BY 1
        ORDER BY tributos_gs DESC
        """,
    ),
    (
        "10. Relacion CIF/FOB por producto y destino",
        """
        SELECT operacion, posicion_ncm, rubro, pais_destino, ratio_cif_fob
        FROM olap.vw_relacion_cif_fob
        WHERE ratio_cif_fob IS NOT NULL
        ORDER BY ratio_cif_fob DESC
        LIMIT 10
        """,
    ),
]


def run(con: duckdb.DuckDBPyConnection, title: str, sql: str, limit: int = 15) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)

    df = con.execute(sql).fetchdf()
    if df.empty:
        print("Sin resultados.")
        return

    print(df.head(limit).to_string(index=False))
    if len(df) > limit:
        print(f"... {len(df):,} filas totales, mostrando {limit}")


def main() -> None:
    pd.set_option("display.float_format", lambda value: f"{value:,.2f}")
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.width", 140)

    print("=== CONSULTAS ANALITICAS OLAP ===\n")
    print(f"Base DuckDB: {DB_PATH}\n")

    con = duckdb.connect(str(DB_PATH))
    try:
        con.execute(VIEWS_SQL)

        for title, sql in QUERIES:
            run(con, title, sql)

        print("\nCONSULTAS ANALITICAS OLAP OK")
    finally:
        con.close()


if __name__ == "__main__":
    main()
