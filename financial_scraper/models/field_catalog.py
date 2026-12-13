"""Catálogo de campos de cada fuente y equivalencias por defecto.

Las listas indican qué conceptos de cada fuente se muestran para cada tipo de
estado financiero y con qué nombres se inicializa la base de datos de
equivalencias. Si una web cambia los nombres de sus campos, basta con
actualizarlos aquí (y subir ``DB_VERSION`` en storage/equivalences_db.py).
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Google Finance (nombres de la pestaña "Finanzas" en español)
# ---------------------------------------------------------------------------
GOOGLE_ITEMS: dict[str, list[str]] = {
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

# ---------------------------------------------------------------------------
# Yahoo Finance (nombres de yfinance)
# ---------------------------------------------------------------------------
YAHOO_ITEMS: dict[str, list[str]] = {
    'balance': [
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
    ],
    'income': [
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
    ],
    'cashflow': [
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
    ],
}


# Palabras clave para filtrar datos de Yahoo importados cuyos nombres no
# coinciden exactamente con las listas anteriores
YAHOO_FALLBACK_KEYWORDS: dict[str, list[str]] = {
    'balance':  ['asset', 'liability', 'equity', 'debt', 'cash', 'inventory',
                 'receivable', 'payable', 'stock', 'retained', 'capital'],
    'income':   ['revenue', 'income', 'expense', 'profit', 'ebit', 'ebitda',
                 'eps', 'tax', 'operating', 'cost', 'gross'],
    'cashflow': ['cash', 'flow', 'depreciation', 'amortization', 'change',
                 'investment', 'financing', 'operating', 'dividend', 'issuance'],
}

# ---------------------------------------------------------------------------
# Macrotrends
# ---------------------------------------------------------------------------
MACROTRENDS_ITEMS: dict[str, list[str]] = {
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

# ---------------------------------------------------------------------------
# Equivalencias por defecto: (tipo, campo Google Finance, campo Yahoo Finance, campo Macrotrends)
# ---------------------------------------------------------------------------
DEFAULT_EQUIVALENCES: list[tuple[str, str, str, str]] = [
    ('income',   'Ingresos',                             'Operating Revenue',                                 'Revenue'),
    ('income',   'EBITDA',                               'Normalized EBITDA',                                 'EBITDA'),
    ('balance',  'Efectivo e inversiones a corto plazo', 'Cash Cash Equivalents And Short Term Investments',  'Cash On Hand'),
    ('balance',  'Patrimonio total',                     'Stockholders Equity',                               'Share Holder Equity'),
    ('cashflow', 'Ingresos netos',                       'Net Income From Continuing Operations',             'Net Income/Loss'),
    ('cashflow', 'Flujo de efectivo de operaciones',     'Operating Cash Flow',                               'Cash Flow From Operating Activities'),
]