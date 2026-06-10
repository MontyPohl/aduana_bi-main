# Quick Start - Data Warehouse Aduana DNIT

Este proyecto arma un Data Warehouse de datos aduaneros usando Python, pandas, DuckDB y Parquet. El alcance queda alineado a la guia del profesor: staging, 12 dimensiones, 1 fact table y una capa OLAP ejecutada desde Python.

## 1. Activar entorno

```powershell
cd C:\Users\monty\Desktop\aduana_bi-main
.\.venv\Scripts\Activate.ps1
```

Si todavia no existe:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Preparar Bronze

Colocar los 12 CSV mensuales DNIT a nivel subitem en:

```text
data_lake/001bronze/subitems/
```

Ejemplo:

```text
01_2025_ENERO.csv
02_2025_FEBRERO.csv
...
12_2025_DICIEMBRE.csv
```

Se usan los CSV subitem porque contienen las columnas de item y el detalle adicional de subitem. El DW final conserva esa granularidad de subitem.

## 3. Ejecutar ETL

```powershell
python etl\ETL-Cargar-Staging.py
python etl\ETL-Dimension.py
python etl\ETL-FACT.py --reset-gold
python helpers\exportar_dw_parquet.py
```

## 4. Ejecutar capa OLAP en Python

Los scripts principales de la carpeta `olap/` crean y consultan el modelo analitico desde Python, usando DuckDB como motor local y pandas para presentar los resultados:

```powershell
python olap\analitica-vistas.py
python olap\analitica-tablas-agregadas.py
python olap\analitica-consultas.py
```

Si se desea contar las filas de cada vista OLAP:

```powershell
python olap\analitica-vistas.py --contar
```

Ese conteo puede tardar porque las vistas deduplican millones de filas.

## 5. Generar imagenes de dashboards

```powershell
python graficos\generar_dashboards_powerbi.py
```

Las imagenes PNG se guardan en la misma carpeta del script:

```text
graficos/
```

## Resultado esperado

Tablas principales en `db/aduana.duckdb`:

```text
dw.stg_aduana
dw.dim_operacion
dw.dim_destinacion
dw.dim_regimen
dw.dim_aduana
dw.dim_pais
dw.dim_producto
dw.dim_medio_transporte
dw.dim_canal
dw.dim_unidad_medida
dw.dim_acuerdo
dw.dim_marca
dw.dim_fecha
dw.fact_aduana_item
```

Archivos para Power BI:

```text
data_lake/003gold/dw_exports/
```

Esa carpeta contiene la fact principal y las 12 dimensiones en Parquet.

Diccionario de datos para la entrega:

```text
docs/DICCIONARIO_DATOS_ADUANA_BI.xlsx
```

Imagenes generadas:

```text
graficos/01_resumen_ejecutivo.png
graficos/02_evolucion_temporal.png
graficos/03_analisis_pais.png
graficos/04_analisis_producto.png
graficos/05_analisis_aduana.png
```

## Modelo

- `dw.stg_aduana`: staging principal a nivel `despacho_cifrado + item + subitem`.
- `dw.fact_aduana_item`: una fila por `despacho_cifrado + item + subitem`.
- `anio_archivo`, `mes_archivo` y `mes_numero_archivo`: periodo mensual de la fuente 2025 usado para los analisis temporales.
- 12 dimensiones: fecha, operacion, destinacion, regimen, aduana, pais, producto, medio transporte, canal, unidad medida, acuerdo y marca.

## Validacion rapida

```powershell
python olap\analitica-vistas.py
python olap\analitica-consultas.py
```

Estos scripts verifican que las vistas OLAP existan, tengan datos y que las consultas analiticas principales devuelvan resultados desde Python.
