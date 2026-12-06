# Resultados de la Parte A

Este documento explica cómo se han obtenido y comprobado los datos contenidos en `resultados.json`.

## 1. Superficie de Los Pinarejos

La finca se proporciona como un polígono WKT en **EPSG:23030 (ED50 / UTM huso 30)**. El CRS se conserva como dato explícito de entrada y la geometría se transforma a ETRS89 para el análisis.

La superficie se calcula en unidades métricas: primero se transforma la geometría a EPSG:4326 para localizar su centroide y determinar el huso UTM, y después se proyecta a ETRS89 / UTM del huso correspondiente antes de leer el área en metros cuadrados. El resultado se divide entre 10.000 para expresarlo en hectáreas.

| Concepto | Resultado |
|---|---:|
| Superficie calculada | **13,6000 ha** |
| Superficie equivalente | **136.000 m²** |

No se calcula el área directamente sobre coordenadas geográficas en grados.

## 2. Parcelas catastrales que intersectan con la finca

La geometría transformada a EPSG:4326 se utiliza para obtener su rectángulo envolvente. Ese rectángulo se consulta en el servicio WFS del Catastro. La respuesta se interpreta como GML: se extraen la referencia catastral, el área declarada y la lista de vértices. El servicio devuelve los pares de coordenadas en orden latitud-longitud, por lo que se invierten a longitud-latitud para construir los polígonos.

La consulta por rectángulo puede devolver parcelas que no intersecten realmente con la finca. Por eso se calcula la intersección geométrica de cada parcela con el polígono exacto de Los Pinarejos. Para cada intersección:

- `ha_dentro` = área de intersección / 10.000.
- `pct_finca` = área de intersección / área total de la finca × 100.
- `pct_parcela` = área de intersección / área total de la parcela × 100.

Los valores siguientes son los que contiene `resultados.json`:

| Referencia catastral | Ha dentro | % de la finca | % de la parcela |
|---|---:|---:|---:|
| 16255A50900025 | 0,3671 | 2,70 | 13,51 |
| 16255A50900026 | 1,0908 | 8,02 | 52,06 |
| 16255A50900027 | 1,9430 | 14,29 | 39,66 |
| 16255A50900041 | 2,7674 | 20,35 | 56,31 |
| 16255A50900042 | 0,6885 | 5,06 | 100,00 |
| 16255A50900043 | 1,3144 | 9,67 | 100,00 |
| 16255A50900048 | 1,4594 | 10,73 | 99,67 |
| 16255A50900049 | 1,3257 | 9,75 | 92,10 |
| 16255A50900050 | 0,5918 | 4,35 | 36,17 |
| 16255A50900051 | 0,0208 | 0,15 | 1,02 |
| 16255A50909011 | 1,6939 | 12,46 | 17,36 |
| 16255A50909015 | 0,3021 | 2,22 | 11,33 |
| 16255A51000079 | 0,0187 | 0,14 | 1,81 |
| 16255A51000080 | 0,0164 | 0,12 | 0,79 |
| **Total** | **13,6000** | **100,01** | — |

La suma de las hectáreas interiores coincide con las **13,6 ha** de la finca. La suma de `pct_finca` es 100,01 % porque cada porcentaje se redondea individualmente a dos decimales; con los valores sin redondear, las áreas de intersección se reparten sobre la superficie de la finca.

El porcentaje de parcela no tiene por qué sumar 100 %: expresa qué parte de cada parcela catastral queda dentro de Los Pinarejos.

## 3. Comparación de otras dos parcelas

Para las referencias indicadas en el enunciado se consulta el servicio WFS mediante la operación `GetParcel`. La superficie geométrica se calcula a partir de `gml:posList`, proyectando la geometría desde EPSG:4326 al huso UTM ETRS89 que corresponda. Se compara con `cp:areaValue`, que es la superficie declarada por el Catastro.

| Referencia catastral | Superficie calculada (m²) | Superficie Catastro (m²) | Diferencia (m²) | Diferencia relativa |
|---|---:|---:|---:|---:|
| 27023A14100219 (Lugo) | 18.412,72 | 18.409,00 | +3,72 | +0,0202 % |
| 38043A01700438 (Tenerife) | 1.944.105,31 | 1.944.084,00 | +21,31 | +0,0011 % |

Las diferencias son pequeñas en relación con el tamaño de las parcelas. Pueden deberse a diferencias de precisión, redondeo o al método con el que se obtiene la superficie declarada frente al cálculo sobre la geometría. El cálculo de la aplicación utiliza el polígono recibido y una proyección métrica; no sustituye al dato oficial `areaValue`.

## 4. Finca dudosa

La finca recibida por correo se rechaza. Hay dos motivos independientes:

1. No se proporciona el CRS. Según el enunciado, no se puede asumir un sistema de coordenadas por la magnitud o apariencia de los números.
2. La secuencia de vértices del WKT forma un polígono autointersectado (tipo *bow-tie*). La comprobación de validez geométrica lo identifica como `Self-intersection`; no debe repararse automáticamente porque eso alteraría la geometría original.

En `resultados.json`, el motivo registrado es el primero que encuentra el validador: falta indicar el CRS. La segunda comprobación confirma que, aunque se indicase un CRS, la geometría seguiría siendo inválida.

## 5. Reproducibilidad y comprobación

El comando de la Parte A es:

```bash
python -m scripts.run_parte_a
```

Se ejecuta desde la raíz del proyecto. Consulta el Catastro público para las parcelas de Los Pinarejos y las dos referencias adicionales, y genera `resultados.json`.

Las pruebas automatizadas no dependen del Catastro real: levantan un servidor HTTP local que simula respuestas correctas, vacías y fallidas. También verifican el cálculo de 13,6 ha, la ausencia de CRS, el rechazo de geometrías autointersectadas y el rechazo de entradas que no son polígonos.

El resultado JSON incluido en la entrega corresponde a la consulta guardada en el proyecto. El servicio Catastro es externo y puede cambiar o no estar disponible; para reproducir los datos en otro momento debe volver a ejecutarse el comando y conservarse la fecha de consulta en el registro de la entrega.
