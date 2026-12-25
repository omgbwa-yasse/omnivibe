"""France finance data: Plan comptable général (main accounts), journals, VAT (CGI art. 278 and following).

Second pack proving that a country is data only. Rates are dated: check them before production.
"""
FRAMEWORK = "pcg"
CURRENCY = "EUR"

ACCOUNTS = [
    ("1", "Comptes de capitaux", "equity", "other", ""),
    ("101", "Capital", "equity", "other", "1"),
    ("106", "Réserves", "equity", "other", "1"),
    ("110", "Report à nouveau (solde créditeur)", "equity", "other", "1"),
    ("119", "Report à nouveau (solde débiteur)", "equity", "other", "1"),
    ("120", "Résultat de l'exercice (bénéfice)", "equity", "other", "1"),
    ("129", "Résultat de l'exercice (perte)", "equity", "other", "1"),
    ("164", "Emprunts auprès des établissements de crédit", "liability", "other", "1"),
    ("2", "Comptes d'immobilisations", "asset", "other", ""),
    ("205", "Concessions, brevets, logiciels", "asset", "other", "2"),
    ("2183", "Matériel de bureau et informatique", "asset", "other", "2"),
    ("28", "Amortissements des immobilisations", "asset", "other", "2"),
    ("3", "Comptes de stocks", "asset", "other", ""),
    ("37", "Stocks de marchandises", "asset", "other", "3"),
    ("4", "Comptes de tiers", "liability", "other", ""),
    ("401", "Fournisseurs", "liability", "payable", "4"),
    ("411", "Clients", "asset", "receivable", "4"),
    ("421", "Personnel, rémunérations dues", "liability", "payable", "4"),
    ("431", "Sécurité sociale", "liability", "payable", "4"),
    ("4455", "TVA à décaisser", "liability", "tax", "4"),
    ("44566", "TVA déductible sur autres biens et services", "asset", "tax", "4"),
    ("44571", "TVA collectée", "liability", "tax", "4"),
    ("471", "Compte d'attente", "liability", "other", "4"),
    ("476", "Différences de conversion, actif", "asset", "other", "4"),
    ("477", "Différences de conversion, passif", "liability", "other", "4"),
    ("5", "Comptes financiers", "asset", "other", ""),
    ("512", "Banques", "asset", "bank", "5"),
    ("530", "Caisse", "asset", "cash", "5"),
    ("580", "Virements internes", "asset", "transfer", "5"),
    ("6", "Comptes de charges", "expense", "other", ""),
    ("607", "Achats de marchandises", "expense", "other", "6"),
    ("606", "Achats non stockés", "expense", "other", "6"),
    ("613", "Locations", "expense", "other", "6"),
    ("627", "Services bancaires", "expense", "other", "6"),
    ("635", "Autres impôts et taxes", "expense", "other", "6"),
    ("641", "Rémunérations du personnel", "expense", "other", "6"),
    ("666", "Pertes de change", "expense", "other", "6"),
    ("681", "Dotations aux amortissements", "expense", "other", "6"),
    ("695", "Impôts sur les bénéfices", "expense", "other", "6"),
    ("7", "Comptes de produits", "income", "other", ""),
    ("706", "Prestations de services", "income", "other", "7"),
    ("707", "Ventes de marchandises", "income", "other", "7"),
    ("766", "Gains de change", "income", "other", "7"),
]

JOURNALS = [
    ("VE", "Ventes", "sale", "707"),
    ("HA", "Achats", "purchase", "607"),
    ("BQ", "Banque", "bank", "512"),
    ("CA", "Caisse", "cash", "530"),
    ("OD", "Opérations diverses", "general", ""),
    ("AN", "À-nouveaux", "opening", ""),
]

SETTINGS = {
    "accounting_sales_purchases": {"receivable": "411", "revenue_goods": "707", "revenue_services": "706",
                                   "vat_collected": "44571", "payable": "401", "purchases_goods": "607",
                                   "purchases_services": "606"},
    "accounting": {
        "closing.retained_earnings_credit": "110",
        "closing.retained_earnings_debit": "119",
        "closing.result_profit": "120",
        "closing.result_loss": "129",
        "fx.gain_account": "766",
        "fx.loss_account": "666",
        "suspense_account": "471",
        "statements.regime": "normal",
    },
    "tax_engine": {"rounding.method": "line"},
}

STATEMENTS = {
    "balance_sheet": [
        {"code": "AA", "label": "Immobilisations", "side": "asset", "prefixes": ["20", "21", "28"], "sign": 1},
        {"code": "BL", "label": "Stocks", "side": "asset", "prefixes": ["3"], "sign": 1},
        {"code": "BX", "label": "Créances clients", "side": "asset", "prefixes": ["411"], "sign": 1},
        {"code": "BZ", "label": "Autres créances", "side": "asset", "prefixes": ["44566", "476"], "sign": 1},
        {"code": "CF", "label": "Disponibilités", "side": "asset", "prefixes": ["5"], "sign": 1},
        {"code": "DA", "label": "Capital", "side": "liability", "prefixes": ["101"], "sign": -1},
        {"code": "DD", "label": "Réserves", "side": "liability", "prefixes": ["106"], "sign": -1},
        {"code": "DH", "label": "Report à nouveau", "side": "liability", "prefixes": ["11"], "sign": -1},
        {"code": "DI", "label": "Résultat de l'exercice", "side": "liability", "prefixes": ["12", "6", "7"],
         "sign": -1},
        {"code": "DU", "label": "Emprunts", "side": "liability", "prefixes": ["164"], "sign": -1},
        {"code": "DX", "label": "Dettes fournisseurs", "side": "liability", "prefixes": ["401"], "sign": -1},
        {"code": "DY", "label": "Dettes fiscales et sociales", "side": "liability",
         "prefixes": ["421", "431", "4455", "44571"], "sign": -1},
        {"code": "EA", "label": "Autres dettes", "side": "liability", "prefixes": ["471", "477"], "sign": -1},
    ],
    "income_statement": [
        {"code": "FA", "label": "Ventes de marchandises", "side": "income", "prefixes": ["707"], "sign": -1},
        {"code": "FD", "label": "Prestations de services", "side": "income", "prefixes": ["706"], "sign": -1},
        {"code": "FS", "label": "Achats de marchandises", "side": "expense", "prefixes": ["607"], "sign": 1},
        {"code": "FW", "label": "Autres achats et charges externes", "side": "expense",
         "prefixes": ["606", "613", "627"], "sign": 1},
        {"code": "FX", "label": "Impôts et taxes", "side": "expense", "prefixes": ["635"], "sign": 1},
        {"code": "FY", "label": "Salaires", "side": "expense", "prefixes": ["641"], "sign": 1},
        {"code": "GA", "label": "Dotations aux amortissements", "side": "expense", "prefixes": ["681"], "sign": 1},
        {"code": "GJ", "label": "Produits financiers", "side": "income", "prefixes": ["766"], "sign": -1},
        {"code": "GU", "label": "Charges financières", "side": "expense", "prefixes": ["666"], "sign": 1},
        {"code": "HK", "label": "Impôts sur les bénéfices", "side": "expense", "prefixes": ["695"], "sign": 1},
    ],
}

TAXES = [
    {"code": "tva20", "name": "TVA 20 %", "kind": "percent", "scope": "both", "account_sale": "44571",
     "account_purchase": "44566", "report_tag": "VAT_20", "rates": [("20", "2014-01-01", None)], "cascade": False},
    {"code": "tva10", "name": "TVA 10 %", "kind": "percent", "scope": "both", "account_sale": "44571",
     "account_purchase": "44566", "report_tag": "VAT_10", "rates": [("10", "2014-01-01", None)], "cascade": False},
    {"code": "tva55", "name": "TVA 5,5 %", "kind": "percent", "scope": "both", "account_sale": "44571",
     "account_purchase": "44566", "report_tag": "VAT_5_5", "rates": [("5.5", "2014-01-01", None)],
     "cascade": False},
    {"code": "tva21", "name": "TVA 2,1 %", "kind": "percent", "scope": "both", "account_sale": "44571",
     "account_purchase": "44566", "report_tag": "VAT_2_1", "rates": [("2.1", "2014-01-01", None)],
     "cascade": False},
    {"code": "tva0", "name": "Exonéré / autoliquidation", "kind": "percent", "scope": "both", "account_sale": "",
     "account_purchase": "", "report_tag": "VAT_EXEMPT", "rates": [("0", "2014-01-01", None)], "cascade": False},
]
TAX_GROUPS = [
    {"code": "tva20", "name": "TVA 20 %", "taxes": ["tva20"]},
    {"code": "tva10", "name": "TVA 10 %", "taxes": ["tva10"]},
    {"code": "tva55", "name": "TVA 5,5 %", "taxes": ["tva55"]},
    {"code": "tva21", "name": "TVA 2,1 %", "taxes": ["tva21"]},
]
TAX_REGIMES = [("standard", "Assujetti"), ("intra_eu", "Intracommunautaire"), ("export", "Exportation")]
TAX_MAPPINGS = [("intra_eu", t, "tva0") for t in ("tva20", "tva10", "tva55", "tva21")] + \
               [("export", t, "tva0") for t in ("tva20", "tva10", "tva55", "tva21")]

DENOMINATIONS = {"EUR": ["500", "200", "100", "50", "20", "10", "5", "2", "1", "0.50", "0.20", "0.10", "0.05",
                         "0.02", "0.01"]}

TREASURY_CATEGORIES = {"sales": "411", "suppliers": "401", "salaries": "421", "taxes": "4455", "bank_fees": "627",
                       "transfer": "580", "cash_difference": "471", "other": "471"}
