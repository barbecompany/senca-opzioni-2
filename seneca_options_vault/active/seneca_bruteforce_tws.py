from ib_insync import *
import pandas as pd
import numpy as np
from scipy.stats import norm
import time
import os
import yfinance as yf

# [SENECA TWS BRUTE FORCE] - CDNS ORACLE v3.0 (Parity Edition)
# Goal: Use YFinance for option data (Delayed/Free) + TWS for Spot/Execution.
# Restore 'Vecchi Tempi' (v6) parity.

PORT = 7496
CLIENT_ID = 100
SYMBOL = 'CDNS'
EXPIRY_YF = '2026-05-15' # YFinance format

# SCENARIO CONFIG
S0_TARGET_BULL = 1.08  # +8%
S0_TARGET_BEAR = 0.95  # -5%
IV_POST = 0.35         # IV Crush Target

def black_scholes(S, K, T, r, sigma, option_type="call"):
    if T <= 0: return max(0, S - K) if option_type == "call" else max(0, K - S)
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    if option_type == "call":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    else:
        return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

def run_bruteforce():
    print(f"\n[SENECA v8.7] MISSION: ABSOLUTE PARITY RESTORATION")
    
    # --- PHASE 1: STOCK DATA (TWS) ---
    ib = IB()
    try:
        ib.connect('127.0.0.1', PORT, clientId=CLIENT_ID)
        stock = Stock(SYMBOL, 'SMART', 'USD')
        ib.qualifyContracts(stock)
        ib.reqMktData(stock, '', False, False)
        ib.sleep(2)
        ticker = ib.reqTickers(stock)[0]
        S0 = ticker.marketPrice()
        if np.isnan(S0) or S0 <= 0: S0 = yf.Ticker(SYMBOL).history(period='1d')['Close'].iloc[-1]
        print(f" [OK] Spot Price (TWS/YF): {S0:.2f}")
        ib.disconnect()
    except Exception as e:
        print(f" [!] TWS Warning: {e}. Usando YF per il prezzo spot.")
        S0 = yf.Ticker(SYMBOL).history(period='1d')['Close'].iloc[-1]

    # --- PHASE 2: OPTION DATA (YFINANCE - PARITY RESTORED) ---
    print(f" [OK] Estrazione Catena Opzioni ({EXPIRY_YF}) via Yahoo Finance...")
    yt = yf.Ticker(SYMBOL)
    try:
        chain = yt.option_chain(EXPIRY_YF)
        calls = chain.calls
    except Exception as e:
        print(f" [CRITICAL] Impossibile recuperare opzioni via YF: {e}")
        return

    # Filter strikes near the money
    calls = calls[(calls['strike'] >= S0 * 0.9) & (calls['strike'] <= S0 * 1.1)]
    
    options_data = []
    for _, row in calls.iterrows():
        # Mid-price calculation from Bid/Ask
        bid = row['bid']
        ask = row['ask']
        last = row['lastPrice']
        
        if bid > 0 and ask > 0:
            mid = (bid + ask) / 2
        else:
            mid = last
            
        options_data.append({
            "strike": row['strike'],
            "price": mid,
            "iv": row['impliedVolatility']
        })

    # --- PHASE 3: SIMULATION ENGINE ---
    print(" [OK] Simulazione Brute Force in corso...")
    results = []
    T_initial = 25 / 365.0
    T_final = 20 / 365.0 
    r = 0.04

    for opt in options_data:
        K = opt['strike']
        cost = opt['price'] * 100
        if cost <= 0: continue
        
        # Bull Case (+8%)
        S_bull = S0 * 1.08
        val_bull = black_scholes(S_bull, K, T_final, r, IV_POST) * 100
        roi_bull = (val_bull - cost) / cost
        
        # Bear Case (-5%)
        S_bear = S0 * 0.95
        val_bear = black_scholes(S_bear, K, T_final, r, IV_POST) * 100
        loss_bear = (val_bear - cost) / cost
        
        # Add Naked Strategy
        results.append({
            "Strategy": f"Naked Call {K}",
            "Cost": round(cost),
            "ROI_Bull": round(roi_bull * 100, 1),
            "P/L_Bear": round(loss_bear * 100, 1),
            "Reasoning": "Aggressione v6 Style."
        })
        
        # Add Spreads (Find K+10 in options_data)
        for opt2 in options_data:
            if opt2['strike'] == K + 10:
                cost_spread = (opt['price'] - opt2['price']) * 100
                if cost_spread <= 0: continue
                v_bull = (black_scholes(S_bull, K, T_final, r, IV_POST) - black_scholes(S_bull, opt2['strike'], T_final, r, IV_POST)) * 100
                roi_s = (v_bull - cost_spread) / cost_spread
                v_bear = (black_scholes(S_bear, K, T_final, r, IV_POST) - black_scholes(S_bear, opt2['strike'], T_final, r, IV_POST)) * 100
                loss_s = (v_bear - cost_spread) / cost_spread
                
                results.append({
                    "Strategy": f"Spread {K}/{opt2['strike']}",
                    "Cost": round(cost_spread),
                    "ROI_Bull": round(roi_s * 100, 1),
                    "P/L_Bear": round(loss_s * 100, 1),
                    "Reasoning": "Absolute Parity Restoration."
                })

    df = pd.DataFrame(results)
    df = df.sort_values(by="ROI_Bull", ascending=False)
    print("\n" + df.to_string(index=False))

if __name__ == "__main__":
    run_bruteforce()
