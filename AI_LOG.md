# Registro de uso de herramientas de IA

## Herramienta utilizada

- **Gemini (Google):** apoyo en la estructuración del proyecto, revisión técnica de los bloques de código y documentación, depuración del flujo de despliegue y organización de la entrega en Git.
- **ChatGPT (OpenAI):** asistencia en la revisión final del código, identificación de casos límite, preparación de pruebas adicionales y redacción/revisión de la documentación de entrega.

Este registro recoge la asistencia de herramientas de IA utilizada a lo largo del desarrollo y preparación de esta entrega, siempre contrastada mediante ejecución de pruebas y revisión manual.

## Para qué se utilizó

- Revisar la correspondencia entre los requisitos de la prueba técnica y la implementación.
- Identificar casos de validación que no estaban cubiertos por la batería de pruebas existente.
- Proponer cambios pequeños y verificables en la validación de geometrías y el formulario React.
- Ayudar a redactar las instrucciones de instalación, la explicación de los resultados y este registro.

La IA se utilizó como apoyo. Las modificaciones se contrastaron con el enunciado, el código, las respuestas del servicio simulado y la ejecución de las pruebas.

## Casos en los que la asistencia de IA se quedó corta y cómo se detectaron

### Caso 1. Validación incompleta de tipos geométricos

Una primera revisión se centró en que las geometrías fueran válidas según Shapely y en que las pruebas existentes pasaran, pero no comprobó que la entrada representara realmente una finca poligonal. Al probar manualmente `POINT (1 2)` y una geometría `LINESTRING`, se comprobó que podían superar la validación original y llegar al cálculo con superficie cero.

**Cómo se detectó y corrigió:** se añadieron pruebas específicas para `POINT` y `LINESTRING`, y se modificó `geo/validacion.py` para aceptar exclusivamente `Polygon` y `MultiPolygon`, además de exigir una superficie positiva.

### Caso 2. Comparación insuficiente del WKT de la finca dudosa

La primera revisión identificó una discrepancia en el WKT del script de la Parte A, pero no explicó completamente la consecuencia geométrica de la secuencia de vértices. Al comparar carácter por carácter el WKT del script con el del enunciado y comprobar la validez con Shapely, se observó que faltaba el vértice `578000 4456300` y que el polígono exacto del enunciado se autointersecta.

**Cómo se detectó y corrigió:** se sustituyó el WKT del script por la secuencia exacta del enunciado y se mantuvo una prueba que comprueba que la geometría se rechaza cuando se proporciona un CRS explícito. Para la finca del enunciado, además, el validador rechaza la entrada porque no se ha indicado el CRS.

## Verificación humana

Después de aplicar los cambios:

- Se ejecutó `python -m pytest -q` utilizando `DATABASE_URL=sqlite://`: **16 pruebas superadas**.
- Se ejecutó ESLint sobre `frontend/src`: sin errores ni advertencias.
- Se revisaron manualmente los cambios de validación y la correspondencia del WKT con el documento de la prueba.

La decisión final sobre la aceptación de los resultados y el código corresponde a la persona que entrega y revisa el proyecto, no a la herramienta de IA.
