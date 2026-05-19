import math
from scipy.stats import norm

def black_scholes(S, K, T, r, sigma, option_type='call'):
    if T <= 0: return max(0, S-K) if option_type == 'call' else max(0, K-S)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if option_type == 'call':
        return S * norm.cdf(d1) - K * math.exp(-r * T) * norm.cdf(d2)
    else:
        return K * math.exp(-r * T) * norm.cdf(-d2) - S * norm.cdf(-d1)

def get_delta(S, K, T, r, sigma, option_type='call'):
    if T <= 0: return 1.0 if (option_type == 'call' and S > K) else -1.0 if (option_type == 'put' and S < K) else 0
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    return norm.cdf(d1) if option_type == 'call' else norm.cdf(d1) - 1

# Thales Data (HO.PA)
S = 264.6
r = 0.03 # 3% rate
T = 30/365 # 30 days to May monthly
sigma = 0.22 # Estimated IV for Thales

print(f"--- THALES OPTION AUDIT (Spot: {S}) ---")

# Setup 1: Mastro's Setup (Split-Strike Synthetic)
# Buy 255 C / Sell 240 P
c255_price = black_scholes(S, 255, T, r, sigma, 'call')
c255_delta = get_delta(S, 255, T, r, sigma, 'call')
p240_price = black_scholes(S, 240, T, r, sigma, 'put')
p240_delta = get_delta(S, 240, T, r, sigma, 'put')

cost = c255_price - p240_price
net_delta = c255_delta - p240_delta # Long Call delta - Short Put delta (which is negative, so - - = +)
# Wait, Short Put delta is (delta - 1). Net delta = CallDelta - PutDelta? 
# No. Total Delta = Delta(C) - Delta(ShortP) -> Delta(C) + (-Delta(P))?
# Long Call Delta is ~0.8. Short Put Delta is ~ -0.1.
# Total Delta = 0.8 (from Call) + 0.1 (from selling a negative delta) = 0.9.

print(f"\n1. MASTRO SETUP (Buy 255C, Sell 240P):")
print(f"   Delta Totale: {net_delta:.2f}")
print(f"   Debito Netto: {cost:.2f} \u20ac")
print(f"   Pareggio: {255 + cost:.2f} \u20ac")

# Setup 2: Credit Backspread
# Short 1x 265 C / Long 2x 275 C / Short 1x 240 P
c265_price = black_scholes(S, 265, T, r, sigma, 'call')
c275_price = black_scholes(S, 275, T, r, sigma, 'call')
backspread_cost = (2 * c275_price - c265_price) - p240_price

print(f"\n2. CREDIT BACKSPREAD (Short 265C / 2x Long 275C / Short 240P):")
print(f"   Debito/Credito Netto: {backspread_cost:.2f} \u20ac")

# Setup 3: The Straddle (Synt o no)
# Buy 265 C / Buy 265 P
straddle_cost = black_scholes(S, 265, T, r, sigma, 'call') + black_scholes(S, 265, T, r, sigma, 'put')
print(f"\n3. STRADDLE 265:")
print(f"   Costo: {straddle_cost:.2f} \u20ac")
