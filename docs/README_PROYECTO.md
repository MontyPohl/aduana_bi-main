# Data Warehouse Aduana DNIT

## Arquitectura

El proyecto queda organizado en capas:

- `data_lake/001bronze`: archivos originales sin modificar.
- `data_lake/002silver`: archivos Parquet limpios y tipados.
- `data_lake/003gold/dw_exports`: fact y dimensiones exportadas para Power BI.
- `db/aduana.duckdb`: Data Warehouse en DuckDB.
- `etl/ETL-Cargar-Staging.py`: normaliza fuentes bronze, genera silver y carga staging.
- `etl/ETL-Dimension.py`: construye dimensiones desde staging.
- `etl/ETL-FACT.py`: construye la fact principal y ejecuta validaciones.
- `olap/analitica-vistas.py`: crea la capa de vistas analiticas desde Python.
- `olap/analitica-tablas-agregadas.py`: crea tablas agregadas OLAP desde Python.
- `olap/analitica-consultas.py`: ejecuta consultas analiticas y muestra resultados con pandas.
- `graficos/generar_dashboards_powerbi.py`: genera imagenes PNG de dashboards en la carpeta `graficos`.
- `helpers/aduana_etl`: funciones auxiliares compartidas por los tres ETL.
- `helpers/exportar_dw_parquet.py`: exporta el modelo estrella a Parquet.
- `docs`: documentacion tecnica, informe final y diccionario de datos.

## Alcance del modelo

El alcance sigue la guia del profesor:

- 1 staging principal: `dw.stg_aduana`.
- 12 dimensiones.
- 1 fact table: `dw.fact_aduana_item`.

La fuente canonica son los 12 CSV mensuales DNIT a nivel subitem ubicados en:

```text
data_lake/001bronze/subitems/
```

Esos archivos contienen los campos de item y columnas adicionales de subitem. El ETL usa esa fuente y conserva el nivel subitem en el DW final.

## Ejecucion

```powershell
python etl\ETL-Cargar-Staging.py
python etl\ETL-Dimension.py
python etl\ETL-FACT.py --reset-gold
python olap\analitica-vistas.py
python olap\analitica-tablas-agregadas.py
python olap\analitica-consultas.py
python helpers\exportar_dw_parquet.py
python graficos\generar_dashboards_powerbi.py
```

## Validaciones principales

- `fact_aduana_item` conserva la granularidad `despacho_cifrado + item + subitem`.
- Los analisis mensuales usan `anio_archivo`, `mes_archivo` y `mes_numero_archivo`, derivados del archivo mensual 2025.
- `dim_producto` es unica por `posicion_ncm`.
- No deben existir claves foraneas nulas en la fact principal.
- Las dimensiones no deben tener claves naturales duplicadas.

## Power BI

Conectar Power BI a los Parquet de:

```text
data_lake/003gold/dw_exports/
```

Usar `fact_aduana_item` como tabla central y relacionarla con las 12 dimensiones.

## Diccionario de datos

El diccionario de datos en formato Excel se encuentra en:

```text
docs/DICCIONARIO_DATOS_ADUANA_BI.xlsx
```

Incluye staging, dimensiones, fact table y vistas OLAP principales con esquema, tabla, columna, tipo de dato, clave y descripcion.

## Graficos

Las imagenes generadas por `graficos/generar_dashboards_powerbi.py` quedan junto al script:

```text
graficos/01_resumen_ejecutivo.png
graficos/02_evolucion_temporal.png
graficos/03_analisis_pais.png
graficos/04_analisis_producto.png
graficos/05_analisis_aduana.png
```
