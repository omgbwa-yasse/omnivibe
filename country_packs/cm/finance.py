"""Cameroon finance data: SYSCOHADA revised chart (main accounts), journals, VAT (CGI).

Source: Acte uniforme OHADA relatif au droit comptable et à l'information financière (AUDCIF, 2017) and
SYSCOHADA revised chart; Code général des impôts du Cameroun. The chart below holds the principal accounts
(classes 1–8); sub-accounts are added by the entity. Tax rates are dated: check the finance law in force
before production and add a new dated rate rather than editing an old one.
"""
FRAMEWORK = "syscohada_revised"
CURRENCY = "XAF"

# (code, name, kind, nature, parent)
# kind: asset, liability, equity, income, expense, off_balance
# nature: receivable, payable, bank, cash, tax, transfer, other
ACCOUNTS = [
    ("1", "Comptes de ressources durables", "equity", "other", ""),
    ("10", "Capital", "equity", "other", "1"),
    ("101", "Capital social", "equity", "other", "10"),
    ("11", "Réserves", "equity", "other", "1"),
    ("111", "Réserve légale", "equity", "other", "11"),
    ("12", "Report à nouveau", "equity", "other", "1"),
    ("121", "Report à nouveau créditeur", "equity", "other", "12"),
    ("129", "Report à nouveau débiteur", "equity", "other", "12"),
    ("13", "Résultat net de l'exercice", "equity", "other", "1"),
    ("131", "Résultat net : bénéfice", "equity", "other", "13"),
    ("139", "Résultat net : perte", "equity", "other", "13"),
    ("16", "Emprunts et dettes assimilées", "liability", "other", "1"),
    ("162", "Emprunts et dettes auprès des établissements de crédit", "liability", "other", "16"),
    ("2", "Comptes d'actif immobilisé", "asset", "other", ""),
    ("21", "Immobilisations incorporelles", "asset", "other", "2"),
    ("22", "Terrains", "asset", "other", "2"),
    ("23", "Bâtiments, installations techniques et agencements", "asset", "other", "2"),
    ("24", "Matériel, mobilier et actifs biologiques", "asset", "other", "2"),
    ("244", "Matériel et mobilier de bureau", "asset", "other", "24"),
    ("245", "Matériel de transport", "asset", "other", "24"),
    ("28", "Amortissements", "asset", "other", "2"),
    ("3", "Comptes de stocks", "asset", "other", ""),
    ("31", "Marchandises", "asset", "other", "3"),
    ("32", "Matières premières et fournitures liées", "asset", "other", "3"),
    ("4", "Comptes de tiers", "liability", "other", ""),
    ("40", "Fournisseurs et comptes rattachés", "liability", "other", "4"),
    ("401", "Fournisseurs, dettes en compte", "liability", "payable", "40"),
    ("41", "Clients et comptes rattachés", "asset", "other", "4"),
    ("411", "Clients", "asset", "receivable", "41"),
    ("42", "Personnel", "liability", "other", "4"),
    ("421", "Personnel, avances et acomptes", "liability", "other", "42"),
    ("422", "Personnel, rémunérations dues", "liability", "payable", "42"),
    ("43", "Organismes sociaux", "liability", "other", "4"),
    ("431", "Sécurité sociale", "liability", "payable", "43"),
    ("44", "État et collectivités publiques", "liability", "other", "4"),
    ("441", "État, impôt sur les bénéfices", "liability", "tax", "44"),
    ("443", "État, TVA facturée", "liability", "tax", "44"),
    ("4431", "TVA facturée sur ventes", "liability", "tax", "443"),
    ("4432", "TVA facturée sur prestations de services", "liability", "tax", "443"),
    ("445", "État, TVA récupérable", "asset", "tax", "44"),
    ("4451", "TVA récupérable sur immobilisations", "asset", "tax", "445"),
    ("4452", "TVA récupérable sur achats", "asset", "tax", "445"),
    ("4453", "TVA récupérable sur transport", "asset", "tax", "445"),
    ("4454", "TVA récupérable sur services extérieurs", "asset", "tax", "445"),
    ("444", "État, TVA due ou crédit de TVA", "liability", "tax", "44"),
    ("447", "État, impôts retenus à la source", "liability", "tax", "44"),
    ("47", "Débiteurs et créditeurs divers", "liability", "other", "4"),
    ("471", "Comptes d'attente", "liability", "other", "47"),
    ("478", "Écarts de conversion, actif", "asset", "other", "47"),
    ("479", "Écarts de conversion, passif", "liability", "other", "47"),
    ("5", "Comptes de trésorerie", "asset", "other", ""),
    ("52", "Banques", "asset", "other", "5"),
    ("521", "Banques locales", "asset", "bank", "52"),
    ("55", "Instruments de monnaie électronique", "asset", "other", "5"),
    ("552", "Monnaie électronique, téléphone portable", "asset", "bank", "55"),
    ("57", "Caisse", "asset", "other", "5"),
    ("571", "Caisse siège social", "asset", "cash", "57"),
    ("58", "Régies d'avances, accréditifs et virements internes", "asset", "other", "5"),
    ("585", "Virements de fonds", "asset", "transfer", "58"),
    ("6", "Comptes de charges des activités ordinaires", "expense", "other", ""),
    ("60", "Achats et variations de stocks", "expense", "other", "6"),
    ("601", "Achats de marchandises", "expense", "other", "60"),
    ("603", "Variations des stocks de biens achetés", "expense", "other", "60"),
    ("6031", "Variations des stocks de marchandises", "expense", "other", "603"),
    ("604", "Achats stockés de matières et fournitures consommables", "expense", "other", "60"),
    ("605", "Autres achats", "expense", "other", "60"),
    ("61", "Transports", "expense", "other", "6"),
    ("62", "Services extérieurs A", "expense", "other", "6"),
    ("622", "Locations et charges locatives", "expense", "other", "62"),
    ("63", "Services extérieurs B", "expense", "other", "6"),
    ("631", "Frais bancaires", "expense", "other", "63"),
    ("64", "Impôts et taxes", "expense", "other", "6"),
    ("641", "Impôts et taxes directs", "expense", "other", "64"),
    ("66", "Charges de personnel", "expense", "other", "6"),
    ("661", "Rémunérations directes versées au personnel national", "expense", "other", "66"),
    ("664", "Charges sociales", "expense", "other", "66"),
    ("668", "Autres charges sociales", "expense", "other", "66"),
    ("67", "Frais financiers et charges assimilées", "expense", "other", "6"),
    ("676", "Pertes de change financières", "expense", "other", "67"),
    ("68", "Dotations aux amortissements", "expense", "other", "6"),
    ("7", "Comptes de produits des activités ordinaires", "income", "other", ""),
    ("70", "Ventes", "income", "other", "7"),
    ("701", "Ventes de marchandises", "income", "other", "70"),
    ("706", "Services vendus", "income", "other", "70"),
    ("707", "Produits accessoires", "income", "other", "70"),
    ("75", "Autres produits", "income", "other", "7"),
    ("77", "Revenus financiers et produits assimilés", "income", "other", "7"),
    ("776", "Gains de change financiers", "income", "other", "77"),
    ("8", "Comptes des autres charges et des autres produits", "expense", "other", ""),
    ("81", "Valeurs comptables des cessions d'immobilisations", "expense", "other", "8"),
    ("82", "Produits des cessions d'immobilisations", "income", "other", "8"),
    ("89", "Impôts sur le résultat", "expense", "other", "8"),
]

JOURNALS = [
    ("VT", "Ventes", "sale", "701"),
    ("AC", "Achats", "purchase", "601"),
    ("BQ", "Banque", "bank", "521"),
    ("CA", "Caisse", "cash", "571"),
    ("OD", "Opérations diverses", "general", ""),
    ("AN", "À-nouveaux", "opening", ""),
]

SETTINGS = {
    "accounting_sales_purchases": {"receivable": "411", "revenue_goods": "701", "revenue_services": "706",
                                   "vat_collected": "4431", "payable": "401", "purchases_goods": "601",
                                   "purchases_services": "605"},
    "accounting": {
        "closing.retained_earnings_credit": "121",
        "closing.retained_earnings_debit": "129",
        "closing.result_profit": "131",
        "closing.result_loss": "139",
        "fx.gain_account": "776",
        "fx.loss_account": "676",
        "suspense_account": "471",
        "statements.regime": "normal",
    },
    "tax_engine": {"rounding.method": "line"},
}

# Statement layout: each line sums the balance of the accounts whose code starts with one of `prefixes`
# (sign: +1 debit-positive for assets and expenses, -1 for liabilities, equity and income).
STATEMENTS = {
    "balance_sheet": [
        {"code": "AD", "label": "Immobilisations incorporelles", "side": "asset", "prefixes": ["21"], "sign": 1},
        {"code": "AI", "label": "Immobilisations corporelles", "side": "asset", "prefixes": ["22", "23", "24"],
         "sign": 1},
        {"code": "AZ", "label": "Amortissements", "side": "asset", "prefixes": ["28"], "sign": 1},
        {"code": "BB", "label": "Stocks et encours", "side": "asset", "prefixes": ["3"], "sign": 1},
        {"code": "BI", "label": "Clients", "side": "asset", "prefixes": ["41"], "sign": 1},
        {"code": "BJ", "label": "Autres créances", "side": "asset", "prefixes": ["445", "478"], "sign": 1},
        {"code": "BT", "label": "Trésorerie-actif", "side": "asset", "prefixes": ["5"], "sign": 1},
        {"code": "CA", "label": "Capital", "side": "liability", "prefixes": ["10"], "sign": -1},
        {"code": "CD", "label": "Réserves", "side": "liability", "prefixes": ["11"], "sign": -1},
        {"code": "CH", "label": "Report à nouveau", "side": "liability", "prefixes": ["12"], "sign": -1},
        {"code": "CJ", "label": "Résultat net de l'exercice", "side": "liability", "prefixes": ["13", "6", "7", "8"],
         "sign": -1},
        {"code": "DA", "label": "Emprunts et dettes financières", "side": "liability", "prefixes": ["16"], "sign": -1},
        {"code": "DJ", "label": "Fournisseurs d'exploitation", "side": "liability", "prefixes": ["40"], "sign": -1},
        {"code": "DK", "label": "Dettes fiscales et sociales", "side": "liability",
         "prefixes": ["42", "43", "441", "443", "444", "447"], "sign": -1},
        {"code": "DM", "label": "Autres dettes", "side": "liability", "prefixes": ["47"], "sign": -1},
    ],
    "income_statement": [
        {"code": "TA", "label": "Ventes de marchandises", "side": "income", "prefixes": ["701"], "sign": -1},
        {"code": "RA", "label": "Achats de marchandises", "side": "expense", "prefixes": ["601"], "sign": 1},
        {"code": "TC", "label": "Travaux, services vendus et produits accessoires", "side": "income",
         "prefixes": ["706", "707"], "sign": -1},
        {"code": "RC", "label": "Autres achats", "side": "expense", "prefixes": ["604", "605"], "sign": 1},
        {"code": "RE", "label": "Transports", "side": "expense", "prefixes": ["61"], "sign": 1},
        {"code": "RF", "label": "Services extérieurs", "side": "expense", "prefixes": ["62", "63"], "sign": 1},
        {"code": "RG", "label": "Impôts et taxes", "side": "expense", "prefixes": ["64"], "sign": 1},
        {"code": "RK", "label": "Charges de personnel", "side": "expense", "prefixes": ["66"], "sign": 1},
        {"code": "RL", "label": "Dotations aux amortissements", "side": "expense", "prefixes": ["68"], "sign": 1},
        {"code": "TK", "label": "Revenus financiers", "side": "income", "prefixes": ["77"], "sign": -1},
        {"code": "RM", "label": "Frais financiers", "side": "expense", "prefixes": ["67"], "sign": 1},
        {"code": "HO", "label": "Hors activités ordinaires", "side": "expense", "prefixes": ["81", "82"], "sign": 1},
        {"code": "RS", "label": "Impôts sur le résultat", "side": "expense", "prefixes": ["89"], "sign": 1},
    ],
}

# Taxes: rates are dated (valid_from, valid_until or None). "cascade": the base of the next tax includes it.
TAXES = [
    {"code": "tva", "name": "TVA (taux principal)", "kind": "percent", "scope": "both",
     "account_sale": "4431", "account_purchase": "4452", "report_tag": "VAT",
     "rates": [("17.5", "2000-01-01", None)], "cascade": True},
    {"code": "cac", "name": "Centimes additionnels communaux sur TVA", "kind": "percent_of_tax", "scope": "both",
     "account_sale": "4431", "account_purchase": "4452", "report_tag": "VAT_CAC",
     "rates": [("10", "2000-01-01", None)], "cascade": False},
    {"code": "tva0", "name": "Exonéré de TVA", "kind": "percent", "scope": "both",
     "account_sale": "", "account_purchase": "", "report_tag": "VAT_EXEMPT",
     "rates": [("0", "2000-01-01", None)], "cascade": False},
]
TAX_GROUPS = [
    {"code": "tva_19_25", "name": "TVA 19,25 % (17,5 % + CAC 10 %)", "taxes": ["tva", "cac"]},
    {"code": "exempt", "name": "Exonéré", "taxes": ["tva0"]},
]
TAX_REGIMES = [("standard", "Assujetti"), ("exempt", "Exonéré"), ("export", "Exportation")]
TAX_MAPPINGS = [("exempt", "tva", "tva0"), ("exempt", "cac", ""), ("export", "tva", "tva0"), ("export", "cac", "")]

DENOMINATIONS = {"XAF": ["10000", "5000", "2000", "1000", "500", "100", "50", "25", "10", "5", "2", "1"]}

# Treasury categories → counterpart account used by the treasury ↔ accounting link add-on.
TREASURY_CATEGORIES = {"sales": "411", "suppliers": "401", "salaries": "422", "taxes": "444", "bank_fees": "631",
                       "transfer": "585", "cash_difference": "471", "other": "471"}
