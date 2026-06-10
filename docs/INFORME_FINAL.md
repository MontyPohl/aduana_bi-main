# Informe Final - Data Warehouse Aduana DNIT

Generado: 2026-06-10 17:20

## 1. Introduccion

Este proyecto implementa una solucion de Inteligencia de Negocios sobre datos aduaneros de la DNIT. El objetivo es transformar archivos operativos mensuales en un Data Lake, construir un Data Warehouse dimensional y habilitar analisis OLAP para apoyar decisiones estrategicas sobre comercio exterior, recaudacion, productos, paises y operacion aduanera.

## 2. Descripcion del dataset

La fuente principal corresponde a 12 archivos CSV mensuales publicados para el anio 2025 y ubicados en `data_lake/001bronze/subitems`. Los archivos contienen informacion a nivel `despacho_cifrado + item + subitem`, incluyendo operacion, destinacion, regimen, aduana, paises, fechas, producto NCM, cantidades, pesos, valores FOB/CIF aproximado, tributos y atributos complementarios como canal, medio de transporte, acuerdo, marca y detalle de subitem.

El modelo final contiene 5.054.024 subitems, 2.465.253 items distintos y 672.897 despachos distintos. Las fechas de oficializacion declaradas pueden incluir fechas historicas, pero el periodo mensual de analisis se toma del archivo fuente 2025. La carpeta Gold contiene 13 archivos Parquet: 1 fact y 12 dimensiones.

| Tabla | Filas |
| --- | --- |
| dim_aduana | 34 |
| dim_fecha | 1.244 |
| dim_marca | 59.936 |
| dim_pais | 347 |
| dim_producto | 7.394 |

## 3. Arquitectura del sistema

La arquitectura combina Python, pandas, DuckDB y Parquet. Python es el lenguaje principal del proyecto: ejecuta la limpieza, la carga ETL, la construccion de la capa OLAP y la presentacion de consultas analiticas. pandas se utiliza para manipular datos tabulares y mostrar resultados; DuckDB almacena el Data Warehouse local y funciona como motor analitico embebido; Parquet se usa como formato optimizado para la capa Silver y para la exportacion Gold consumible por Power BI.

El flujo general es: fuentes DNIT en Bronze, transformaciones a Silver, carga staging en DuckDB, construccion de dimensiones y fact, ejecucion de scripts Python para la capa OLAP y exportacion de tablas dimensionales a Gold.

## 4. Diseno del Data Lake

- Bronze (`data_lake/001bronze`): conserva los 12 CSV mensuales originales sin alterar.
- Silver (`data_lake/002silver`): guarda datos limpios y normalizados en Parquet, con nombres en `snake_case`, fechas parseadas, numericos convertidos y valores descriptivos faltantes estandarizados.
- Gold (`data_lake/003gold/dw_exports`): contiene el modelo dimensional exportado: `fact_aduana_item` y las 12 dimensiones necesarias para analisis y Power BI.

## 5. Modelo estrella con explicacion

El centro del modelo es `dw.fact_aduana_item`, con granularidad de una fila por `despacho_cifrado + item + subitem`. Las medidas principales son cantidad estadistica, kilos, FOB USD, flete USD, seguro USD, imponible USD, imponible Gs, ajustes, tributos, cantidad de subitem, precio unitario de subitem y valor FOB estimado de subitem.

Las dimensiones explican el hecho desde distintos ejes: fecha, operacion, destinacion, regimen, aduana, pais de origen, pais destino/procedencia, producto, medio de transporte, canal, unidad de medida, acuerdo y marca. La dimension producto usa `posicion_ncm` como clave natural unica para evitar duplicidad de productos por diferencias descriptivas.

## 6. Proceso ETL

El proceso ETL se divide en tres scripts principales:

1. `etl/ETL-Cargar-Staging.py`: lee los CSV Bronze, normaliza columnas, genera Parquet Silver y carga staging.
2. `etl/ETL-Dimension.py`: construye las dimensiones con claves surrogate deterministicas.
3. `etl/ETL-FACT.py`: carga la fact principal, valida granularidad y prepara el Data Warehouse para la capa analitica.

Finalmente, `helpers/exportar_dw_parquet.py` exporta las tablas del esquema `dw` a Parquet para consumo analitico.

La capa OLAP se ejecuta desde la carpeta `olap`, donde los archivos principales son scripts Python:

1. `olap/analitica-vistas.py`: crea las vistas analiticas sobre DuckDB y resume su cantidad de filas usando pandas.
2. `olap/analitica-tablas-agregadas.py`: materializa tablas agregadas para analisis temporal, geografico, producto, operacion aduanera y relacion CIF/FOB.
3. `olap/analitica-consultas.py`: ejecuta consultas de negocio y presenta resultados tabulares con pandas.

La carpeta `graficos` contiene el script `generar_dashboards_powerbi.py`, que genera imagenes PNG de los tableros estaticos en la misma carpeta `graficos`.

## 7. Modelo OLAP

El modelo OLAP se implementa mediante scripts Python ubicados en `olap/`. Estos scripts usan DuckDB desde Python para construir vistas y tablas agregadas, y usan pandas para validar, formatear y presentar los resultados analiticos. La capa resume indicadores generales, evolucion temporal, ranking geografico, ranking por producto, desempeno operativo por aduana/regimen/canal y relacion CIF/FOB aproximada.

El esquema del Data Warehouse, la carga de dimensiones, la tabla de hechos y la capa OLAP se ejecutan desde Python. De esta manera, la entrega principal no depende de ejecutar archivos SQL externos.

Para los analisis mensuales se utiliza el periodo del archivo fuente (`anio_archivo`, `mes_archivo`) y no la fecha de oficializacion. Esto mantiene los reportes dentro del anio 2025, aun cuando algunos registros declaren fechas de oficializacion historicas.

KPIs principales:

| Indicador | Valor |
| --- | --- |
| FOB USD | 44.072.551.531,76 |
| CIF aproximado USD | 125.892.486.964,73 |
| Imponible Gs | 897.344.942.447.310,62 |
| Tributos Gs | 17.752.912.241.606,00 |
| Kilo neto | 46.667.154.005,71 |
| Cantidad estadistica | 360.943.215.158,23 |

## 8. Analisis realizados

### 8.1. Analisis temporales

#### 1. Evolucion mensual de FOB por operacion

Objetivo: Medir estacionalidad y diferencias entre importacion/exportacion.

| Mes | Operacion | FOB USD |
| --- | --- | --- |
| 2025-07 | IMPORTACION | 2.040.055.308,17 |
| 2025-10 | IMPORTACION | 2.007.010.237,73 |
| 2025-08 | EXPORTACION | 2.003.046.024,41 |
| 2025-11 | IMPORTACION | 2.002.131.265,01 |
| 2025-07 | EXPORTACION | 1.978.441.172,68 |
| 2025-08 | IMPORTACION | 1.935.596.031,41 |
| 2025-05 | IMPORTACION | 1.896.177.422,03 |
| 2025-12 | IMPORTACION | 1.888.223.278,09 |
| 2025-06 | IMPORTACION | 1.872.213.051,62 |
| 2025-05 | EXPORTACION | 1.847.093.693,05 |
| 2025-09 | IMPORTACION | 1.841.362.130,89 |
| 2025-01 | IMPORTACION | 1.834.244.395,23 |

Interpretacion: El mayor resultado observado se concentra en 2025-07, IMPORTACION con 2.040.055.308,17 como valor principal.

#### 2. Cantidad mensual de despachos

Objetivo: Identificar meses con mayor actividad documental.

| Mes | Despachos |
| --- | --- |
| 2025-10 | 68.430 |
| 2025-09 | 61.062 |
| 2025-11 | 60.406 |
| 2025-07 | 59.880 |
| 2025-08 | 58.979 |

Interpretacion: El mayor resultado observado se concentra en 2025-10 con 68.430 como valor principal.

#### 3. Meses con mayor recaudacion tributaria

Objetivo: Priorizar periodos de mayor impacto fiscal.

| Mes | Tributos Gs |
| --- | --- |
| 2025-10 | 1.642.100.323.362,00 |
| 2025-05 | 1.563.905.715.264,00 |
| 2025-07 | 1.555.183.408.184,00 |
| 2025-06 | 1.496.194.227.553,00 |
| 2025-11 | 1.491.458.858.165,00 |

Interpretacion: El mayor resultado observado se concentra en 2025-10 con 1.642.100.323.362,00 como valor principal.

#### 4. Relacion mensual CIF aproximado vs FOB

Objetivo: Observar el peso relativo de flete, seguro y ajustes sobre el valor FOB.

| Mes | CIF aprox. USD | FOB USD |
| --- | --- | --- |
| 2025-12 | 82.047.075.281,91 | 3.137.760.277,34 |
| 2025-09 | 6.172.149.117,94 | 3.611.706.293,44 |
| 2025-11 | 4.069.388.376,73 | 3.641.087.055,89 |
| 2025-07 | 3.931.127.027,39 | 4.018.496.480,85 |
| 2025-08 | 3.896.667.466,77 | 3.938.642.055,82 |
| 2025-10 | 3.846.772.882,06 | 3.838.952.989,78 |
| 2025-05 | 3.761.944.253,63 | 3.743.271.115,08 |
| 2025-06 | 3.475.617.170,17 | 3.567.909.508,27 |
| 2025-04 | 3.382.724.625,08 | 3.359.947.403,23 |
| 2025-02 | 3.353.839.918,93 | 3.384.352.091,50 |
| 2025-03 | 3.348.336.233,27 | 3.298.484.067,22 |
| 2025-01 | 3.262.706.981,41 | 3.290.983.709,06 |

Interpretacion: El mayor resultado observado se concentra en 2025-12, 82.047.075.281,91 con 3.137.760.277,34 como valor principal.

#### 5. Items mensuales por operacion

Objetivo: Comparar volumen transaccional entre tipos de operacion.

| Mes | Operacion | Items |
| --- | --- | --- |
| 2005-06 | IMPORTACION | 1 |
| 2006-02 | IMPORTACION | 1 |
| 2006-04 | IMPORTACION | 1 |
| 2008-03 | IMPORTACION | 1 |
| 2008-04 | IMPORTACION | 1 |
| 2009-11 | IMPORTACION | 1 |
| 2010-03 | IMPORTACION | 1 |
| 2011-01 | IMPORTACION | 2 |
| 2011-05 | IMPORTACION | 2 |
| 2012-06 | IMPORTACION | 1 |
| 2012-08 | IMPORTACION | 113 |
| 2013-06 | IMPORTACION | 1 |

Interpretacion: El mayor resultado observado se concentra en 2005-06, IMPORTACION con 1 como valor principal.

### 8.2. Analisis geograficos

#### 1. Paises de origen con mayor FOB

Objetivo: Detectar concentracion de proveedores por valor.

| Pais origen | FOB USD |
| --- | --- |
| PARAGUAY | 19.118.533.594,57 |
| BRASIL | 7.212.574.056,40 |
| CHINA | 6.803.432.773,60 |
| ESTADOS UNIDOS DE AMERICA | 2.204.263.592,63 |
| ARGENTINA | 2.016.613.639,26 |

Interpretacion: El mayor resultado observado se concentra en PARAGUAY con 19.118.533.594,57 como valor principal.

#### 2. Paises destino/procedencia con mayor CIF aproximado

Objetivo: Identificar mercados/rutas de mayor base imponible.

| Pais destino/procedencia | CIF aprox. USD |
| --- | --- |
| BRASIL | 92.416.871.609,28 |
| ARGENTINA | 12.071.906.334,26 |
| CHINA | 4.292.015.331,59 |
| ESTADOS UNIDOS DE AMERICA | 3.759.442.668,55 |
| CHILE | 2.255.378.255,31 |

Interpretacion: El mayor resultado observado se concentra en BRASIL con 92.416.871.609,28 como valor principal.

#### 3. Kilos netos por operacion y pais destino/procedencia

Objetivo: Ver donde se concentra el volumen fisico.

| Operacion | Pais | Kilo neto |
| --- | --- | --- |
| EXPORTACION | ARGENTINA | 18.700.806.106,06 |
| EXPORTACION | BRASIL | 9.646.894.252,27 |
| IMPORTACION | ARGENTINA | 4.891.296.083,17 |
| IMPORTACION | BRASIL | 3.753.842.931,18 |
| EXPORTACION | URUGUAY | 1.460.364.064,89 |

Interpretacion: El mayor resultado observado se concentra en EXPORTACION, ARGENTINA con 18.700.806.106,06 como valor principal.

#### 4. Rutas origen-destino por FOB

Objetivo: Ubicar pares comerciales dominantes.

| Origen | Destino/procedencia | FOB USD |
| --- | --- | --- |
| BRASIL | BRASIL | 7.115.417.831,02 |
| PARAGUAY | ARGENTINA | 6.949.895.976,95 |
| PARAGUAY | BRASIL | 4.947.031.531,05 |
| CHINA | CHINA | 3.738.930.208,29 |
| ARGENTINA | ARGENTINA | 1.945.631.229,08 |

Interpretacion: El mayor resultado observado se concentra en BRASIL, BRASIL con 7.115.417.831,02 como valor principal.

#### 5. Tributos por pais destino/procedencia

Objetivo: Relacionar geografia con aporte fiscal.

| Pais destino/procedencia | Tributos Gs |
| --- | --- |
| CHINA | 3.884.922.513.672,00 |
| ARGENTINA | 3.403.946.237.133,00 |
| BRASIL | 3.387.374.688.877,00 |
| ESTADOS UNIDOS DE AMERICA | 1.538.547.493.769,00 |
| CHILE | 1.020.122.070.728,00 |

Interpretacion: El mayor resultado observado se concentra en CHINA con 3.884.922.513.672,00 como valor principal.

### 8.3. Analisis por producto

#### 1. Productos NCM con mayor FOB

Objetivo: Detectar bienes de mayor valor comercial.

| NCM | Rubro | FOB USD |
| --- | --- | --- |
| 1201.90.00.000T | SIN INFORMAR | 4.714.689.819,93 |
| 0202.30.00.000T | CARNES Y DERIVADOS | 2.552.686.444,55 |
| 2710.19.21.100N | COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO | 2.342.919.097,01 |
| 0201.30.00.000Z | CARNES Y DERIVADOS | 1.604.317.336,03 |
| 8517.13.00.000C | INFORMATICA Y TELECOMUNICACIONES | 1.527.195.644,63 |

Interpretacion: El mayor resultado observado se concentra en 1201.90.00.000T, SIN INFORMAR con 4.714.689.819,93 como valor principal.

#### 2. Rubros con mayor kilo neto

Objetivo: Distinguir sectores de mayor volumen fisico.

| Rubro | Kilo neto |
| --- | --- |
| SIN INFORMAR | 15.878.640.115,97 |
| CEREALES (TRIGO, ARROZ, MAIZ Y SORGO) | 10.113.814.023,51 |
| COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO | 5.491.379.076,55 |
| RESIDUOS Y DESPERDICIOS DE LA INDUSTRIA ALIMENTICIO Y ALIMENTOS PREPARADOS PAR ANIMALES | 4.608.631.167,25 |
| PRODUCTOS MINERALES (CEMENTOS, CAL, SAL Y OTROS) | 1.793.447.402,71 |

Interpretacion: El mayor resultado observado se concentra en SIN INFORMAR con 15.878.640.115,97 como valor principal.

#### 3. Productos con mayor recaudacion tributaria

Objetivo: Identificar NCM fiscalmente relevantes.

| NCM | Rubro | Tributos Gs |
| --- | --- | --- |
| 2710.19.21.100N | COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO | 1.398.282.207.600,00 |
| 8517.13.00.000C | INFORMATICA Y TELECOMUNICACIONES | 657.538.944.559,00 |
| 2710.12.49.100K | COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO | 600.077.204.194,00 |
| 2710.12.59.400L | COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO | 477.990.663.166,00 |
| 8703.22.10.900G | SIN INFORMAR | 387.390.330.383,00 |

Interpretacion: El mayor resultado observado se concentra en 2710.19.21.100N, COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO con 1.398.282.207.600,00 como valor principal.

#### 4. Rubros por cantidad estadistica

Objetivo: Comparar frecuencia/unidades declaradas por rubro.

| Rubro | Cantidad estadistica |
| --- | --- |
| CEREALES (TRIGO, ARROZ, MAIZ Y SORGO) | 152.143.358.882,71 |
| SIN INFORMAR | 95.790.724.810,64 |
| CAPITULO 76 En este Capitulo se entiende pora.)Barras  b.)Perfiles  c)Alambre  d.) Chapas, hojas y t | 32.799.961.962,76 |
| COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO | 18.661.311.785,00 |
| RESIDUOS Y DESPERDICIOS DE LA INDUSTRIA ALIMENTICIO Y ALIMENTOS PREPARADOS PAR ANIMALES | 14.379.593.616,76 |

Interpretacion: El mayor resultado observado se concentra en CEREALES (TRIGO, ARROZ, MAIZ Y SORGO) con 152.143.358.882,71 como valor principal.

#### 5. Productos con mayor CIF aproximado

Objetivo: Reconocer NCM con mayor base imponible.

| NCM | Rubro | CIF aprox. USD |
| --- | --- | --- |
| 1005.90.10.000N | CEREALES (TRIGO, ARROZ, MAIZ Y SORGO) | 83.028.547.843,85 |
| 1201.90.00.000T | SIN INFORMAR | 5.609.075.947,92 |
| 0202.30.00.000T | CARNES Y DERIVADOS | 2.655.067.501,87 |
| 2710.19.21.100N | COMBUSTIBLES Y DEMAS PRODUCTOS DERIVADOS DEL PETROLEO | 2.527.504.480,16 |
| 0201.30.00.000Z | CARNES Y DERIVADOS | 1.662.261.756,01 |

Interpretacion: El mayor resultado observado se concentra en 1005.90.10.000N, CEREALES (TRIGO, ARROZ, MAIZ Y SORGO) con 83.028.547.843,85 como valor principal.

### 8.4. Analisis operativos

#### 1. Despachos por aduana y operacion

Objetivo: Identificar dependencias con mayor carga operativa.

| Aduana | Operacion | Despachos |
| --- | --- | --- |
| TER. DE CARGAS KM.12 | EXPORTACION | 82.910 |
| CIUDAD DEL ESTE | IMPORTACION | 77.900 |
| AEROP. PETTIROSSI | IMPORTACION | 53.869 |
| PUERTO SECO BOREAL | EXPORTACION | 34.807 |
| TERPORT | EXPORTACION | 33.412 |

Interpretacion: El mayor resultado observado se concentra en TER. DE CARGAS KM.12, EXPORTACION con 82.910 como valor principal.

#### 2. Kilo bruto por aduana

Objetivo: Ubicar puntos con mayor volumen logistico.

| Aduana | Kilo bruto |
| --- | --- |
| VILLETA | 8.033.417.065,50 |
| TERPORT | 6.188.386.465,96 |
| ENCARNACION | 5.426.941.306,80 |
| TER. DE CARGAS KM.12 | 4.528.467.822,98 |
| CIUDAD DEL ESTE | 2.866.827.715,04 |

Interpretacion: El mayor resultado observado se concentra en VILLETA con 8.033.417.065,50 como valor principal.

#### 3. FOB por regimen

Objetivo: Evaluar que regimenes explican el mayor valor.

| Regimen | FOB USD |
| --- | --- |
| IMPORTACION A CONSUMO CON DOCUMENTO DE TRANSPORTE | 15.120.078.661,06 |
| EXPORTACION COMPLEMENTARIA | 10.349.002.234,96 |
| EXPORTACION A CONSUMO | 7.516.505.641,62 |
| IMPORTACION DE FRACCIONES COMPLEMENTARIAS | 3.656.329.527,60 |
| INGRESO A DEPOSITO ADUANERO C/ DOCUMENTO DE TRANSPORTE | 1.281.963.685,44 |

Interpretacion: El mayor resultado observado se concentra en IMPORTACION A CONSUMO CON DOCUMENTO DE TRANSPORTE con 15.120.078.661,06 como valor principal.

#### 4. Tributos por canal

Objetivo: Observar aporte fiscal segun canal de control.

| Canal | Items | Tributos Gs |
| --- | --- | --- |
| V | 1.673.874 | 11.310.744.421.100,00 |
| R | 574.890 | 4.822.560.053.033,00 |
| N | 216.489 | 1.619.607.767.473,00 |

Interpretacion: El mayor resultado observado se concentra en V, 1.673.874 con 11.310.744.421.100,00 como valor principal.

#### 5. CIF aproximado y FOB por operacion

Objetivo: Comparar importacion/exportacion como bloques de negocio.

| Operacion | CIF aprox. USD | FOB USD |
| --- | --- | --- |
| EXPORTACION | 104.326.341.300,90 | 20.888.575.495,48 |
| IMPORTACION | 21.566.145.663,83 | 23.183.976.036,28 |

Interpretacion: El mayor resultado observado se concentra en EXPORTACION, 104.326.341.300,90 con 20.888.575.495,48 como valor principal.

## 9. Conclusiones estrategicas

1. La solucion permite pasar de archivos mensuales aislados a un modelo analitico integrado, trazable y reutilizable para Power BI.
2. La concentracion de valor por pais, producto y aduana permite priorizar controles, seguimiento logistico y analisis de dependencia comercial.
3. Los analisis temporales ayudan a detectar meses pico, estacionalidad y periodos de mayor recaudacion tributaria.
4. Los rankings por producto NCM permiten identificar rubros que concentran valor FOB, base imponible y tributos, utiles para decisiones de fiscalizacion y politica comercial.
5. El eje operativo por aduana, regimen y canal muestra donde se concentra la carga de trabajo y donde conviene profundizar indicadores de eficiencia.
6. La relacion entre FOB e imponible USD aproxima el impacto de costos logisticos, seguros y ajustes sobre la base de calculo aduanera.

En conclusion, el proyecto cumple el objetivo academico de construir un Data Lake, un Data Warehouse con modelo estrella, un modelo OLAP y un conjunto de analisis obligatorios orientados a decisiones estrategicas.
