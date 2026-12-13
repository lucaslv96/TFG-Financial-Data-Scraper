# TFG Financial Data Scraper

Aplicación de escritorio en Python que obtiene los estados financieros anuales de una empresa cotizada a partir de su ticker (`AAPL`, `SAN`, `TEF`…) en tres fuentes (Google Finance, Yahoo Finance y Macrotrends) y los muestra de forma comparada.

Es mi **Trabajo de Fin de Grado** del Grado en Ingeniería Informática en Tecnologías de la Información (Escuela Politécnica de Ingeniería de Gijón, Universidad de Oviedo), presentado en julio de 2025 con el título *«Obtención de datos bursátiles de diferentes páginas web y comparación de estos»*. En diciembre de 2026 lo he puesto al día, porque Google Finance había cambiado de diseño, y he reorganizado el código.

## Estado de las fuentes (diciembre de 2026)

| Fuente | Cómo se obtiene | Estado |
|---|---|---|
| Google Finance | Selenium + Firefox headless, pestaña *Finanzas*, periodo *Anual* | Funciona |
| Yahoo Finance | Librería `yfinance` (sin scraping) | Funciona |
| Macrotrends | Selenium + BeautifulSoup | **Bloqueada**: la web exige una verificación humana de Cloudflare. La aplicación lo detecta, muestra un aviso y sigue con las otras dos fuentes. No se intenta saltar la verificación. |

## Funcionalidades

- **Búsqueda en paralelo:** consulta las tres fuentes a la vez, con un hilo (`QThread`) por fuente para no bloquear la interfaz.
- **Ejercicios:** muestra los cuatro últimos ejercicios anuales disponibles. Los años se detectan a partir de los datos, no están escritos en el código.
- **Tablas por fuente:** separadas en balance, cuenta de resultados y flujo de caja, con un buscador encima de cada tabla.
- **Ticker alternativo:** si una fuente no devuelve datos, se puede repetir la búsqueda solo en esa fuente con otro ticker.
- **Datos equivalentes:** una pestaña pone juntos los conceptos equivalentes de las tres fuentes (por ejemplo *Ingresos* / *Operating Revenue* / *Revenue*) y permite filtrar por año.
- **Gráficos comparativos:** al pulsar un concepto se abre un gráfico de Matplotlib con los valores de cada fuente.
  - Puede ser de líneas, barras o áreas.
  - Incluye una opción para escalar las series.
  - El gráfico se puede guardar como imagen.
- **Equivalencias editables:** un diálogo permite cambiar el nombre con el que se muestra cada concepto y restaurar los valores por defecto. Se guardan en una base de datos SQLite local.
- **Exportar e importar:** en Excel (`.xlsx`, una hoja por fuente) y SQLite (`.sqlite`, una tabla por fuente). Un archivo exportado se puede volver a abrir sin conexión.
- **Línea de comandos:** CLI para consultar y exportar sin abrir la interfaz.

## Tecnologías

| Tecnología | Uso |
|---|---|
| Python 3 | Lenguaje principal |
| PyQt5 | Interfaz gráfica |
| Selenium + Firefox (geckodriver) | Navegación automatizada en Google Finance y Macrotrends |
| BeautifulSoup4 | Parseo del HTML de Macrotrends |
| yfinance | Datos de Yahoo Finance |
| pandas / NumPy | Tratamiento de los datos |
| Matplotlib | Gráficos |
| SQLite (`sqlite3`) | Equivalencias y exportación |
| openpyxl | Lectura y escritura de Excel |
| pytest | Tests |
| GitHub Actions | Integración continua (ejecuta los tests) |

## Estructura

```text
main.py                     Lanza la interfaz gráfica
financial_scraper/
├── config.py               Rutas, tiempos de espera, pausa entre peticiones, URLs y selectores
├── cli.py, __main__.py     Línea de comandos
├── fetching/               Navegador (Selenium), reintentos y detección de Cloudflare
├── sources/                Una fuente por módulo: navegación + parseo (funciones puras)
├── models/                 Resultado de cada fuente y catálogo de campos y equivalencias
├── processing/             Filtrado por tipo de estado, tabla comparativa y conversión de valores
├── storage/                Base de datos de equivalencias y exportación/importación
└── ui/                     Interfaz PyQt5 (vistas, controladores y modelos de tabla)
packaging/                  Especificación de PyInstaller para el .exe
examples/                   Exportación de ejemplo de AAPL (xlsx y sqlite)
tests/
├── test_*.py               Tests unitarios (sin red ni navegador)
├── fixtures/               HTML usado por los tests
└── manual/                 Prueba de flujo completo y de rendimiento (usan red)
data/
├── db/                     equivalencias.sqlite (se crea al arrancar)
└── export/                 Archivos exportados
```

Cada fuente devuelve un resultado con los datos, un aviso opcional y el nombre de la empresa. Si una fuente falla, el error se registra y las demás siguen funcionando.

## Instalación

### Ejecutable para Windows

En [Releases](https://github.com/lucaslv96/TFG-Financial-Data-Scraper/releases) está `ScraperDatosFinancieros.exe`, que no necesita Python. Solo hace falta tener Firefox instalado y conexión a internet. La carpeta `data` (base de datos y exportaciones) se crea junto al ejecutable. Lo genera el workflow `.github/workflows/release.yml` en un equipo Windows de GitHub Actions al subir una etiqueta `vX.Y.Z`, usando `packaging/ScraperDatosFinancieros.spec` (PyInstaller).

### Desde el código fuente

Requisitos:

- Python 3.11 o superior.
- Firefox instalado. Selenium descarga automáticamente geckodriver.
- Un entorno gráfico para la interfaz. La CLI no lo necesita.

```bash
git clone https://github.com/lucaslv96/TFG-Financial-Data-Scraper.git
cd TFG-Financial-Data-Scraper
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` instala el propio paquete en modo editable junto con pytest. Las versiones de las dependencias están fijadas en `pyproject.toml`.

## Uso

### Interfaz gráfica

```bash
python main.py
```

Escribe un ticker y pulsa *Buscar* o Enter. Desde el menú *Archivo* se puede exportar, importar y abrir el diálogo de equivalencias.

### Probar sin conexión

En `examples/` hay una exportación de AAPL generada el 13 de diciembre de 2026 con datos de Google Finance y Yahoo Finance (Macrotrends estaba bloqueada). Abre la aplicación, ve a *Archivo → Importar* y elige `examples/AAPL.xlsx` o `examples/AAPL.sqlite`. Se cargan las tablas, la comparativa y los gráficos sin hacer ninguna búsqueda.

### Línea de comandos

```bash
# Consultar las tres fuentes y mostrar la tabla de datos equivalentes
python -m financial_scraper AAPL

# Solo Google y Yahoo, exportando a Excel y SQLite (data/export/SAN.xlsx y SAN.sqlite)
python -m financial_scraper SAN --sources google yahoo --export xlsx sqlite

# Sin tabla comparativa y con menos mensajes
python -m financial_scraper TEF --no-compare --log-level WARNING
```

Resultado abreviado de `python -m financial_scraper AAPL`:

```text
AAPL - Apple Inc.

Resumen por fuente
  - Google Finance  64 filas
  - Yahoo Finance   156 filas
  - Macrotrends     sin datos  (Macrotrends ha bloqueado el acceso automatizado con una verificación anti-bots de Cloudflare. ...)

Cuenta de resultados
     Fuente             Datos            2026            2025            2024            2023
     Google          Ingresos    478,83 mil M    416,16 mil M    391,04 mil M    383,29 mil M
      Yahoo Operating Revenue  478834000000.0  416161000000.0  391035000000.0  383285000000.0
Macrotrends           Revenue             N/A             N/A             N/A             N/A
...
```

## Tests

```bash
pytest
```

Los tests unitarios no usan red ni navegador. Comprueban:

- El parseo de las tablas de Google Finance, con HTML real capturado de AAPL.
- La detección de la página de Cloudflare, con su texto real.
- El parseo de Macrotrends, con una tabla **sintética**, porque el bloqueo impide capturar una real.
- La conversión del formato de yfinance.
- Los filtros por tipo de estado y la tabla comparativa.
- La conversión de valores a números.
- La base de datos de equivalencias.
- La exportación e importación.

Las pruebas manuales necesitan conexión y Firefox:

```bash
python tests/manual/integration_test.py   # búsqueda → exportar → importar → filtrar
python tests/manual/performance_tests.py  # tiempos de búsqueda y de exportación/importación
```

## Limitaciones conocidas

- **Macrotrends:** no devuelve datos mientras mantenga la verificación de Cloudflare. Solo se pueden ver sus datos importando un archivo exportado antes.
- **Cambios de diseño en Google Finance:** el scraping depende del HTML de la página. Si Google la cambia, hay que actualizar los selectores en `config.py`. La página se carga en español, así que los importes llegan como texto (por ejemplo `478,83 mil M`).
- **Bolsas en Google Finance:** se prueba una lista fija de bolsas (NASDAQ, NYSE, BME, LON…). Si el valor cotiza en otra, Google no lo encuentra.
- **Yahoo Finance:** los estados anuales de `yfinance` ya no incluyen *Total Revenue* ni *EBITDA*, así que se usan *Operating Revenue* y *Normalized EBITDA*. En algunas empresas, como los bancos, estos conceptos no coinciden con los de Google o directamente no existen.
- **Periodo:** solo datos anuales y solo los cuatro últimos ejercicios. No hay datos trimestrales.
- **Formatos sin unificar:** cada fuente muestra sus valores en su formato (texto, unidades o millones de dólares). Solo el gráfico los convierte a números para compararlos.
- **Equivalencias:** editar una equivalencia solo cambia el nombre que se muestra, no el campo que se busca en cada fuente.
- **Tiempo de búsqueda:** al usar un navegador real, una búsqueda tarda entre 10 y 30 segundos según el ticker.

## Scraping responsable

- **Robots.txt:** consulté el `robots.txt` de Google y de Macrotrends en diciembre de 2026. Para un agente genérico (`User-agent: *`), ninguno prohíbe las rutas que usa la aplicación.
- **Términos de uso:** el `robots.txt` no sustituye a los términos de uso de cada web. Si quieres usar la herramienta, revisa esos términos.
- **Volumen de peticiones:** la aplicación solo carga páginas cuando el usuario busca un ticker. Espera al menos 1 s entre cargas (`DELAY_BETWEEN_REQUESTS`) y si una carga falla hace como máximo 3 intentos, con esperas crecientes entre ellos (`RETRY_ATTEMPTS`).
- **Verificaciones anti-bots:** no se evitan ni se resuelven. Si una web muestra una, como hace Cloudflare en Macrotrends, la aplicación deja esa fuente y avisa.
- **Cookies:** la aplicación acepta el aviso de cookies de Google para poder ver la página.
- **Finalidad:** es un proyecto académico y personal. No está pensado para descargas masivas ni para redistribuir los datos. La exportación de `examples/` es una única muestra para probar la aplicación.
