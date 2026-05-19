"""
SENECA STRATEGY CATALOG v21.0 — TOTAL ARSENAL (45+ Strategie)
=============================================================
Tutte le strategie del progetto Seneca unificate in un unico catalogo.
Ogni strategia ha le 'legs' definite come tuple:
    (SIDE, TYPE, STRIKE_MULT, QTY, DTE_OVERRIDE)
    - SIDE:         "BUY" o "SELL"
    - TYPE:         "CALL" o "PUT"
    - STRIKE_MULT:  Moltiplicatore dello spot (1.0 = ATM, 0.95 = 5% OTM put, 1.05 = 5% OTM call)
    - QTY:          Numero di contratti (default 1)
    - DTE_OVERRIDE: Se la gamba ha una scadenza diversa (es. LEAPS a 365gg)

Fonti: seneca_strategy_library.json, STRATEGIE.md, predator_v2.py, seneca_strategy_catalog.py (v20.5)
"""

STRATEGY_CATALOG = {

    # ═══════════════════════════════════════════
    # 🚀 AGGRESSIVE PREDATOR (BULL)
    # ═══════════════════════════════════════════

    "Long Call (Sniper)": {
        "legs": [("BUY", "CALL", 1.0, 1)],
        "bias": "RIALZISTA PURO",
        "category": "DIRECTIONAL",
        "description": "Aggressione diretta sul rialzo. Rischio limitato al premio.",
        "ideal_env": {"iv": "Low", "trend": "Strong Bullish"},
        "greek_dominant": "+Delta, +Gamma, +Vega"
    },
    "Long Call OTM (Lottery)": {
        "legs": [("BUY", "CALL", 1.10, 1)],
        "bias": "RIALZISTA ESPLOSIVO",
        "category": "DIRECTIONAL",
        "description": "Scommessa speculativa su un rialzo violento. Costo basso, rischio assoluto.",
        "ideal_env": {"iv": "Very Low", "trend": "Breakout Imminente"},
        "greek_dominant": "+Gamma, +Vega"
    },
    "Bull Call Spread (Sniper)": {
        "legs": [("BUY", "CALL", 1.0, 1), ("SELL", "CALL", 1.08, 1)],
        "bias": "RIALZISTA MODERATO",
        "category": "VERTICAL",
        "description": "Cattura l'8% di movimento con rischio limitato. Immune all'IV Crush.",
        "ideal_env": {"iv": "Any", "trend": "Bullish"},
        "greek_dominant": "+Delta, -Vega parziale"
    },
    "Bull Call Spread Largo": {
        "legs": [("BUY", "CALL", 0.98, 1), ("SELL", "CALL", 1.12, 1)],
        "bias": "RIALZISTA CON LEVA",
        "category": "VERTICAL",
        "description": "Ampiezza 14%: più costoso ma cattura movimenti maggiori.",
        "ideal_env": {"iv": "Low", "trend": "Bullish Forte"},
        "greek_dominant": "+Delta, +Gamma"
    },
    "Bull Put Spread (Income)": {
        "legs": [("SELL", "PUT", 0.97, 1), ("BUY", "PUT", 0.90, 1)],
        "bias": "RIALZISTA / NEUTRO",
        "category": "VERTICAL",
        "description": "Incasso a credito. Se il titolo non scende oltre il 3%, guadagno pieno.",
        "ideal_env": {"iv": "High", "trend": "Neutral/Bullish"},
        "greek_dominant": "+Theta, -Vega"
    },
    "Zebra Spread (Zero Extrinsic)": {
        "legs": [("BUY", "CALL", 0.95, 2), ("SELL", "CALL", 1.0, 1)],
        "bias": "RIALZISTA PURO",
        "category": "SYNTHETIC",
        "description": "Sostituto dell'azione: Delta ~1.0, Theta ~0. Se sale, guadagni come azionista.",
        "ideal_env": {"iv": "Low", "trend": "Bullish"},
        "greek_dominant": "+Delta, 0 Theta"
    },
    "Zebra 1:3 (Call Ratio)": {
        "legs": [("SELL", "CALL", 1.0, 1), ("BUY", "CALL", 1.05, 3)],
        "bias": "RIALZISTA ESPLOSIVO",
        "category": "SYNTHETIC",
        "description": "Leva 3x con protezione dal tempo se il titolo esplode.",
        "ideal_env": {"iv": "Low", "trend": "Explosive Bullish"},
        "greek_dominant": "+Gamma, +Vega"
    },
    "Synthetic Long Sovereign": {
        "legs": [("BUY", "CALL", 1.0, 1), ("SELL", "PUT", 1.0, 1)],
        "bias": "RIALZISTA PURO",
        "category": "SYNTHETIC",
        "description": "Replica l'azione con zero capitale. Delta 1.0. Margine ridotto.",
        "ideal_env": {"iv": "Neutral", "trend": "Sovereign Bullish"},
        "greek_dominant": "+Delta 1.0"
    },
    "Mastro Predator (The Ultimate)": {
        "legs": [("BUY", "CALL", 1.0, 1), ("SELL", "PUT", 1.0, 1), ("BUY", "PUT", 0.90, 1)],
        "bias": "AGGRESSIONE CONVESSA",
        "category": "SYNTHETIC",
        "description": "Synthetic Long protetto da una Put OTM. Il predatore alfa.",
        "ideal_env": {"iv": "Neutral", "trend": "Bullish + Protection"},
        "greek_dominant": "+Delta, Protected Downside"
    },
    "Split-Strike Synthetic": {
        "legs": [("BUY", "CALL", 1.05, 1), ("SELL", "PUT", 0.95, 1)],
        "bias": "RIALZISTA FINANZIATO",
        "category": "SYNTHETIC",
        "description": "La vendita della Put paga la Call. Esposizione a rischio quasi zero.",
        "ideal_env": {"iv": "Neutral", "trend": "Bullish"},
        "greek_dominant": "+Delta, Margin Optimized"
    },
    "Risk Reversal (Collar Aggressivo)": {
        "legs": [("BUY", "CALL", 1.05, 1), ("SELL", "PUT", 0.95, 1)],
        "bias": "RIALZISTA CONVEX",
        "category": "SYNTHETIC",
        "description": "Scommessa direzionale finanziata. Simile a Split-Strike ma con strike più larghi.",
        "ideal_env": {"iv": "Normal", "trend": "Bullish"},
        "greek_dominant": "+Delta, +Gamma"
    },

    # ═══════════════════════════════════════════
    # 🛡️ CONVEX SHIELD (BEAR)
    # ═══════════════════════════════════════════

    "Long Put (Death Put)": {
        "legs": [("BUY", "PUT", 1.0, 1)],
        "bias": "RIBASSISTA PURO",
        "category": "DIRECTIONAL",
        "description": "Scommessa diretta sul ribasso. Rischio limitato al premio.",
        "ideal_env": {"iv": "Low", "trend": "Bearish"},
        "greek_dominant": "-Delta, +Gamma, +Vega"
    },
    "Bear Put Spread": {
        "legs": [("BUY", "PUT", 1.0, 1), ("SELL", "PUT", 0.92, 1)],
        "bias": "RIBASSISTA MODERATO",
        "category": "VERTICAL",
        "description": "Cattura un ribasso del 8% con rischio limitato.",
        "ideal_env": {"iv": "Any", "trend": "Bearish"},
        "greek_dominant": "-Delta"
    },
    "Bear Call Spread (Credit)": {
        "legs": [("SELL", "CALL", 1.03, 1), ("BUY", "CALL", 1.10, 1)],
        "bias": "RIBASSISTA / NEUTRO",
        "category": "VERTICAL",
        "description": "Incasso a credito se il titolo resta sotto il 3% di rialzo.",
        "ideal_env": {"iv": "High", "trend": "Neutral/Bearish"},
        "greek_dominant": "+Theta, -Vega"
    },
    "Put Backspread 1:2 (Convex)": {
        "legs": [("SELL", "PUT", 1.0, 1), ("BUY", "PUT", 0.95, 2)],
        "bias": "RIBASSISTA ESPLOSIVO",
        "category": "RATIO",
        "description": "Convessità pura: guadagno esponenziale se il titolo crolla.",
        "ideal_env": {"iv": "Low", "trend": "Panic/Crash"},
        "greek_dominant": "+Gamma, +Vega"
    },
    "Synthetic Protective Put": {
        "legs": [("BUY", "PUT", 0.95, 1)],
        "bias": "COPERTURA",
        "category": "HEDGE",
        "description": "Ghost Hedge: protegge il portafoglio senza vendere le azioni.",
        "ideal_env": {"iv": "Low", "trend": "Uncertainty"},
        "greek_dominant": "-Delta, +Vega"
    },

    # ═══════════════════════════════════════════
    # 🦎 INCOME GIANTS (NEUTRAL)
    # ═══════════════════════════════════════════

    "Iron Condor (Sovereign)": {
        "legs": [("SELL", "PUT", 0.93, 1), ("BUY", "PUT", 0.88, 1),
                 ("SELL", "CALL", 1.07, 1), ("BUY", "CALL", 1.12, 1)],
        "bias": "NEUTRO / STABILE",
        "category": "INCOME",
        "description": "Cattura l'immobilità. Massima probabilità di successo.",
        "ideal_env": {"iv": "High", "trend": "Neutral"},
        "greek_dominant": "+Theta, -Gamma, -Vega"
    },
    "Iron Condor Stretto": {
        "legs": [("SELL", "PUT", 0.97, 1), ("BUY", "PUT", 0.93, 1),
                 ("SELL", "CALL", 1.03, 1), ("BUY", "CALL", 1.07, 1)],
        "bias": "NEUTRO AGGRESSIVO",
        "category": "INCOME",
        "description": "Iron Condor con ali strette: più credito ma più rischio.",
        "ideal_env": {"iv": "Very High", "trend": "Pinned"},
        "greek_dominant": "+Theta, -Gamma"
    },
    "Iron Butterfly": {
        "legs": [("SELL", "PUT", 1.0, 1), ("BUY", "PUT", 0.92, 1),
                 ("SELL", "CALL", 1.0, 1), ("BUY", "CALL", 1.08, 1)],
        "bias": "NEUTRO PRECISO",
        "category": "INCOME",
        "description": "Massimo credito se il prezzo chiude esattamente allo strike ATM.",
        "ideal_env": {"iv": "High", "trend": "Pinned ATM"},
        "greek_dominant": "+Theta max"
    },
    "Jade Lizard (No Upside Risk)": {
        "legs": [("SELL", "PUT", 0.95, 1), ("SELL", "CALL", 1.05, 1), ("BUY", "CALL", 1.10, 1)],
        "bias": "NEUTRO / RIALZISTA",
        "category": "INCOME",
        "description": "Zero rischio al rialzo se il credito > ampiezza Bear Call.",
        "ideal_env": {"iv": "High", "trend": "Neutral/Bullish"},
        "greek_dominant": "+Theta, -Vega"
    },
    "Cash Secured Put": {
        "legs": [("SELL", "PUT", 0.95, 1)],
        "bias": "RIALZISTA / ACCUMULO",
        "category": "INCOME",
        "description": "Acquisti il titolo a sconto se scende, incassi il premio se resta sopra.",
        "ideal_env": {"iv": "High", "trend": "Neutral/Bullish"},
        "greek_dominant": "+Theta, -Delta"
    },
    "Covered Call (Rentier)": {
        "legs": [("SELL", "CALL", 1.05, 1)],
        "bias": "RIALZISTA MODERATO",
        "category": "INCOME",
        "description": "Genera rendita mensile sulle azioni in portafoglio. Cede l'upside.",
        "ideal_env": {"iv": "High", "trend": "Neutral/Mild Bullish"},
        "greek_dominant": "+Theta"
    },

    # ═══════════════════════════════════════════
    # 🦋 BUTTERFLY & CONDOR (PRECISION)
    # ═══════════════════════════════════════════

    "Butterfly Call (Standard)": {
        "legs": [("BUY", "CALL", 0.97, 1), ("SELL", "CALL", 1.0, 2), ("BUY", "CALL", 1.03, 1)],
        "bias": "NEUTRO PRECISO",
        "category": "BUTTERFLY",
        "description": "Massimo profitto se il prezzo chiude esattamente ATM. Costo minimo.",
        "ideal_env": {"iv": "High", "trend": "Range-bound"},
        "greek_dominant": "+Theta, 0 Vega"
    },
    "Broken Wing Butterfly (BWB)": {
        "legs": [("BUY", "CALL", 0.97, 1), ("SELL", "CALL", 1.0, 2), ("BUY", "CALL", 1.06, 1)],
        "bias": "NEUTRO CON BIAS RIALZISTA",
        "category": "BUTTERFLY",
        "description": "Butterfly asimmetrica: credito netto. Nessun rischio al ribasso.",
        "ideal_env": {"iv": "High", "trend": "Neutral/Mild Bullish"},
        "greek_dominant": "+Theta, Asymmetric"
    },
    "Skip-Strike Butterfly": {
        "legs": [("BUY", "CALL", 1.0, 1), ("SELL", "CALL", 1.05, 2), ("BUY", "CALL", 1.15, 1)],
        "bias": "RIALZISTA PRECISO",
        "category": "BUTTERFLY",
        "description": "Butterfly spostata: cattura un target di prezzo specifico sopra il mercato.",
        "ideal_env": {"iv": "Moderate", "trend": "Targeted Bullish"},
        "greek_dominant": "+Theta, +Delta"
    },
    "Christmas Tree Call": {
        "legs": [("BUY", "CALL", 1.0, 1), ("SELL", "CALL", 1.05, 1), ("SELL", "CALL", 1.10, 1)],
        "bias": "RIALZISTA CON TETTO",
        "category": "BUTTERFLY",
        "description": "Simile a un Ratio Spread con protezione. Rischio sopra il secondo short.",
        "ideal_env": {"iv": "High", "trend": "Mild Bullish"},
        "greek_dominant": "+Theta, -Vega"
    },

    # ═══════════════════════════════════════════
    # 📅 CALENDAR & DIAGONAL (TIME ARBITRAGE)
    # ═══════════════════════════════════════════

    "PMCC (Poor Man Covered Call)": {
        "legs": [("BUY", "CALL", 0.90, 1, 365), ("SELL", "CALL", 1.10, 1, 30)],
        "bias": "RIALZISTA ACCUMULO",
        "category": "DIAGONAL",
        "description": "Call LEAPS come collaterale, vendi settimanali/mensili per rendita.",
        "ideal_env": {"iv": "Neutral", "trend": "Steady Bullish"},
        "greek_dominant": "+Theta (short leg), +Delta (LEAPS)"
    },
    "Diagonal Predator": {
        "legs": [("BUY", "CALL", 0.95, 1, 180), ("SELL", "CALL", 1.05, 1, 30)],
        "bias": "RIALZISTA INCOME",
        "category": "DIAGONAL",
        "description": "Arbitraggio temporale: porta il costo della posizione a zero nel tempo.",
        "ideal_env": {"iv": "Low", "trend": "Steady Bullish"},
        "greek_dominant": "Time Arbitrage"
    },
    "Calendar Spread Call": {
        "legs": [("SELL", "CALL", 1.0, 1, 30), ("BUY", "CALL", 1.0, 1, 60)],
        "bias": "NEUTRO",
        "category": "CALENDAR",
        "description": "Scommessa sull'accelerazione del Theta della gamba corta.",
        "ideal_env": {"iv": "Low/Rising", "trend": "Neutral"},
        "greek_dominant": "+Theta, +Vega"
    },
    "Calendar Spread Put": {
        "legs": [("SELL", "PUT", 1.0, 1, 30), ("BUY", "PUT", 1.0, 1, 60)],
        "bias": "NEUTRO",
        "category": "CALENDAR",
        "description": "Stessa logica del Calendar Call ma con bias ribassista leggero.",
        "ideal_env": {"iv": "Low/Rising", "trend": "Neutral/Bearish"},
        "greek_dominant": "+Theta, +Vega"
    },
    "Double Calendar": {
        "legs": [("SELL", "PUT", 0.95, 1, 30), ("BUY", "PUT", 0.95, 1, 60),
                 ("SELL", "CALL", 1.05, 1, 30), ("BUY", "CALL", 1.05, 1, 60)],
        "bias": "NEUTRO ESTESO",
        "category": "CALENDAR",
        "description": "Due Calendar Spread: uno Call e uno Put. Broader profit zone.",
        "ideal_env": {"iv": "Low", "trend": "Range-bound"},
        "greek_dominant": "+Theta, +Vega"
    },

    # ═══════════════════════════════════════════
    # 🌪️ VOLATILITY PLAYS (STRADDLE/STRANGLE)
    # ═══════════════════════════════════════════

    "Long Straddle (Volatility Sniper)": {
        "legs": [("BUY", "CALL", 1.0, 1), ("BUY", "PUT", 1.0, 1)],
        "bias": "VOLATILITÀ PURA",
        "category": "VOLATILITY",
        "description": "Scommessa su un movimento violento in QUALSIASI direzione.",
        "ideal_env": {"iv": "Very Low", "trend": "Imminent Breakout"},
        "greek_dominant": "+Gamma, +Vega"
    },
    "Long Strangle (Event Trigger)": {
        "legs": [("BUY", "CALL", 1.05, 1), ("BUY", "PUT", 0.95, 1)],
        "bias": "VOLATILITÀ DIREZIONALE",
        "category": "VOLATILITY",
        "description": "Più economico dello Straddle. Richiede un movimento più grande.",
        "ideal_env": {"iv": "Very Low", "trend": "Pre-Event"},
        "greek_dominant": "+Gamma, +Vega"
    },
    "Short Straddle (Harvest)": {
        "legs": [("SELL", "CALL", 1.0, 1), ("SELL", "PUT", 1.0, 1)],
        "bias": "NEUTRO AGGRESSIVO",
        "category": "INCOME",
        "description": "Massimo incasso Theta. Rischio illimitato se il mercato si muove.",
        "ideal_env": {"iv": "Very High", "trend": "Pinned"},
        "greek_dominant": "+Theta max, -Gamma, -Vega"
    },
    "Short Strangle (Wide Harvest)": {
        "legs": [("SELL", "CALL", 1.07, 1), ("SELL", "PUT", 0.93, 1)],
        "bias": "NEUTRO DIFENSIVO",
        "category": "INCOME",
        "description": "Incasso Theta con margine più ampio. Rischio illimitato oltre le ali.",
        "ideal_env": {"iv": "High", "trend": "Neutral"},
        "greek_dominant": "+Theta, -Gamma"
    },
    "Synthetic Straddle (Gamma Sniper)": {
        "legs": [("BUY", "PUT", 1.0, 2)],
        "bias": "VOLATILITÀ (da coprire con Stock Long)",
        "category": "VOLATILITY",
        "description": "Long Stock + 2 Long Puts = Straddle Sintetica. Gamma pura.",
        "ideal_env": {"iv": "Low", "trend": "Imminent Shock"},
        "greek_dominant": "+Gamma, +Vega"
    },
    "Strap (Bull Volatility)": {
        "legs": [("BUY", "CALL", 1.0, 2), ("BUY", "PUT", 1.0, 1)],
        "bias": "VOLATILITÀ BULL BIAS",
        "category": "VOLATILITY",
        "description": "Straddle con il doppio delle Call: scommessa sulla volatilità con bias rialzista.",
        "ideal_env": {"iv": "Low", "trend": "Uncertain/Bullish"},
        "greek_dominant": "+Gamma, +Delta"
    },
    "Strip (Bear Volatility)": {
        "legs": [("BUY", "CALL", 1.0, 1), ("BUY", "PUT", 1.0, 2)],
        "bias": "VOLATILITÀ BEAR BIAS",
        "category": "VOLATILITY",
        "description": "Straddle con il doppio delle Put: scommessa sulla volatilità con bias ribassista.",
        "ideal_env": {"iv": "Low", "trend": "Uncertain/Bearish"},
        "greek_dominant": "+Gamma, -Delta"
    },
    "Gut Strangle": {
        "legs": [("BUY", "CALL", 0.95, 1), ("BUY", "PUT", 1.05, 1)],
        "bias": "VOLATILITÀ PURA (ITM)",
        "category": "VOLATILITY",
        "description": "Strangle con strike ITM: Delta alto, ma guadagno su qualsiasi movimento forte.",
        "ideal_env": {"iv": "Low", "trend": "Imminent Move"},
        "greek_dominant": "+Gamma, High Cost"
    },

    # ═══════════════════════════════════════════
    # ⚡ RATIO SPREADS (LEVERAGED)
    # ═══════════════════════════════════════════

    "Ratio Call Spread (The Trench)": {
        "legs": [("BUY", "CALL", 1.0, 1), ("SELL", "CALL", 1.07, 2)],
        "bias": "RIALZISTA MODERATO / INCOME",
        "category": "RATIO",
        "description": "Incassa se il titolo sale moderatamente. Rischio sopra il secondo short.",
        "ideal_env": {"iv": "High", "trend": "Mild Bullish"},
        "greek_dominant": "+Theta, -Gamma sopra K2"
    },
    "Ratio Put Spread": {
        "legs": [("BUY", "PUT", 1.0, 1), ("SELL", "PUT", 0.93, 2)],
        "bias": "RIBASSISTA MODERATO / INCOME",
        "category": "RATIO",
        "description": "Come il Ratio Call ma al ribasso. Rischio sotto il secondo short.",
        "ideal_env": {"iv": "High", "trend": "Mild Bearish"},
        "greek_dominant": "+Theta, -Gamma sotto K2"
    },
    "Call Backspread 1:2 (Convex Sniper)": {
        "legs": [("SELL", "CALL", 1.0, 1), ("BUY", "CALL", 1.05, 2)],
        "bias": "RIALZISTA ESPLOSIVO",
        "category": "RATIO",
        "description": "Convessità pura rialzista: guadagno esponenziale su esplosione del prezzo.",
        "ideal_env": {"iv": "Low/Rising", "trend": "Explosive Bullish"},
        "greek_dominant": "+Gamma, +Vega"
    },
    "Double Ratio Backspread": {
        "legs": [("SELL", "CALL", 1.0, 1), ("BUY", "CALL", 1.05, 2),
                 ("SELL", "PUT", 1.0, 1), ("BUY", "PUT", 0.95, 2)],
        "bias": "MOVIMENTO VIOLENTO",
        "category": "RATIO",
        "description": "Massima convessità su entrambi i lati. Il Predatore dei Cigni.",
        "ideal_env": {"iv": "Low", "trend": "Pre-Crash or Pre-Melt-Up"},
        "greek_dominant": "+Gamma max, +Vega max"
    },

    # ═══════════════════════════════════════════
    # 🦅 EXOTIC & ADVANCED
    # ═══════════════════════════════════════════

    "Seagull Spread (Call)": {
        "legs": [("BUY", "CALL", 1.03, 1), ("SELL", "CALL", 1.08, 1), ("SELL", "PUT", 0.95, 1)],
        "bias": "RIALZISTA FINANZIATO",
        "category": "EXOTIC",
        "description": "Bull Call Spread finanziato dalla vendita di una Put. Costo quasi zero.",
        "ideal_env": {"iv": "Moderate", "trend": "Bullish"},
        "greek_dominant": "+Delta, Financed"
    },
    "Collar (Protective)": {
        "legs": [("BUY", "PUT", 0.95, 1), ("SELL", "CALL", 1.05, 1)],
        "bias": "COPERTURA",
        "category": "HEDGE",
        "description": "Protegge il portafoglio: la Call venduta finanzia la Put. Cede upside.",
        "ideal_env": {"iv": "Neutral", "trend": "Defensive"},
        "greek_dominant": "Neutral Delta, Protected"
    },
    "Box Spread (Arbitrage)": {
        "legs": [("BUY", "CALL", 0.95, 1), ("SELL", "CALL", 1.05, 1),
                 ("BUY", "PUT", 1.05, 1), ("SELL", "PUT", 0.95, 1)],
        "bias": "ARBITRAGGIO PURO",
        "category": "EXOTIC",
        "description": "Combinazione che blocca un rendimento fisso. Utilizzato per arbitraggio di tasso.",
        "ideal_env": {"iv": "Any", "trend": "Any"},
        "greek_dominant": "0 Greeks (locked)"
    },
}


def get_strategy_full_catalog():
    """Restituisce il catalogo completo delle strategie."""
    return STRATEGY_CATALOG


def get_strategies_by_category(category):
    """Filtra strategie per categoria (DIRECTIONAL, VERTICAL, INCOME, VOLATILITY, ecc.)."""
    return {k: v for k, v in STRATEGY_CATALOG.items() if v.get("category") == category}


def get_strategies_by_bias(bias_keyword):
    """Filtra strategie per bias (RIALZISTA, RIBASSISTA, NEUTRO, VOLATILITÀ)."""
    return {k: v for k, v in STRATEGY_CATALOG.items() if bias_keyword.upper() in v.get("bias", "").upper()}


def get_strategy_count():
    """Restituisce il numero totale di strategie nel catalogo."""
    return len(STRATEGY_CATALOG)


if __name__ == "__main__":
    print(f"[SENECA] Strategy Catalog v21.0 — {get_strategy_count()} Strategie Operative")
    for cat in set(v.get("category") for v in STRATEGY_CATALOG.values()):
        count = len(get_strategies_by_category(cat))
        print(f"  [{cat}]: {count} strategie")
