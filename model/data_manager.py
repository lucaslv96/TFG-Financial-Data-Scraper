import pandas as pd
from PyQt5.QtCore import QAbstractTableModel, Qt
from scrapers.yahoo_finance_scraper import YahooFinanceScraper

# ---------------------------------------------------------------------------
# Campos válidos de Yahoo Finance por tipo de estado financiero
# ---------------------------------------------------------------------------
_YAHOO_BALANCE_ITEMS = [
    'Stockholders Equity', 'Current Assets', 'Other Equity Adjustments',
    'Investments And Advances', 'Common Stock', 'Current Deferred Revenue',
    'Current Debt', 'Payables', 'Invested Capital',
    'Other Non Current Liabilities',
    'Long Term Debt And Capital Lease Obligation', 'Properties',
    'Total Non Current Liabilities Net Minority Interest',
    'Cash Cash Equivalents And Short Term Investments', 'Commercial Paper',
    'Long Term Debt', 'Other Receivables', 'Cash And Cash Equivalents',
    'Share Issued', 'Total Assets', 'Other Current Borrowings',
    'Total Capitalization', 'Current Debt And Capital Lease Obligation',
    'Total Tax Payable', 'Available For Sale Securities', 'Net PPE',
    'Current Capital Lease Obligation', 'Other Current Assets',
    'Net Tangible Assets', 'Total Liabilities Net Minority Interest',
    'Accounts Payable', 'Other Properties', 'Current Deferred Liabilities',
    'Current Liabilities', 'Income Tax Payable', 'Receivables',
    'Common Stock Equity', 'Gains Losses Not Affecting Retained Earnings',
    'Tradeand Other Payables Non Current', 'Total Non Current Assets',
    'Machinery Furniture Equipment', 'Other Investments', 'Leases',
    'Investmentin Financial Assets', 'Non Current Deferred Assets',
    'Capital Stock', 'Total Debt', 'Other Non Current Assets',
    'Accounts Receivable', 'Gross PPE', 'Inventory', 'Cash Financial',
    'Accumulated Depreciation', 'Other Current Liabilities',
    'Treasury Shares Number', 'Working Capital', 'Capital Lease Obligations',
    'Total Equity Gross Minority Interest', 'Net Debt', 'Tangible Book Value',
    'Retained Earnings', 'Payables And Accrued Expenses',
    'Land And Improvements', 'Other Short Term Investments',
    'Non Current Deferred Taxes Assets', 'Ordinary Shares Number',
    'Cash Equivalents', 'Long Term Capital Lease Obligation',
]

_YAHOO_INCOME_ITEMS = [
    'Basic EPS', 'Interest Income Non Operating', 'Operating Expense',
    'Selling General And Administration', 'Diluted EPS',
    'Net Income From Continuing Operation Net Minority Interest',
    'Tax Rate For Calcs', 'Net Interest Income', 'Reconciled Cost Of Revenue',
    'Interest Expense', 'Operating Income', 'Other Non Operating Income Expenses',
    'EBIT', 'Gross Profit', 'Interest Expense Non Operating', 'Basic Average Shares',
    'Net Income Common Stockholders', 'Diluted NI Availto Com Stockholders',
    'Research And Development', 'EBITDA', 'Interest Income', 'Normalized Income',
    'Pretax Income', 'Other Income Expense', 'Diluted Average Shares',
    'Normalized EBITDA', 'Reconciled Depreciation', 'Tax Effect Of Unusual Items',
    'Cost Of Revenue', 'Total Expenses', 'Tax Provision',
    'Total Operating Income As Reported', 'Operating Revenue',
    'Net Income From Continuing And Discontinued Operation',
    'Net Non Operating Interest Income Expense', 'Total Revenue', 'Net Income',
    'Net Income Continuous Operations', 'Net Income Including Noncontrolling Interests',
]

_YAHOO_CASHFLOW_ITEMS = [
    'Issuance Of Debt', 'Net Issuance Payments Of Debt',
    'Depreciation And Amortization', 'Change In Payable',
    'Interest Paid Supplemental Data', 'Change In Inventory',
    'Deferred Tax', 'Repayment Of Debt', 'Change In Other Current Assets',
    'Change In Other Current Liabilities', 'Changes In Account Receivables',
    'Other Non Cash Items', 'Cash Flow From Continuing Investing Activities',
    'Net Business Purchase And Sale', 'Operating Cash Flow',
    'Financing Cash Flow', 'Issuance Of Capital Stock',
    'Net Long Term Debt Issuance', 'Common Stock Issuance',
    'Change In Account Payable', 'Capital Expenditure', 'Deferred Income Tax',
    'Depreciation Amortization Depletion', 'Changes In Cash',
    'Net Short Term Debt Issuance', 'Common Stock Dividend Paid',
    'Sale Of Investment', 'Stock Based Compensation',
    'Long Term Debt Payments', 'Cash Flow From Continuing Financing Activities',
    'Change In Working Capital', 'Investing Cash Flow',
    'Cash Flow From Continuing Operating Activities', 'Purchase Of Investment',
    'Repurchase Of Capital Stock', 'Beginning Cash Position',
    'Common Stock Payments', 'Long Term Debt Issuance',
    'Net Common Stock Issuance', 'Purchase Of Business',
    'Income Tax Paid Supplemental Data', 'Net Income From Continuing Operations',
    'Net Other Investing Changes', 'Free Cash Flow',
    'Net Investment Purchase And Sale', 'Cash Dividends Paid',
    'End Cash Position', 'Net PPE Purchase And Sale', 'Change In Receivables',
    'Net Other Financing Charges', 'Change In Other Working Capital',
    'Change In Payables And Accrued Expense', 'Purchase Of PPE',
]

YAHOO_ITEMS = {
    'balance':  _YAHOO_BALANCE_ITEMS,
    'income':   _YAHOO_INCOME_ITEMS,
    'cashflow': _YAHOO_CASHFLOW_ITEMS,
}

_YAHOO_FALLBACK_KEYWORDS = {
    'balance':  ['asset', 'liability', 'equity', 'debt', 'cash', 'inventory',
                 'receivable', 'payable', 'stock', 'retained', 'capital'],
    'income':   ['revenue', 'income', 'expense', 'profit', 'ebit', 'ebitda',
                 'eps', 'tax', 'operating', 'cost', 'gross'],
    'cashflow': ['cash', 'flow', 'depreciation', 'amortization', 'change',
                 'investment', 'financing', 'operating', 'dividend', 'issuance'],
}

# Añade la clase PandasModel directamente en este archivo
class PandasModel(QAbstractTableModel):
    def __init__(self, df=None, parent=None):
        QAbstractTableModel.__init__(self, parent)
        self._df = df if df is not None else pd.DataFrame()

    def rowCount(self, parent=None):
        return len(self._df.index)

    def columnCount(self, parent=None):
        return len(self._df.columns)

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.DisplayRole:
            return str(self._df.iloc[index.row(), index.column()])
        return None

    def headerData(self, col, orientation, role):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            if col < len(self._df.columns):
                return self._df.columns[col]
        return None

    def setDataFrame(self, df):
        self.beginResetModel()
        self._df = df.copy()
        self.endResetModel()

# ---------------------------------------------------------------------------
# Campos de Google Finance por tipo de estado financiero
# (nombres de la pestaña "Finanzas" de Google Finance en español)
# ---------------------------------------------------------------------------
GOOGLE_ITEMS = {
    'income': [
        'Ingresos', 'Gastos operativos', 'Ingresos netos', 'Margen de beneficios neto',
        'Beneficio por acción', 'EBITDA', 'Tipo impositivo efectivo',
    ],
    'balance': [
        'Efectivo e inversiones a corto plazo', 'Activos totales', 'Pasivos totales',
        'Patrimonio total', 'Acciones en circulación', 'Precio/valor contable',
        'Retorno sobre los activos', 'Retorno sobre el capital',
    ],
    'cashflow': [
        'Ingresos netos', 'Flujo de efectivo de operaciones', 'Flujo de efectivo de inversión',
        'Flujo de efectivo de financiación', 'Variación neta de efectivo', 'Flujo de efectivo libre',
    ],
}

_PREFIJOS_GOOGLE = r'^(Income_|Balance_|Cashflow_)'


def columnas_vacias():
    """DataFrame vacío con la columna de conceptos ('Datos')."""
    return pd.DataFrame(columns=['Datos'])


def filtrar_datos_google(df, data_type):
    """Devuelve las filas de Google Finance del tipo indicado con una columna 'Datos'.

    Acepta tanto el DataFrame del scraper (conceptos en el índice, con prefijo
    Income_/Balance_/Cashflow_) como el importado de Excel/SQLite (columna 'Datos').
    """
    if df.empty or data_type not in GOOGLE_ITEMS:
        return pd.DataFrame()
    items_filtro = GOOGLE_ITEMS[data_type]

    if 'Datos' in df.columns:
        # Datos importados: limpiar prefijos y filtrar por concepto
        df_clean = df.copy()
        df_clean['Datos'] = df_clean['Datos'].astype(str).str.replace(_PREFIJOS_GOOGLE, '', regex=True)
        filtrado = df_clean[df_clean['Datos'].isin(items_filtro)]
        return filtrado.drop_duplicates(subset='Datos', keep='first')

    # Datos en vivo: conceptos en el índice (con o sin prefijo)
    indices_existentes = []
    for item in items_filtro:
        for candidato in [item] + [p + item for p in ('Income_', 'Balance_', 'Cashflow_')]:
            if candidato in df.index and candidato not in indices_existentes:
                indices_existentes.append(candidato)
                break

    if not indices_existentes:
        return columnas_vacias()

    filtered_df = df.loc[indices_existentes].copy()
    filtered_df = filtered_df.reset_index().rename(columns={'index': 'Datos'})
    filtered_df['Datos'] = filtered_df['Datos'].str.replace(_PREFIJOS_GOOGLE, '', regex=True)
    return filtered_df

def filtrar_datos_yahoo(ticker, tipo_dato):
    """Descarga de Yahoo Finance el estado indicado y lo filtra por tipo."""
    if tipo_dato not in YAHOO_ITEMS:
        return pd.DataFrame()
    data = YahooFinanceScraper().get_financial_data(ticker, tipo_dato)
    return filtrar_datos_yahoo_importados(data, tipo_dato)


def filtrar_datos_yahoo_importados(yahoo_df, tipo_dato):
    """
    Filtra datos de Yahoo Finance ya descargados o importados según el tipo de dato.
    No hace llamadas a la API.
    """
    if yahoo_df is None or yahoo_df.empty or 'Datos' not in yahoo_df.columns:
        return columnas_vacias()

    if tipo_dato not in YAHOO_ITEMS:
        return columnas_vacias()

    filtered_df = yahoo_df.loc[yahoo_df['Datos'].astype(str).isin(YAHOO_ITEMS[tipo_dato])]

    if filtered_df.empty and tipo_dato in _YAHOO_FALLBACK_KEYWORDS:
        keywords = _YAHOO_FALLBACK_KEYWORDS[tipo_dato]
        mask = yahoo_df['Datos'].astype(str).str.contains('|'.join(keywords), case=False, na=False)
        filtered_df = yahoo_df[mask]

    return filtered_df.drop_duplicates(subset='Datos', keep='first')

# ---------------------------------------------------------------------------
# Campos de Macrotrends por tipo de estado financiero
# ---------------------------------------------------------------------------
MACROTRENDS_ITEMS = {
    'income': ['Revenue', 'Cost Of Goods Sold', 'Gross Profit', 'Research And Development Expenses', 'SG&A Expenses', 
                   'Other Operating Income Or Expenses', 'Operating Expenses', 'Operating Income', 'Total Non-Operating Income/Expense',
                   'Pre-Tax Income', 'Income Taxes', 'Income After Taxes', 'Other Income', 'Income From Continuous Operations',
                   'Income From Discontinued Operations', 'Net Income', 'EBITDA', 'EBIT', 'Basic Shares Outstanding', 'Shares Outstanding',
                   'Basic EPS', 'EPS - Earnings Per Share'],
    'balance': ['Cash On Hand', 'Receivables', 'Inventory', 'Pre-Paid Expenses', 'Other Current Assets', 'Total Current Assets', 
                    'Property, Plant, And Equipment', 'Long-Term Investments', 'Goodwill And Intangible Assets', 'Other Long-Term Assets', 
                    'Total Long-Term Assets', 'Total Assets', 'Total Current Liabilities', 'Long Term Debt', 'Other Non-Current Liabilities', 
                    'Total Long Term Liabilities', 'Total Liabilities', 'Common Stock Net', 'Retained Earnings (Accumulated Deficit)', 
                    'Comprehensive Income', 'Other Share Holders Equity', 'Share Holder Equity', 'Total Liabilities And Share Holders Equity'],
    'cashflow': ['Net Income/Loss', 'Total Depreciation And Amortization - Cash Flow', 'Other Non-Cash Items', 'Total Non-Cash Items', 
                     'Change In Accounts Receivable', 'Change In Inventories', 'Change In Accounts Payable', 'Change In Assets/Liabilities', 
                     'Total Change In Assets/Liabilities', 'Cash Flow From Operating Activities', 'Net Change In Property, Plant, And Equipment',
                     'Net Change In Intangible Assets', 'Net Acquisitions/Divestitures', 'Net Change In Short-term Investments', 'Net Change In Long-Term Investments',
                     'Net Change In Investments - Total', 'Investing Activities - Other', 'Cash Flow From Investing Activities', 'Net Long-Term Debt', 
                     'Net Current Debt', 'Debt Issuance/Retirement Net - Total', 'Net Common Equity Issued/Repurchased', 'Net Total Equity Issued/Repurchased',
                     'Total Common And Preferred Stock Dividends Paid', 'Financial Activities - Other', 'Cash Flow From Financial Activities', 
                     'Net Cash Flow', 'Stock-Based Compensation', 'Common Stock Dividends Paid'],
}


def filtrar_datos_macrotrends(df, data_type):
    if df.empty or 'Datos' not in df.columns or data_type not in MACROTRENDS_ITEMS:
        return pd.DataFrame()
    return df.loc[df['Datos'].astype(str).isin(MACROTRENDS_ITEMS[data_type])]
