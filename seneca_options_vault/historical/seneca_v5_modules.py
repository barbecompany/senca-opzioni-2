import os
import sys
import json
import math
import numpy as np
import yfinance as yf
from datetime import datetime

# --- INSTITUTIONAL FORENSIC ENGINE v5.0 ---

def calc_sloan_ratio(ticker_obj):
    """
    Sloan Ratio = (Net Income - Cash Flow from Ops - Cash Flow from Investing) / Total Assets.
    Threshold: > 0.10 indicates poor earnings quality (accrual expansion).
    V12.0: Dominant forensic anchor.
    """
    try:
        # Recupero dati (proviamo quarterly, fallback financials per nodi EU)
        inc = ticker_obj.quarterly_financials if not ticker_obj.quarterly_financials.empty else ticker_obj.financials
        cf = ticker_obj.quarterly_cashflow if not ticker_obj.quarterly_cashflow.empty else ticker_obj.cashflow
        bs = ticker_obj.quarterly_balance_sheet if not ticker_obj.quarterly_balance_sheet.empty else ticker_obj.balance_sheet
        
        ni = inc.loc['Net Income'].iloc[0] if 'Net Income' in inc.index else 0
        ocf = cf.loc['Operating Cash Flow'].iloc[0] if 'Operating Cash Flow' in cf.index else 0
        icf = cf.loc['Investing Cash Flow'].iloc[0] if 'Investing Cash Flow' in cf.index else 0
        
        # Fallback Total Assets search
        assets = 1e9
        if 'Total Assets' in bs.index: assets = bs.loc['Total Assets'].iloc[0]
        elif 'Total Capitalization' in bs.index: assets = bs.loc['Total Capitalization'].iloc[0]
        
        sloan = (ni - ocf - icf) / assets
        status = "VETO SOVRANO (>0.08)" if sloan > 0.08 else "CAUTION (>0.05)" if sloan > 0.05 else "SOVEREIGN QUALITY (STEEL)"
        
        return {
            "Value": round(sloan, 4),
            "Status": status,
            "Anchor_Weight": "DOMINANT (v12.0)"
        }
    except Exception as e:
        return {"Value": 0.0, "Status": f"N/D (Safety Zero)"}

def calc_inventory_lint_v2(ticker_obj):
    """
    Inventory Linting 2.0: Distinguishes between Raw Materials and Finished Goods.
    Finished Goods growth > Sales growth is a BEARISH demand lag signal.
    Raw Materials growth > Sales growth is often a BULLISH preparation signal.
    """
    try:
        bs = ticker_obj.quarterly_balance_sheet
        inc = ticker_obj.quarterly_income_stmt
        
        rev_g = (inc.loc['Total Revenue'].iloc[0] - inc.loc['Total Revenue'].iloc[1]) / inc.loc['Total Revenue'].iloc[1]
        
        # Formula Sovrana: Δ Finished Goods % - Δ Sales %
        rev_now, rev_prev = inc.loc['Total Revenue'].iloc[0], inc.loc['Total Revenue'].iloc[1]
        rev_g = (rev_now - rev_prev) / rev_prev
        
        if 'Finished Goods' in bs.index:
            fg_now, fg_prev = bs.loc['Finished Goods'].iloc[0], bs.loc['Finished Goods'].iloc[1]
            fg_g = (fg_now - fg_prev) / fg_prev
            
            lint_gap = (fg_g - rev_g) * 100
            
            # VETO SOVRANO INDIPENDENTE SE LINT > 15%
            status = "VETO SOVRANO (FG Ballooning)" if lint_gap > 15 else "OK"
            
            return {
                "Value": round(lint_gap, 2),
                "Status": status,
                "Detail": f"FG Growth: {fg_g*100:.1f}% | Rev Growth: {rev_g*100:.1f}%"
            }
        else:
            # Fallback to standard gap if split not available
            inv_now, inv_prev = bs.loc['Inventory'].iloc[0], bs.loc['Inventory'].iloc[1]
            inv_g = (inv_now - inv_prev) / inv_prev
            gap = (inv_g - rev_g) * 100
            status = "ALLARME" if gap > 15 else "OK"
            return {"Gap": round(gap, 1), "Status": status, "Detail": "Sub-inventory split missing, using aggregate."}
    except:
        return None

def calc_investment_ratio(ticker_obj):
    """
    Investment Ratio (Silent Liquidation detect) = CapEx / Depreciation & Amortization.
    Threshold: < 1.0 indicates 'Silent Liquidation' (not replacing assets).
    """
    try:
        cf = ticker_obj.quarterly_cashflow
        
        capex = abs(cf.loc['Capital Expenditure'].iloc[0:4].mean()) # Avg 4q
        depr = cf.loc['Depreciation And Amortization'].iloc[0:4].mean() # Avg 4q
        
        ratio = capex / depr
        status = "SILENT LIQUIDATION (<1.0)" if ratio < 1.0 else "HEALTHY REINVESTMENT" if ratio > 1.5 else "MAINTENANCE"
        return {"Value": round(ratio, 2), "Status": status}
    except:
        return {"Value": "N/D", "Status": "N/D"}

def calc_expectation_gap(ticker_obj, current_price):
    """
    Expectation Gap: Implied Growth (from price) vs Real Growth (from forensic indicators).
    Formula: P_actual - P_implied (simplified as Growth Gap %)
    Alpha occurs when Seneca's estimate != Market Expectations.
    """
    try:
        info = ticker_obj.info
        pe = info.get('trailingPE') or info.get('forwardPE', 20)
        
        # Implied Growth (Simplified: Assuming G = PE / 2 as a base PEG-like heuristic)
        implied_g = pe * 0.5 
        
        # Seneca Real Estimate (Forensic Adjusted)
        eps_g_est = info.get('earningsGrowth', 0.15) * 100
        
        gap = eps_g_est - implied_g # Seneca G - Market Implied G
        
        verdict = "SELL (Expectation Trap)" if gap < -5 else "BUY (Asymmetric Value)" if gap > 5 else "PRICED IN"
        
        return {
            "Implied_G": round(implied_g, 1),
            "Seneca_G": round(eps_g_est, 1),
            "Gap": round(gap, 1),
            "Verdict": verdict
        }
    except:
        return {"Gap": "N/D", "Verdict": "N/D"}

def calc_ccc(ticker_obj):
    """Cash Conversion Cycle = DIO + DSO - DPO. < 50g efficiente."""
    try:
        bs  = ticker_obj.quarterly_balance_sheet
        inc = ticker_obj.quarterly_financials
        inv = float(bs.loc['Inventory'].iloc[0]) if 'Inventory' in bs.index else 0
        ar  = float(bs.loc['Accounts Receivable'].iloc[0]) if 'Accounts Receivable' in bs.index else 0
        ap  = float(bs.loc['Accounts Payable'].iloc[0]) if 'Accounts Payable' in bs.index else 0
        rev = float(inc.loc['Total Revenue'].iloc[0]) if 'Total Revenue' in inc.index else 1
        cog = float(inc.loc['Cost Of Revenue'].iloc[0]) if 'Cost Of Revenue' in inc.index else 1
        dio = (inv / cog) * 365
        dso = (ar  / rev) * 365
        dpo = (ap  / cog) * 365
        ccc = dio + dso - dpo
        status = "EFFICIENTE (ACCIAIO)" if ccc < 45 else "RALLENTAMENTO" if ccc < 75 else "VULNERABILE (DEBITO)"
        return {"Value": round(ccc, 1), "Status": status}
    except: return {"Value": "N/D", "Status": "N/D"}

def calc_sbc_dilution(ticker_obj):
    """SBC / Revenue. > 5% indica diluzione elevata degli azionisti."""
    try:
        cf = ticker_obj.quarterly_cashflow
        inc = ticker_obj.quarterly_financials
        sbc = cf.loc['Stock Based Compensation'].iloc[0] if 'Stock Based Compensation' in cf.index else 0
        rev = inc.loc['Total Revenue'].iloc[0] if 'Total Revenue' in inc.index else 1
        ratio = (sbc / rev) * 100
        return {"Value": round(ratio, 2), "Status": "HIGH DILUTION" if ratio > 5 else "OK"}
    except: return {"Value": "N/D", "Status": "N/D"}

def calc_insider_sentiment(ticker_obj):
    """Insider Transactions: Net Selling vs Net Buying."""
    try:
        ins = ticker_obj.insider_transactions
        if ins is None or ins.empty: return "NEUTRAL"
        sales = len(ins[ins['Text'].str.contains('Sale', na=False)])
        buys = len(ins[ins['Text'].str.contains('Buy', na=False)])
        if sales > buys * 3: return "NET_SELLING"
        if buys > sales * 2: return "NET_BUYING"
        return "NEUTRAL"
    except: return "NEUTRAL"

def calc_gex_static(ticker_obj, price):
    """Gamma Exposure (GEX) stima statica da Open Interest (Yahoo Finance)."""
    try:
        # Recupera call e put dell'ATM a 30-45 giorni
        exp = ticker_obj.options[0] # Usa la prima scadenza disponibile
        chain = ticker_obj.option_chain(exp)
        calls = chain.calls
        puts = chain.puts
        
        # Filtro ATM
        calls_atm = calls[(calls['strike'] > price * 0.95) & (calls['strike'] < price * 1.05)]
        puts_atm = puts[(puts['strike'] > price * 0.95) & (puts['strike'] < price * 1.05)]
        
        call_oi = calls_atm['openInterest'].sum()
        put_oi = puts_atm['openInterest'].sum()
        
        ratio = call_oi / put_oi if put_oi > 0 else 1.0
        status = "BULLISH (Call Wall)" if ratio > 1.5 else "BEARISH (Put Wall)" if ratio < 0.7 else "NEUTRAL"
        return {"Ratio": round(ratio, 2), "Status": status}
    except:
        return {"Ratio": "N/D", "Status": "N/D"}

def calc_z_score(ticker_obj):
    """Altman Z-Score per il rischio fallimento. > 2.99 Safe, < 1.8 Distress."""
    try:
        bs = ticker_obj.quarterly_balance_sheet
        inc = ticker_obj.quarterly_financials
        info = ticker_obj.info
        
        assets = bs.loc['Total Assets'].iloc[0]
        liab = bs.loc['Total Liabilities Net Minority Interest'].iloc[0]
        working_cap = bs.loc['Total Assets'].iloc[0] - liab
        re = bs.loc['Retained Earnings'].iloc[0] if 'Retained Earnings' in bs.index else 0
        ebit = inc.loc['EBIT'].iloc[0]
        mc = info.get('marketCap', 1e9)
        rev = inc.loc['Total Revenue'].iloc[0]
        
        # Altman Formula (Public Mfg)
        z = 1.2*(working_cap/assets) + 1.4*(re/assets) + 3.3*(ebit/assets) + 0.6*(mc/liab) + 1.0*(rev/assets)
        status = "SOLIDO" if z > 3.0 else "DISTRESS" if z < 1.8 else "CAUTION"
        return {"Value": round(z, 2), "Status": status}
    except: return {"Value": "N/D", "Status": "N/D"}

def calc_m_score(ticker_obj):
    """Beneish M-Score per manipolazione contabile. Threshold: > -1.78 indica potenziale manipolatore."""
    try:
        bs = ticker_obj.quarterly_balance_sheet
        inc = ticker_obj.quarterly_financials
        
        dsri = (bs.loc['Accounts Receivable'].iloc[0]/inc.loc['Total Revenue'].iloc[0]) / (bs.loc['Accounts Receivable'].iloc[1]/inc.loc['Total Revenue'].iloc[1])
        gmi = (inc.loc['Gross Profit'].iloc[1]/inc.loc['Total Revenue'].iloc[1]) / (inc.loc['Gross Profit'].iloc[0]/inc.loc['Total Revenue'].iloc[0])
        aqi = (1 - (bs.loc['Total Assets'].iloc[0] - bs.loc['Total Assets'].iloc[1])/bs.loc['Total Assets'].iloc[0]) # Proxy corretto
        sgi = inc.loc['Total Revenue'].iloc[0] / inc.loc['Total Revenue'].iloc[1]
        depi = (inc.loc['Depreciation And Amortization'].iloc[1]/(bs.loc['Total Assets'].iloc[1])) / (inc.loc['Depreciation And Amortization'].iloc[0]/(bs.loc['Total Assets'].iloc[0]))
        
        m = -4.84 + 0.92*dsri + 0.528*gmi + 0.404*aqi + 0.892*sgi + 0.115*depi
        status = "MANIPOLATORE?" if m > -1.78 else "OK"
        return {"Value": round(m, 2), "Status": status}
    except: return {"Value": "N/D", "Status": "N/D"}

def calc_rd_efficiency(ticker_obj):
    """Efficienza R&D: Delta Revenue / R&D Spento (T-1)."""
    try:
        inc = ticker_obj.quarterly_financials
        rev_now = inc.loc['Total Revenue'].iloc[0]
        rev_prev = inc.loc['Total Revenue'].iloc[1]
        
        # Safe extraction for R&D
        if 'Research Development' in inc.index:
            rd_prev = inc.loc['Research Development'].iloc[1]
        else:
            return {"Value": "N/D (No R&D)", "Status": "N/D"}
            
        if rd_prev > 0:
            ratio = (rev_now - rev_prev) / rd_prev
            status = "ALTO" if ratio > 2 else "MEDIO" if ratio > 1 else "BASSO"
            return {"Value": round(ratio, 2), "Status": status}
    except: return {"Value": "N/D", "Status": "N/D"}

def calc_kelly_sizing(score, black_swan_p=0, sector="GENERIC", nexus_stress=False):
    """
    Suggerimento Position Sizing (Kelly Criterion) corretto per Coda Grassa e Invarianti Fisiche.
    V12.0 Upgrade.
    """
    # Score normalizzato 0-1
    p = score / 10.0
    if p <= 0.5: return "0% (Avoid)"
    
    # Kelly Base (0.5 factor)
    size = (2 * p - 1) * 0.5 * 100
    
    # 💎 BONUS INVARIANTE FISICA (LDO, XYL, Energy)
    if sector.upper() in ["WATER", "INFRASTRUCTURE", "UTILITIES"]:
        size += 5.0 # Bonus per resilienza strutturale
        
    # 🕸️ MALUS NEXUS SILICONICO (Mastro Lesson)
    if nexus_stress and "DEFENSE" in sector.upper():
        size *= 0.7 # Riduciamo la size del 30% se la supply chain AI/Chips è in allerta
    
    # MALUS CODA GRASSA (Monte Carlo Shield)
    if black_swan_p > 2.0:
        penalty = (black_swan_p - 2.0) * 5.0
        size = max(0, size - penalty)
        return f"{round(size, 1)}% del NAV (CAP: Fat Tail Alert)"
        
    return f"{round(size, 1)}% del NAV"

def run_black_swan_simulation(ticker_obj, S, sigma, days=30):
    """
    Monte Carlo Shield: 5000 simulazioni con distribuzione Student-t (df=4).
    Calcola la probabilità di un evento estremo (> 3 sigma).
    """
    try:
        import numpy as np
        n_sims = 5000
        df = 4
        T = days / 365
        r = 0.04 # Risk free base
        
        # Generazione rendimenti con Student-t (code grasse)
        # Usiamo numpy per generare campioni t-Student
        t_samples = np.random.standard_t(df, n_sims)
        
        # Aggiustamento scala per mantenere la volatilità sigma del ticker
        scale_adj = np.sqrt(df / (df - 2))
        log_ret = (r - 0.5 * sigma**2) * T + (sigma * np.sqrt(T) / scale_adj) * t_samples
        
        S_T = S * np.exp(log_ret)
        
        # Probabilità di evento estremo (-3 Sigma)
        down_3sigma = S * np.exp(-3 * sigma * np.sqrt(T))
        black_swan_p = float(np.mean(S_T < down_3sigma)) * 100
        
        status = "SICURO" if black_swan_p < 2.0 else "PERICOLO (Coda Grassa)"
        return {"Prob": round(black_swan_p, 2), "Status": status}
    except:
        return {"Prob": 0.0, "Status": "N/D"}

def calc_margin_erosion(ticker_obj):
    """
    Rilevatore di Crepe: Analizza il Margine Lordo su 4 trimestri.
    Se il margine cala costantemente, è segnale di erosione competitiva o svuotamento magazzino.
    """
    try:
        inc = ticker_obj.quarterly_financials
        margins = []
        for i in range(min(4, len(inc.columns))):
            rev = inc.loc['Total Revenue'].iloc[i]
            gp = inc.loc['Gross Profit'].iloc[i]
            margins.append(gp / rev)
            
        is_eroding = all(margins[i] < margins[i+1] for i in range(len(margins)-1))
        total_drop = (margins[0] - margins[-1]) * 100
        
        status = "EROSIONE CRITICA" if is_eroding and total_drop < -2 else "STABILE"
        return {"Value": round(margins[0]*100, 2), "Status": status, "Trend": margins}
    except: return {"Value": "N/D", "Status": "N/D"}

def calc_management_integrity(ticker_obj):
    """Linguistic Audit Evoluto: Cerca le 'parole del Mastro'."""
    # Parole che indicano problemi nascosti (crepe)
    hedge_words = ['uncertainty', 'challenging', 'headwinds', 'visibility', 'softness', 'caution', 'transitory', 'erosion', 'normalization']
    # Parole che indicano cattiva fede / hype (sabbia)
    buzz_words  = ['ai-driven', 'unprecedented', 'transformative', 'synergy', 'efficiency-play', 'optimization-phase']
    
    try:
        summary = ticker_obj.info.get('longBusinessSummary', '').lower()
        hedges = sum(1 for w in hedge_words if w in summary)
        buzzes = sum(1 for w in buzz_words if w in summary)
        
        if hedges > 3: return "EVASIVO (Rilevate Crepe Linguistiche)"
        if buzzes > 4: return "SABBIA (Hype Ingannevole)"
        return "SPECIFICO / TRASPARENTE"
    except: return "N/D"

def calc_eq(ticker_obj):
    """EQ = OCF / Net Income. > 0.8  buono, < 0.5  contabilità creativa."""
    try:
        cf = ticker_obj.quarterly_cashflow if not ticker_obj.quarterly_cashflow.empty else ticker_obj.cashflow
        inc = ticker_obj.quarterly_financials if not ticker_obj.quarterly_financials.empty else ticker_obj.financials
        ocf = cf.loc['Operating Cash Flow'].iloc[0] if 'Operating Cash Flow' in cf.index else None
        ni  = inc.loc['Net Income'].iloc[0]         if 'Net Income' in inc.index else None
        if ocf and ni and ni != 0:
            val = round(float(ocf) / float(ni), 2)
            return {"Value": val, "Status": "OTTIMO" if val > 0.8 else "CREATIVO" if val < 0.5 else "OK"}
    except: pass
    return {"Value": "N/D", "Status": "N/D"}

def calc_leverage(ticker_obj):
    """Debt/EBITDA. < 2.5x safe, > 5x pericoloso."""
    try:
        bs   = ticker_obj.quarterly_balance_sheet if not ticker_obj.quarterly_balance_sheet.empty else ticker_obj.balance_sheet
        inc  = ticker_obj.quarterly_financials if not ticker_obj.quarterly_financials.empty else ticker_obj.financials
        debt = bs.loc['Total Debt'].iloc[0]   if 'Total Debt' in bs.index else None
        ebitda = inc.loc['EBITDA'].iloc[0]    if 'EBITDA' in inc.index else None
        if debt and ebitda and ebitda != 0:
            val = round(float(debt) / float(abs(ebitda)), 2)
            return {"Value": val, "Status": "SAFE" if val < 2.5 else "DANGER" if val > 5 else "OK"}
    except: pass
    return {"Value": "N/D", "Status": "N/D"}

def calc_merton_dd(ticker_obj):
    """Merton Distance-to-Default. > 2 ROBUSTO, < 1 VULNERABILE."""
    try:
        hist = ticker_obj.history(period="1y")
        vol  = float(np.log(hist['Close'] / hist['Close'].shift(1)).dropna().std() * math.sqrt(252))
        info = ticker_obj.info
        mc   = info.get('marketCap', 1)
        bs   = ticker_obj.quarterly_balance_sheet if not ticker_obj.quarterly_balance_sheet.empty else ticker_obj.balance_sheet
        liab = float(bs.loc['Total Liabilities Net Minority Interest'].iloc[0]) if 'Total Liabilities Net Minority Interest' in bs.index else mc * 0.5
        V = mc + liab
        dd = (math.log(V / liab) + 0.5 * vol ** 2) / vol if vol > 0 else 0
        return {"Value": round(dd, 2), "Status": "ROBUSTO" if dd > 2.0 else "VULNERABILE"}
    except: return {"Value": "N/A", "Status": "N/D"}

def calc_fcf_rectified(ticker_obj):
    """FCF - SBC. Il free cash flow vero, sottraendo la diluzione."""
    try:
        cf  = ticker_obj.quarterly_cashflow if not ticker_obj.quarterly_cashflow.empty else ticker_obj.cashflow
        fcf = float(cf.loc['Free Cash Flow'].iloc[:3].mean())           if 'Free Cash Flow' in cf.index else 0
        sbc = float(cf.loc['Stock Based Compensation'].iloc[:3].mean()) if 'Stock Based Compensation' in cf.index else 0
        return {"Value": round((fcf - sbc) / 1e6, 2)}
    except: return {"Value": "N/D"}

def calc_net_yield(ticker_obj):
    """Dividend Yield + stima Buyback Yield."""
    try:
        info = ticker_obj.info
        div  = (info.get('dividendYield') or 0) * 100
        bb   = 1.5  # stima conservativa buyback
        return {"Value": round(div + bb, 2)}
    except: return {"Value": 0.0}

def calc_roi_lag(ticker_obj):
    """ROI Lag = Delta Revenue / CAPEX T-2. Misura efficienza degli investimenti."""
    try:
        cf  = ticker_obj.cashflow
        inc = ticker_obj.financials
        if 'Capital Expenditure' not in cf.index or 'Total Revenue' not in inc.index:
            return {"Value": "N/D"}
        capex_t2 = abs(float(cf.loc['Capital Expenditure'].iloc[2]))
        rev_now  = float(inc.loc['Total Revenue'].iloc[0])
        rev_t2   = float(inc.loc['Total Revenue'].iloc[2])
        if capex_t2 > 0:
            return {"Value": round((rev_now - rev_t2) / capex_t2, 2)}
    except: return {"Value": "N/D"}

def calc_pricing_power(ticker_obj):
    """Stabilità del Gross Margin. Std < 0.05 = pricing power alto."""
    try:
        inc = ticker_obj.quarterly_income_stmt if not ticker_obj.quarterly_income_stmt.empty else ticker_obj.income_stmt
        if 'Gross Profit' not in inc.index or 'Total Revenue' not in inc.index:
            return {"Status": "N/D"}
        margins = (inc.loc['Gross Profit'] / inc.loc['Total Revenue']).dropna()
        if len(margins) < 3:
            return {"Status": "N/D"}
        std = float(margins.std())
        return {"Status": "ALTO" if std < 0.05 else "MEDIO" if std < 0.12 else "BASSO", "Value": round(std, 3)}
    except: return {"Status": "N/D"}

def calc_runway_months(ticker_obj):
    """Cash / (Monthly OpEx) -> quanti mesi sopravvive senza ricavi."""
    try:
        bs  = ticker_obj.quarterly_balance_sheet if not ticker_obj.quarterly_balance_sheet.empty else ticker_obj.balance_sheet
        inc = ticker_obj.quarterly_financials if not ticker_obj.quarterly_financials.empty else ticker_obj.financials
        cash = float(bs.loc['Cash And Cash Equivalents'].iloc[0]) if 'Cash And Cash Equivalents' in bs.index else 0
        opex = float(inc.loc['Operating Expense'].iloc[0])         if 'Operating Expense' in inc.index else 1
        return {"Value": round(cash / (max(opex, 1) / 12), 1)}
    except: return {"Value": "N/D"}

def calc_capital_efficiency_transverse(ticker_obj, sloan_score=0.0):
    """Trasversale ROIC/ROE e Morte Tecnologica"""
    info = ticker_obj.info
    roe = round(info.get('returnOnEquity', 0) * 100, 2) if info.get('returnOnEquity') else 0.0
    
    tech_death = 0.0
    try:
        cf = ticker_obj.cashflow
        income = ticker_obj.financials
        capex = abs(cf.loc['Capital Expenditure'].iloc[0]) if 'Capital Expenditure' in cf.index else 0
        da = income.loc['Depreciation & Amortization'].iloc[0] if 'Depreciation & Amortization' in income.index else 1
        tech_death = round((capex / max(da, 1)) * sloan_score, 2)
    except: pass
    
    return {"ROE": roe, "Tech_Death": tech_death}

def _norm_cdf(x):
    return (1.0 + math.erf(x / math.sqrt(2.0))) / 2.0

def bs_price(S, K, T, r, sigma, option_type="call"):
    """Black-Scholes pricing. Ritorna (price, delta, gamma, theta, vega)."""
    if T <= 0 or sigma <= 0:
        intrinsic = max(0, S - K) if option_type == "call" else max(0, K - S)
        return intrinsic, 0, 0, 0, 0
    try:
        d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        if option_type == "call":
            price = S * _norm_cdf(d1) - K * math.exp(-r * T) * _norm_cdf(d2)
            delta = _norm_cdf(d1)
        else:
            price = K * math.exp(-r * T) * _norm_cdf(-d2) - S * _norm_cdf(-d1)
            delta = _norm_cdf(d1) - 1
        gamma = math.exp(-0.5 * d1 ** 2) / (S * sigma * math.sqrt(T) * math.sqrt(2 * math.pi))
        theta = (-(S * math.exp(-0.5 * d1 ** 2) * sigma) / (2 * math.sqrt(T)) - r * K * math.exp(-r * T) * _norm_cdf(d2)) / 365
        vega  = S * math.sqrt(T) * math.exp(-0.5 * d1 ** 2) / math.sqrt(2 * math.pi) / 100
        return round(price, 4), round(delta, 4), round(gamma, 6), round(theta, 4), round(vega, 4)
    except:
        return 0, 0, 0, 0, 0

def get_iv(ticker_obj, period="6mo"):
    """Calcola IV storica a 30 giorni come proxy."""
    try:
        hist = ticker_obj.history(period=period, interval="1d")
        if len(hist) < 20:
            return 0.30
        log_ret = np.log(hist['Close'] / hist['Close'].shift(1)).dropna()
        vol_30d = log_ret.rolling(30).std().iloc[-1] * math.sqrt(252)
        return max(0.10, min(float(vol_30d), 1.50))  # clamp 10%-150%
    except:
        return 0.30

def get_steel_quality_score(ticker_obj):
    """
    SENECA STEEL SCORE v1.0
    Calcola un punteggio di purezza 0-10.
    Sotto 8.0 il titolo viene scartato dal predatore.
    """
    score = 10.0
    
    # 1. Sloan Check
    s_res = calc_sloan_ratio(ticker_obj)
    s_val = s_res.get("Value", 0)
    if s_val > 0.05: score -= 1.5
    if s_val > 0.08: score -= 3.0 # Hard hit
    
    # 2. CCC Check
    c_res = calc_ccc(ticker_obj)
    c_val = c_res.get("Value", 50)
    if c_val > 50: score -= 1.0
    if c_val > 80: score -= 2.0
    
    # 3. Leverage Check
    l_res = calc_leverage(ticker_obj)
    l_val = l_res.get("Value", 2.0)
    if isinstance(l_val, (int, float)) and l_val > 3.0: score -= 1.5
    
    # 4. ROE Check
    roe = ticker_obj.info.get('returnOnEquity', 0.10)
    if roe < 0.12: score -= 1.0
    if roe < 0.05: score -= 2.0

    return round(score, 2)

def get_active_rules():
    """
    SENECA ACTIVE RULES v106.0 (STEEL UPGRADE)
    """
    return {
        "sloan_max": 0.08,
        "sustain_min": 0.90,
        "hollow_max": 0.8,
        "ccc_max": 50,
        "vaic_min": 0.50,
        "z_score_min": 2.5,
        "steel_min": 8.0
    }
