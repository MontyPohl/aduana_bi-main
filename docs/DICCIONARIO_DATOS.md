# Diccionario de Datos

## Fuentes Bronze

| Archivo | Uso | Observacion |
| --- | --- | --- |
| `001bronze/subitems/*.csv` | Fuente principal DNIT a nivel subitem | Los 12 CSV mensuales contienen los datos de item y las columnas adicionales de subitem. |

## Dimensiones

| Tabla | Clave natural | Descripcion |
| --- | --- | --- |
| `dim_fecha` | `fecha` | Calendario para oficializacion y cancelacion. |
| `dim_producto` | `posicion_ncm` | Producto/NCM, rubro y descripciones. |
| `dim_pais` | `codigo_pais` | Pais de origen y procedencia/destino. |
| `dim_aduana` | `aduana` | Aduana de despacho. |
| `dim_regimen` | `regimen` | Regimen aduanero. |
| `dim_operacion` | `operacion` | Importacion/exportacion. |
| `dim_destinacion` | `cod_destinacion` | Destinacion y clasificacion base. |
| `dim_medio_transporte` | `medio_transporte` | Medio utilizado. |
| `dim_canal` | `canal` | Canal de control. |
| `dim_unidad_medida` | `unidad_medida` | Unidad estadistica. |
| `dim_acuerdo` | `acuerdo` | Acuerdo comercial. |
| `dim_marca` | `marca` | Marca declarada. |

## Hechos

| Tabla | Granularidad | Medidas principales |
| --- | --- | --- |
| `fact_aduana_item` | Una fila por `despacho_cifrado + item + subitem` | Se deriva desde subitems; conserva medidas de item, detalle de subitem y periodo fuente (`anio_archivo`, `mes_archivo`, `mes_numero_archivo`). |

## Reglas de Transformacion

- Columnas normalizadas a `snake_case`.
- Fechas parseadas con dia primero.
- El periodo mensual de analisis se toma del archivo fuente 2025 (`anio_archivo`, `mes_archivo`, `mes_numero_archivo`) para evitar que fechas historicas de oficializacion muevan registros fuera del periodo de entrega.
- Campos numericos convertidos a `DOUBLE`.
- Paises separados en codigo y descripcion.
- Valores nulos descriptivos reemplazados por `SIN INFORMAR`.
- Claves surrogate generadas de forma deterministica con `ORDER BY`.
