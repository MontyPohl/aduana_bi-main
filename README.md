# Data Warehouse Aduana DNIT

Solución de Inteligencia de Negocios sobre los datos de comercio exterior publicados por la **DNIT** (Dirección Nacional de Ingresos Tributarios, Paraguay). Toma los archivos mensuales de 2025, los organiza en un **Data Lake por capas**, construye un **Data Warehouse con modelo estrella** y habilita una **capa OLAP** para analizar importaciones, exportaciones y recaudación.

**Stack:** Python · pandas · DuckDB · Parquet · SQL · matplotlib

> Trabajo final de la materia Inteligencia de Negocios — Ingeniería en Informática, Universidad Columbia del Paraguay (2026).

## En números

| | |
|---|---|
| Subitems procesados | **5.054.024** |
| Items distintos | 2.465.253 |
| Despachos distintos | 672.897 |
| Archivos fuente | 12 CSV mensuales (enero a diciembre de 2025) |
| Modelo dimensional | 1 tabla de hechos + 12 dimensiones |
| Capa Gold | 13 archivos Parquet listos para Power BI |

## Arquitectura

```mermaid
flowchart LR
    A[12 CSV mensuales DNIT] --> B[Bronze<br/>originales sin modificar]
    B --> C[Silver<br/>Parquet limpio y tipado]
    C --> D[Staging<br/>DuckDB]
    D --> E[12 dimensiones<br/>+ fact_aduana_item]
    E --> F[Vistas y tablas OLAP]
    E --> G[Gold<br/>Parquet para Power BI]
    F --> H[Consultas y dashboards]
```

| Capa | Ubicación | Contenido |
|---|---|---|
| Bronze | `data_lake/001bronze/` | Los 12 CSV mensuales originales, sin alterar. |
| Silver | `data_lake/002silver/` | Datos limpios en Parquet: columnas en snake_case, fechas parseadas, numéricos convertidos y faltantes estandarizados. |
| Warehouse | `db/aduana.duckdb` | Staging, dimensiones, tabla de hechos y vistas OLAP. |
| Gold | `data_lake/003gold/dw_exports/` | Tabla de hechos y 12 dimensiones exportadas a Parquet. |

## Modelo estrella

![Esquema estrella del Data Warehouse](docs/esquema_estrella_aduana.svg)

- **Tabla de hechos:** `dw.fact_aduana_item`, con una fila por `despacho_cifrado + item + subitem`.
- **Medidas:** cantidad estadística, kilos, FOB USD, flete, seguro, imponible (USD y Gs), ajustes, tributos y valor FOB estimado por subitem.
- **Dimensiones (12):** fecha, operación, destinación, régimen, aduana, país, producto, medio de transporte, canal, unidad de medida, acuerdo y marca.
- **Decisiones de diseño:** las claves sustitutas son deterministas, y `dim_producto` usa la posición NCM como clave natural única para no duplicar productos por diferencias en la descripción.

El detalle está en [docs/MODELO_ESTRELLA.md](docs/MODELO_ESTRELLA.md) y [docs/DICCIONARIO_DATOS.md](docs/DICCIONARIO_DATOS.md).

## Análisis

La capa OLAP se implementa con vistas SQL y tablas agregadas en DuckDB, consultadas desde Python con pandas. Cubre cuatro ejes:

- **Temporal:** evolución mensual del FOB por operación, cantidad de despachos, meses de mayor recaudación y relación CIF/FOB.
- **Geográfico:** países de origen y destino con mayor valor, rutas origen-destino, kilos y tributos por país.
- **Producto:** posiciones NCM con mayor FOB, CIF, kilos y recaudación tributaria.
- **Operativo:** despachos por aduana, FOB por régimen y tributos por canal de control.

Los resultados y las conclusiones están en [docs/INFORME_FINAL.md](docs/INFORME_FINAL.md) y en el [informe en PDF](Trabajo_Final_BI_Monty_Pohl.pdf).

## Estructura del repositorio

```text
aduana_bi-main/
├── etl/                  # Carga a staging, construcción de dimensiones y de la tabla de hechos
├── helpers/aduana_etl/   # Funciones compartidas: Bronze, Silver, transformaciones y SQL
├── helpers/              # Exportación del modelo a Parquet (Gold)
├── olap/                 # Vistas OLAP, tablas agregadas y consultas analíticas
├── graficos/             # Generación de las imágenes de los dashboards
└── docs/                 # Modelo estrella, diccionario de datos e informe final
```

## Cómo ejecutarlo

Los datos no se incluyen en el repositorio por su tamaño. Para reproducir el proyecto:

1. Instalar las dependencias:

   ```bash
   python -m venv .venv
   pip install -r requirements.txt
   ```

2. Copiar los 12 CSV mensuales de la DNIT, a nivel subitem, en `data_lake/001bronze/subitems/`.

3. Ejecutar el ETL y la capa OLAP:

   ```bash
   python etl/ETL-Cargar-Staging.py
   python etl/ETL-Dimension.py
   python etl/ETL-FACT.py --reset-gold
   python helpers/exportar_dw_parquet.py
   python olap/analitica-vistas.py
   python olap/analitica-tablas-agregadas.py
   python olap/analitica-consultas.py
   python graficos/generar_dashboards_powerbi.py
   ```

La guía paso a paso, con los resultados esperados, está en [QUICKSTART.md](QUICKSTART.md).

## Validaciones

- La tabla de hechos conserva la granularidad `despacho_cifrado + item + subitem`.
- No hay claves foráneas nulas en la tabla de hechos.
- Las dimensiones no tienen claves naturales duplicadas.

## Autor

**Monty Emmanuel Pohl Amarilla** — [github.com/MontyPohl](https://github.com/MontyPohl)
