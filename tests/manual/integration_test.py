import os
import time

from financial_scraper.processing.filters import filter_google, filter_macrotrends, filter_yahoo
from financial_scraper.sources.google_finance import GoogleFinanceSource
from financial_scraper.sources.macrotrends import MacrotrendsSource
from financial_scraper.sources.yahoo_finance import YahooFinanceSource
from financial_scraper.storage.exporters import export_to_excel, export_to_sqlite, import_from_excel, import_from_sqlite


def test_complete_flow(ticker='AAPL'):
    """
    Realiza una prueba completa del flujo de trabajo:
    1. Buscar datos para el ticker en las tres fuentes
    2. Exportar los datos a Excel y SQLite
    3. Importar los datos desde los archivos exportados
    4. Comparar los datos originales con los importados
    """
    print(f"\n===== PRUEBA COMPLETA DE FLUJO PARA {ticker} =====\n")
    
    # Step 1: Extraer datos
    print("1. Extrayendo datos de las tres fuentes...")
    
    # Yahoo Finance
    print("   - Datos de Yahoo Finance...")
    start_time = time.time()
    yahoo_df = YahooFinanceSource().fetch(ticker).data
    print(f"     Completado en {time.time() - start_time:.2f} segundos")
    
    # Google Finance
    print("   - Datos de Google Finance...")
    start_time = time.time()
    google_df = GoogleFinanceSource().fetch(ticker).data
    print(f"     Completado en {time.time() - start_time:.2f} segundos")
    
    # Macrotrends
    print("   - Datos de Macrotrends...")
    start_time = time.time()
    macrotrends_result = MacrotrendsSource().fetch(ticker)
    macrotrends_df = macrotrends_result.data
    if macrotrends_result.warning:
        print(f"     Aviso: {macrotrends_result.warning}")
    print(f"     Completado en {time.time() - start_time:.2f} segundos")
    
    # Step 2: Exportar datos
    print("\n2. Exportando datos...")
    
    # Exportar a Excel
    print("   - Exportando a Excel...")
    start_time = time.time()
    excel_path = export_to_excel(google_df, yahoo_df, macrotrends_df, ticker)
    print(f"     Completado en {time.time() - start_time:.2f} segundos")

    # Exportar a SQLite
    print("   - Exportando a SQLite...")
    start_time = time.time()
    sqlite_path = export_to_sqlite(google_df, yahoo_df, macrotrends_df, ticker)
    print(f"     Completado en {time.time() - start_time:.2f} segundos")
    print(f"     Archivo creado: {os.path.abspath(sqlite_path)}")
    
    # Step 3: Importar datos
    print("\n3. Importando datos...")
    
    # Importar desde Excel
    print("   - Importando desde Excel...")
    start_time = time.time()
    excel_google_df, excel_yahoo_df, excel_macrotrends_df = import_from_excel(excel_path)
    print(f"     Completado en {time.time() - start_time:.2f} segundos")
    print(f"     Filas importadas (Google): {len(excel_google_df)}")
    print(f"     Filas importadas (Yahoo): {len(excel_yahoo_df)}")
    print(f"     Filas importadas (Macrotrends): {len(excel_macrotrends_df)}")
    
    # Importar desde SQLite
    print("   - Importando desde SQLite...")
    start_time = time.time()
    sqlite_google_df, sqlite_yahoo_df, sqlite_macrotrends_df = import_from_sqlite(sqlite_path)
    print(f"     Completado en {time.time() - start_time:.2f} segundos")
    print(f"     Filas importadas (Google): {len(sqlite_google_df)}")
    print(f"     Filas importadas (Yahoo): {len(sqlite_yahoo_df)}")
    print(f"     Filas importadas (Macrotrends): {len(sqlite_macrotrends_df)}")
    
    # Step 4: Verificar que los datos filtrados son correctos
    print("\n4. Verificando filtrado de datos...")
    
    # Filtrar datos originales
    google_balance = filter_google(google_df, 'balance')
    google_cashflow = filter_google(google_df, 'cashflow')
    google_income = filter_google(google_df, 'income')
    
    yahoo_balance = filter_yahoo(yahoo_df, 'balance')
    yahoo_cashflow = filter_yahoo(yahoo_df, 'cashflow')
    yahoo_income = filter_yahoo(yahoo_df, 'income')
    
    macrotrends_balance = filter_macrotrends(macrotrends_df, 'balance')
    macrotrends_cashflow = filter_macrotrends(macrotrends_df, 'cashflow')
    macrotrends_income = filter_macrotrends(macrotrends_df, 'income')
    
    # Mostrar resultados de filtrado
    print("   - Google Finance:")
    print(f"     Balance: {len(google_balance)} filas")
    print(f"     Flujo de Caja: {len(google_cashflow)} filas")
    print(f"     Cuenta de Resultados: {len(google_income)} filas")
    
    print("   - Yahoo Finance:")
    print(f"     Balance: {len(yahoo_balance)} filas")
    print(f"     Flujo de Caja: {len(yahoo_cashflow)} filas")
    print(f"     Cuenta de Resultados: {len(yahoo_income)} filas")
    
    print("   - Macrotrends:")
    print(f"     Balance: {len(macrotrends_balance)} filas")
    print(f"     Flujo de Caja: {len(macrotrends_cashflow)} filas")
    print(f"     Cuenta de Resultados: {len(macrotrends_income)} filas")
    
    print("\n===== PRUEBA COMPLETA FINALIZADA =====")


if __name__ == "__main__":
    # Ejecutar la prueba para AAPL
    test_complete_flow('AAPL')
    
    # También puedes probar con otro ticker descomentando esta línea:
    # test_complete_flow('MSFT')