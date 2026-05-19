import numpy as np
import yfinance as yf
import sys

def run_mcts_simulation(ticker, current_price, target_strike, trade_type="CALL", days=30):
    """
    Skill #2: Monte Carlo Tree Search (MCTS) per Options Trading.
    Simula 10.000 universi paralleli basati su storicità e shock casuali estremi.
    Valutiamo la percentuale esatta di scenari in cui la trade scende sotto la soglia critica.
    """
    print(f"\n[🌳 MCTS REASONER] Avvio Simulazione 10.000 Branches per {ticker}")
    print(f"  - Profilo: Strike {target_strike} ({trade_type}), Scadenza {days} giorni.")

    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="1y")
        if hist.empty: return False, 0.0

        returns = hist['Close'].pct_change().dropna()
        mu = returns.mean()
        vol = returns.std()
        
        # MCTS Pathing parameters
        dt = 1
        steps = days
        simulations = 10000
        
        # Shock Generator (Simulazione Tail Risk: Eventi a cigno nero)
        # Inseriamo un 5% di probabilità in ogni branch di subire uno shock esagerato
        shock_chance = 0.05
        
        # Precompute Brownian motion with Numpy matrix (Simulazioni MCTS MonteCarlo)
        Z = np.random.standard_normal((simulations, steps))
        
        # Apply shocks
        shocks = np.where(np.random.rand(simulations, steps) < shock_chance, 
                          np.random.normal(-0.15, 0.05, (simulations, steps)), 0)
        
        # Log-Normal Pricing
        daily_returns = np.exp((mu - 0.5 * vol**2) * dt + vol * np.sqrt(dt) * Z + shocks)
        price_paths = np.zeros_like(daily_returns)
        price_paths[:, 0] = current_price
        
        for t in range(1, steps):
            price_paths[:, t] = price_paths[:, t-1] * daily_returns[:, t]
            
        final_prices = price_paths[:, -1]
        
        # Logica di Sopravvivenza:
        if trade_type == "CALL":
            # Perdere soldi: Se a scadenza il prezzo è sotto lo strike
            survived = np.sum(final_prices >= target_strike)
        else: # PUT
            survived = np.sum(final_prices <= target_strike)
            
        win_rate = (survived / simulations) * 100
        print(f"  --> [MCTS OUTCOME]: Win Rate = {win_rate:.2f}% (Rami Favorevoli: {survived}/10000)")
        
        # Requisito Invalicabile: 98% Win Rate
        if win_rate >= 98.0:
            print(f"  --> [🟢 MCTS VETO PASSED] L'Operazione garantisce la soglia Invariante.")
            return True, win_rate
        else:
            print(f"  --> [🔴 MCTS VETO FAILED] {10000-survived} scenari generano rischio rovina.")
            # Calcolo the Worst Branch (Ramo di fallimento più probabile in caso di veto)
            worst_price = np.percentile(final_prices, 1) # 1st percentile
            print(f"  --> [FATAL BRANCH] In un universo, il prezzo collassa/esplode a ${worst_price:.2f}.")
            return False, win_rate

    except Exception as e:
        print(f" [MCTS ERROR] Simulazione fallita: {e}")
        return False, 0.0

if __name__ == "__main__":
    run_mcts_simulation("NVDA", 110.0, 100.0, "CALL", 30)
