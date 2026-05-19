"""
          SENECA NATENBERG WEAPONIZER v106.0
          
    The Definitive Options Intelligence Layer based on Sheldon Natenberg principles.
    - Volatility Skew Detection (Forensic IV)
    - Greek Sentry Integration (Vanna, Volga, GEX)
    - Convexity Optimization (Backspreads, Ratios, Zebras)
    - Weaponized Ranking: Efficiency vs Gamma Risk.
"""

import os
import sys
import json
import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime
from scipy.stats import norm

# Local Imports
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
from seneca_greeks_sentry import bs_greeks
from seneca_math_util import evaluate_strategy_yield

class SenecaNatenbergWeaponizer:
    def __init__(self, ticker):
        self.ticker_sym = ticker.upper()
        self.t = yf.Ticker(self.ticker_sym)
        self.r = 0.04 # Risk-free rate
        print(f" [SENECA] NATENBERG WEAPONIZER: Inizializzazione per {self.ticker_sym}...")

    def fetch_data(self):
        try:
            hist = self.t.history(period="1y")
            self.spot = hist['Close'].iloc[-1]
            self.hv = hist['Close'].pct_change().std() * np.sqrt(252)
            
            exps = self.t.options
            if not exps: raise ValueError("Nessuna catena opzioni trovata.")
            
            # Prendiamo la prima scadenza significativa (> 15gg)
            self.exp = exps[0]
            chain = self.t.option_chain(self.exp)
            self.calls = chain.calls
            self.puts = chain.puts
            print(f" [OK] Dati caricati. Spot: {self.spot:.2f} | HV: {self.hv*100:.1f}% | Expiry: {self.exp}")
            return True
        except Exception as e:
            print(f" [!] Errore Fetch: {e}")
            return False

    def get_skew_score(self):
        """Calcola l'inclinazione della volatilità (Skew)."""
        atm_strike = min(self.calls['strike'], key=lambda x:abs(x-self.spot))
        otm_call_strike = atm_strike * 1.10
        otm_put_strike = atm_strike * 0.90
        
        try:
            iv_atm = self.calls[self.calls['strike'] == atm_strike]['impliedVolatility'].iloc[0]
            iv_call = self.calls[self.calls['strike'] >= otm_call_strike]['impliedVolatility'].iloc[0]
            iv_put = self.puts[self.puts['strike'] <= otm_put_strike]['impliedVolatility'].iloc[0]
            
            skew = iv_put - iv_call
            print(f" [SENECA] Skew Rilevato (Put-Call): {skew:.4f} | IV ATM: {iv_atm*100:.1f}%")
            return skew, iv_atm
        except:
            return 0.0, self.hv

    def weaponize(self, seneca_score=7.0):
        if not self.fetch_data(): return []
        
        skew, iv_atm = self.get_skew_score()
        dt = (datetime.strptime(self.exp, '%Y-%m-%d') - datetime.now()).days / 365
        if dt <= 0: dt = 0.01

        # Simulazione prezzi finali (Log-normal + Drift basato su Seneca Score)
        # Se Score > 7, drift positivo (+10% annuo). Se Score < 4, drift negativo (-10%).
        drift = 0.15 if seneca_score >= 8 else -0.15 if seneca_score <= 3 else 0.0
        final_prices = self.spot * np.exp((drift - 0.5 * iv_atm**2) * dt + iv_atm * np.sqrt(dt) * np.random.standard_normal(2000))
        
        # Carica Libreria Strategie
        with open(os.path.join(BASE_DIR, "seneca_strategy_library.json"), "r") as f:
            lib = json.load(f)["strategies"]

        strategies_results = []
        strikes = sorted(self.calls['strike'].tolist())
        atm_strike = min(strikes, key=lambda x:abs(x-self.spot))
        itm_strike = min([s for s in strikes if s < self.spot * 0.95] or [strikes[0]])
        otm_strike = min([s for s in strikes if s > self.spot * 1.05] or [strikes[-1]])

        # 1. ZEBRA
        cost_zebra = 2 * self.calls[self.calls['strike'] == itm_strike]['lastPrice'].iloc[0] - self.calls[self.calls['strike'] == atm_strike]['lastPrice'].iloc[0]
        def zebra_pnl(p): return (2 * max(0, p - itm_strike) - max(0, p - atm_strike) - cost_zebra) * 100
        strategies_results.append({"name": "ZEBRA", "eval": evaluate_strategy_yield(final_prices, zebra_pnl)})

        # 2. BACKSPREAD CALL
        cost_bc = 2 * self.calls[self.calls['strike'] == otm_strike]['lastPrice'].iloc[0] - self.calls[self.calls['strike'] == atm_strike]['lastPrice'].iloc[0]
        def bc_pnl(p): return (2 * max(0, p - otm_strike) - max(0, p - atm_strike) - cost_bc) * 100
        strategies_results.append({"name": "BACKSPREAD CALL", "eval": evaluate_strategy_yield(final_prices, bc_pnl)})

        # 3. RATIO SPREAD CALL
        credit_rs = 2 * self.calls[self.calls['strike'] == otm_strike]['lastPrice'].iloc[0] - self.calls[self.calls['strike'] == atm_strike]['lastPrice'].iloc[0]
        def rs_pnl(p): return (max(0, p - atm_strike) - 2 * max(0, p - otm_strike) + credit_rs) * 100
        strategies_results.append({"name": "RATIO SPREAD CALL", "eval": evaluate_strategy_yield(final_prices, rs_pnl)})

        # 4. STRADDLE
        cost_straddle = self.calls[self.calls['strike'] == atm_strike]['lastPrice'].iloc[0] + self.puts[self.puts['strike'] == atm_strike]['lastPrice'].iloc[0]
        def straddle_pnl(p): return (max(0, p - atm_strike) + max(0, atm_strike - p) - cost_straddle) * 100
        strategies_results.append({"name": "STRADDLE LONG", "eval": evaluate_strategy_yield(final_prices, straddle_pnl)})

        # Ranking
        for s in strategies_results:
            lib_info = lib.get(s['name'], {})
            s['info'] = lib_info
        
        strategies_results.sort(key=lambda x: x['eval']['efficiency'], reverse=True)
        return strategies_results[:5]

    def generate_intelligence_report(self, strategies):
        report_path = os.path.join(BASE_DIR, "..", "obsidian_vault", "Wiki", "Intelligence_Alerts", f"NATENBERG_{self.ticker_sym}.md")
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(f"# SENECA NATENBERG WEAPONIZER | {self.ticker_sym}\n\n")
            f.write(f"**Spot**: ${self.spot:.2f} | **IV ATM**: {self.hv*100:.1f}% | **Scenario**: {'BULLISH 🚀' if strategies[0]['eval']['expected_value'] > 0 else 'NEUTRAL/BEARISH 🛡️'}\n\n")
            
            f.write("##🥇 CLASSIFICA ARSENALE (Top 5)\n")
            f.write("| Rank | Strategia | Prob Successo | Exp. Value | Efficienza |\n")
            f.write("| :--- | :--- | :--- | :--- | :--- |\n")
            
            for i, s in enumerate(strategies):
                e = s['eval']
                f.write(f"| {i+1} | **{s['name']}** | {e['prob_success']:.1f}% | ${e['expected_value']:.2f} | **{e['efficiency']:.2f}** |\n")
            
            f.write("\n--- \n*Analisi basata sulla simulazione di 2000 percorsi probabilistici.*")
            
            f.write("\n--- \n*Analisi basata sui canoni di Sheldon Natenberg. Verità Fisica vs Bit di Opzioni.*")
            
        print(f" [OK] Report Natenberg generato: {report_path}")

if __name__ == "__main__":
    ticker = sys.argv[1] if len(sys.argv) > 1 else "NVDA"
    weaponizer = SenecaNatenbergWeaponizer(ticker)
    strats = weaponizer.weaponize(seneca_score=8.5)
    weaponizer.generate_intelligence_report(strats)
