# Modelo Estrella

```text
                 dim_fecha
                     |
dim_operacion -- fact_aduana_item -- dim_producto
                     |
                 dim_pais
                     |
     dim_aduana, dim_regimen, dim_destinacion
                     |
 dim_medio_transporte, dim_canal, dim_unidad_medida
                     |
             dim_acuerdo, dim_marca
```

## Fact principal

`fact_aduana_item`

- Grano: `despacho_cifrado + item + subitem`.
- Medidas: cantidad, kilos, FOB, flete, seguro, imponible, ajustes, tributos, cantidad de subitem, precio unitario de subitem y valor FOB estimado de subitem.
- Fechas: oficializacion y cancelacion.
- Periodo fuente: `anio_archivo`, `mes_archivo` y `mes_numero_archivo`, usados para reportes mensuales del anio 2025.

La fecha de oficializacion se conserva como dato documental. Para evolucion mensual y dashboards se usa el periodo del archivo fuente, porque los archivos mensuales 2025 pueden incluir fechas de oficializacion historicas.

## Decision de producto

`dim_producto` usa `posicion_ncm` como clave natural unica. Esto evita la
multiplicacion de filas detectada en el modelo anterior, donde un mismo NCM
aparecia varias veces por diferencias descriptivas.
