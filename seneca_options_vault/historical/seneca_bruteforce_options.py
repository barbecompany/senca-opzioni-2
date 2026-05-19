import numpy as np
import pandas as pd
from scipy.stats import norm

# [SENECA BRUTE FORCE] - OPTIONS ORACLE v1.0
# Goal: Find the optimal trade for CDNS Q1 2026 Earnings.

# --- CONFIGURATION ---
S0 = 329.59  # Spot Price
EXPIRY_DAYS = 25  # Mid-May 2026 Expiry
RISK_FREE = 0.04
SCENARIOS = {
    "BEAR": S0 * 0.95,    # -5% (Worst Case)
    "NEUTRAL": S0 * 1.0,   # 0%
    "BULL": S0 * 1.08,    # +8% (Sovereign Target)
}

# IV CRUSH MODEL
IV_PRE = 0.65  # 65% Implied Volatility before earnings
IV_POST = 0.35 # 35% Implied Volatility after (The Crush)

def black_scholes(S, K, T, r, sigma, option_type="call"):
    if T <= 0: return max(0, S - K) if option_type == "call" else max(0, K - S)
    d1 = (np.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * np.sqrt(T))
    d2 = d1 - sigma * np.sqrt(T)
    if option_type == "call":
        return S * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
    else:
        return K * np.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

def simulate_strategy(name, strikes, quantities, initial_cost):
    results = {}
    for sc_name, sc_price in SCENARIOS.items():
        # Total value after earnings (Assuming 1 day passed, T slightly lower)
        T_new = (EXPIRY_DAYS - 1) / 365.0
        final_val = 0
        for K, Q in zip(strikes, quantities):
            final_val += Q * black_scholes(sc_price, K, T_new, RISK_FREE, IV_POST)
        
        results[sc_name] = round(final_val - initial_cost, 2)
    return results

# --- BRUTE FORCE LOOP ---
K_range = [320, 325, 330, 335, 340, 345, 350]
all_results = []

for K in K_range:
    T = EXPIRY_DAYS / 365.0
    
    # Strategy 1: Naked Call (Long 1 Call)
    cost1 = black_scholes(S0, K, T, RISK_FREE, IV_PRE) * 100
    res1 = simulate_strategy("Naked Call", [K], [100], cost1)
    all_results.append({"Strategy": f"Naked Call {K}", "Cost": round(cost1), **res1})
    
    # Strategy 2: Bull Call Spread (Long K, Short K+10)
    K_short = K + 10
    cost2 = (black_scholes(S0, K, T, RISK_FREE, IV_PRE) - black_scholes(S0, K_short, T, RISK_FREE, IV_PRE)) * 100
    res2 = simulate_strategy("Bull Call Spread", [K, K_short], [100, -100], cost2)
    all_results.append({"Strategy": f"Bull Call Spread {K}/{K_short}", "Cost": round(cost2), **res2})

df = pd.DataFrame(all_results)
print(df.to_string())
