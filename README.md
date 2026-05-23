# TFG Financial Data Scraper

Aplicacion de escritorio desarrollada en Python para consultar, comparar y exportar informacion financiera de empresas cotizadas a partir de tres fuentes: Google Finance, Yahoo Finance y Macrotrends.

El proyecto nace como Trabajo de Fin de Grado y esta orientado a resolver un problema practico: centralizar datos financieros que normalmente estan dispersos en distintas plataformas, normalizarlos y mostrarlos de forma comparable para facilitar el analisis de balances, cuentas de resultados y flujos de caja.

## Utilidad

La aplicacion permite introducir un ticker bursatil, por ejemplo `AAPL`, `SAN`, `TEF` o `META`, y recuperar datos financieros desde varias fuentes en paralelo. Despues presenta la informacion en una interfaz grafica con tablas, filtros, equivalencias entre metricas y graficos comparativos.

Esta herramienta es util para:

- Comparar datos financieros de una misma empresa entre proveedores distintos.
- Detectar diferencias de nomenclatura entre Google Finance, Yahoo Finance y Macrotrends.
- Analizar estados financieros historicos de los ultimos ejercicios disponibles.
- Exportar datos a Excel o SQLite para analizarlos posteriormente.
- Trabajar sin repetir manualmente busquedas en multiples webs financieras.

## Funcionalidades principales

- Busqueda multi-fuente por ticker.
- Scraping automatizado de Google Finance con Selenium y Firefox headless.
- Extraccion de datos de Yahoo Finance mediante `yfinance`.
- Scraping de Macrotrends con Selenium y BeautifulSoup.
- Ejecucion paralela de busquedas mediante `QThread` para mantener fluida la interfaz.
- Normalizacion de datos en `pandas.DataFrame`.
- Deteccion dinamica de ejercicios disponibles, evitando depender de anos escritos a mano.
- Separacion de informacion por tipo de estado financiero:
  - Balance.
  - Cuenta de resultados.
  - Flujo de caja.
- Tabla de equivalencias editable entre metricas de distintas fuentes.
- Visualizacion comparada de datos equivalentes.
- Graficos interactivos con Matplotlib:
  - Lineas.
  - Barras.
  - Areas.
  - Opcion de normalizacion para comparar escalas.
- Exportacion e importacion en:
  - Excel (`.xlsx`) con varias hojas.
  - SQLite (`.sqlite`) con tablas por fuente.
- Tests unitarios, pruebas de integracion y pruebas de rendimiento.
- Integracion continua con GitHub Actions y analisis SonarCloud.
- Inicializacion local de equivalencias sin depender de una llamada de red en el primer arranque.

## Tecnologias utilizadas

| Tecnologia | Uso en el proyecto |
|---|---|
| Python | Lenguaje principal de la aplicacion |
| PyQt5 | Interfaz grafica de escritorio |
| Selenium | Automatizacion web y scraping de Google Finance y Macrotrends |
| Firefox Headless | Navegador utilizado por Selenium |
| BeautifulSoup4 | Parseo de HTML en Macrotrends |
| yfinance | Obtencion de datos financieros desde Yahoo Finance |
| pandas | Limpieza, transformacion y modelado tabular de datos |
| NumPy | Normalizacion y preparacion de datos numericos para graficos |
| Matplotlib | Visualizacion de comparativas financieras |
| SQLite | Persistencia local de equivalencias y exportacion de datos |
| OpenPyXL | Lectura y escritura de archivos Excel |
| Pytest | Tests unitarios |
| GitHub Actions | Integracion continua |
| SonarCloud | Analisis de calidad de codigo |

## Arquitectura

El proyecto sigue una estructura basada en MVC, separando interfaz, logica de negocio, modelo de datos y adquisicion externa:

```text
view/          Interfaz de usuario con PyQt5
controller/    Coordinacion de busquedas, tablas, equivalencias y graficos
model/         Persistencia, transformacion de datos e import/export
scrapers/      Conectores con Google Finance, Yahoo Finance y Macrotrends
tests/         Tests unitarios, integracion y rendimiento
```

Flujo principal:

```text
Ticker introducido por el usuario
        |
        v
Controlador principal
        |
        v
Workers en paralelo con QThread
        |
        +--> Google Finance Scraper
        +--> Yahoo Finance Scraper
        +--> Macrotrends Scraper
        |
        v
Normalizacion con pandas
        |
        v
Tablas, equivalencias, graficos y exportaciones
```

## Estructura del proyecto

```text
TFG/
|-- main.py
|-- config.py
|-- pyproject.toml
|-- requirements.txt
|-- controller/
|-- model/
|-- scrapers/
|-- view/
|-- tests/
|-- data/
|   |-- db/
|   `-- export/
`-- resources/
```

## Instalacion

Requisitos:

- Python 3.9 o superior.
- Firefox instalado.
- Entorno con soporte grafico para ejecutar la interfaz PyQt5.

Instalacion recomendada:

```bash
pip install -e .
```

Tambien se puede instalar usando:

```bash
pip install -r requirements.txt
```

## Ejecucion

```bash
python main.py
```

Al iniciar, la aplicacion crea automaticamente la base de datos local de equivalencias en `data/db/equivalencias.sqlite` si todavia no existe.

## Tests

Tests unitarios sin dependencia de red, Firefox ni display:

```bash
pytest tests/test_unit.py -v
```

Prueba completa de flujo:

```bash
python tests/integration_test.py
```

Pruebas de rendimiento:

```bash
python tests/performance_tests.py
```

Las pruebas de integracion y rendimiento pueden requerir conexion a internet y Firefox disponible para Selenium.

## Que demuestra este proyecto

- Desarrollo de una aplicacion de escritorio completa con Python y PyQt5.
- Integracion de multiples fuentes de datos externas con estrategias distintas: API, scraping dinamico y parseo HTML.
- Uso de hilos para ejecutar tareas costosas sin bloquear la interfaz.
- Filtrado local de datos ya descargados para evitar llamadas de red innecesarias desde la UI.
- Limpieza, transformacion y comparacion de datos financieros con pandas.
- Persistencia local con SQLite y exportacion a formatos reutilizables.
- Diseno de una arquitectura modular con separacion entre vista, controlador, modelo y scrapers.
- Creacion de tests unitarios con mocks para aislar dependencias pesadas.
- Configuracion de CI con GitHub Actions y analisis de calidad con SonarCloud.

## Nota

El acceso a fuentes externas puede variar con el tiempo porque depende de la disponibilidad de las paginas, cambios en su HTML o limitaciones de los proveedores. Por ello, el proyecto incluye importacion y exportacion de datos para poder trabajar tambien con resultados previamente guardados.
