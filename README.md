# Dendron · Plataforma de gestión forestal

Aplicación de demostración para dar de alta fincas, calcular su superficie y consultar las parcelas catastrales que intersectan con ellas. La solución utiliza Python para los cálculos geográficos y la API, PostgreSQL para la persistencia, y React + Leaflet para la interfaz.

## 1. Funcionalidades

- Alta de fincas mediante nombre, geometría WKT y CRS explícito.
- Validación de que la geometría sea `Polygon` o `MultiPolygon`, tenga coordenadas finitas, superficie positiva y sea topológicamente válida. No se asigna un CRS por defecto ni se reparan geometrías inválidas.
- Transformación de coordenadas entre el CRS de entrada, ETRS89 y EPSG:4326.
- Cálculo de superficies en metros cuadrados utilizando el huso UTM ETRS89 correspondiente a la longitud de la finca.
- Consulta de parcelas del Catastro mediante su servicio WFS, recorte geométrico con la finca y cálculo de porcentajes.
- Persistencia de la finca incluso cuando la consulta al Catastro falla. El estado de la capa se informa como `ok`, `vacio` o `fallida`.
- Listado, detalle y visualización de la finca y las intersecciones sobre un mapa Leaflet.

## 2. Arquitectura

```text
Dendron/
├── api/                 # API FastAPI, esquemas y acceso a datos
├── geo/                 # Validación, CRS, Catastro y análisis espacial
├── frontend/            # Aplicación React + Vite + Leaflet
├── scripts/             # Ejecución de la Parte A
├── tests/               # Pruebas unitarias y de integración
├── resultados.json      # Resultado estructurado de la Parte A
├── RESULTADOS.md        # Explicación y comprobación de resultados
├── AI_LOG.md            # Registro de uso de IA
├── requirements.txt     # Dependencias Python
└── docker-compose.yaml  # Servicio PostgreSQL
```

La lógica geográfica está separada de la API para poder probar los cálculos sin depender de las rutas HTTP. Las pruebas sustituyen el servicio real del Catastro por un servidor HTTP local simulado; por tanto, no necesitan que el Catastro público esté disponible.

## 3. Requisitos

- Python 3.11 o superior.
- Node.js 20 o superior y npm.
- Docker Desktop o Docker Engine con Docker Compose.

## 4. Puesta en marcha

Los comandos siguientes se muestran para PowerShell en Windows. En Linux/macOS, activa el entorno virtual con `source .venv/bin/activate` y exporta las variables con `export NOMBRE=valor`.

### 4.1. Backend y base de datos

Desde la carpeta raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Arranca PostgreSQL:

```powershell
docker compose up -d db
```

Configura la conexión antes de iniciar la API:

```powershell
$env:DATABASE_URL = "postgresql+psycopg://dendron:dendron_password@localhost:5432/dendron"
```

El servicio público del Catastro se utiliza por defecto. Para apuntar a otra URL (por ejemplo, un servicio simulado), define `CATASTRO_WFS_URL` en el entorno antes de arrancar la API:

```powershell
$env:CATASTRO_WFS_URL = "http://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx"
```

Inicia el servidor:

```powershell
uvicorn api.main:app --reload
```

La API queda disponible en `http://localhost:8000` y su documentación interactiva en `http://localhost:8000/docs`.

### 4.2. Frontend

Abre otra terminal y ejecuta:

```powershell
cd frontend
npm ci
npm run dev
```

La interfaz se sirve normalmente en `http://localhost:5173`. Por defecto, el frontend se conecta a `http://localhost:8000`. Si la API está en otra dirección, crea `frontend/.env.local` con:

```dotenv
VITE_API_URL=http://localhost:8000
```

Vuelve a iniciar Vite después de cambiar las variables `VITE_`.

## 5. Contrato de la API

### `POST /fincas`

Recibe un JSON con `nombre`, `geometria` (WKT) y `crs` (por ejemplo, `EPSG:23030`). El campo `crs` puede ser nulo en el esquema de entrada, pero la validación geográfica rechaza la finca si no se proporciona un sistema de coordenadas válido.

- `201`: finca creada y devuelta con sus parcelas y estados de capa.
- `400`: datos o geometría no válidos; el cuerpo contiene `{"detail": "mensaje comprensible"}`.

### `GET /fincas`

Devuelve las fincas guardadas con `id`, `nombre` y `superficie_ha`.

### `GET /fincas/{id}`

Devuelve el detalle de una finca, con parcelas, estados de capa y GeoJSON para el mapa. Devuelve `404` cuando el identificador no existe.

## 6. Ejecución de la Parte A

Desde la raíz del proyecto y con conexión al servicio público del Catastro:

```powershell
python -m scripts.run_parte_a
```

El comando calcula Los Pinarejos, consulta las dos referencias catastrales adicionales y sobrescribe `resultados.json`. Las dos consultas por referencia catastral necesitan que el servicio WFS esté disponible. La explicación de los cálculos y de la comparación de superficies se encuentra en [RESULTADOS.md](RESULTADOS.md).

## 7. Pruebas y comprobaciones

Las pruebas utilizan un servicio Catastro simulado y una base de datos SQLite temporal. Para evitar que el arranque de pruebas intente inicializar la base de datos PostgreSQL de desarrollo, define SQLite en la terminal antes de ejecutarlas:

```powershell
$env:DATABASE_URL = "sqlite://"
python -m pytest -q
```

En la versión entregada se han ejecutado **16 pruebas**, todas superadas. Cubren el flujo de alta/listado/detalle, los estados de respuesta del Catastro, el rechazo de fincas sin CRS, geometrías autointersectadas, geometrías no poligonales y CRS desconocidos, además del cálculo de 13,6 ha para Los Pinarejos.

Comprobaciones del frontend:

```powershell
cd frontend
npm ci
npm run lint
npm run build
```

## 8. Variables de entorno

| Variable | Uso | Valor por defecto |
|---|---|---|
| `DATABASE_URL` | Cadena de conexión SQLAlchemy | PostgreSQL local definido en `api/db.py` |
| `CATASTRO_WFS_URL` | URL base del servicio WFS del Catastro | Servicio WFS público del Catastro |
| `VITE_API_URL` | URL base de la API desde React | `http://localhost:8000` |

## 9. Decisiones y limitaciones

- Se rechazan geometrías que no sean polígonos, que estén vacías, no sean válidas o no tengan superficie positiva. No se aplica `make_valid` ni ninguna reparación automática porque podría modificar el límite y la superficie declarada.
- El CRS debe ser explícito y reconocible por PyProj. No se intenta inferirlo a partir de los valores de las coordenadas.
- La intersección se calcula sobre las geometrías en EPSG:4326 y las superficies se recalculan proyectando al huso UTM ETRS89 correspondiente. Las superficies se presentan redondeadas; por ello, los porcentajes mostrados pueden sumar 99,99 % o 100,01 %.
- La consulta del Catastro es síncrona y puede aumentar el tiempo de respuesta de `POST /fincas`. La ejecución en segundo plano se dejó como mejora opcional.
- El proyecto es una demo técnica: no incorpora autenticación ni autorización, y la configuración CORS está abierta para facilitar la ejecución local. No debe desplegarse en producción sin endurecer estos aspectos.
- No se ha implementado el cruce opcional con Red Natura 2000 ni una integración continua.

## 10. Mejoras futuras

Como siguientes pasos, se podría ejecutar el análisis geográfico en segundo plano, añadir paginación y filtros al listado, incorporar una capa ambiental como Red Natura 2000, automatizar las pruebas en CI y ajustar CORS y autenticación para un despliegue real.
