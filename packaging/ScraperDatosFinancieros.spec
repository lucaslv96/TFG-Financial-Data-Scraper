# Especificación de PyInstaller para generar el ejecutable de la interfaz gráfica.
# Uso (desde la raíz del repositorio):  pyinstaller packaging/ScraperDatosFinancieros.spec
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH).parent

# Selenium carga sus módulos de forma diferida e incluye el binario de Selenium Manager
selenium_datas, selenium_binaries, selenium_hidden = collect_all("selenium")

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "resources" / "icon.ico"), "resources"), *selenium_datas],
    binaries=selenium_binaries,
    hiddenimports=selenium_hidden,
    excludes=["pytest"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    name="ScraperDatosFinancieros",
    icon=str(ROOT / "resources" / "icon.ico"),
    console=False,
    upx=False,
)
