import yfinance as yf
import pandas as pd

def find_smart_income_asml():
    ticker = yf.Ticker("ASML")
    spot = ticker.history(period="1d")['Close'].iloc[-1]
    exp = [e for e in ticker.options if "2026-05" in e][0]
    chain = ticker.option_chain(exp)
    puts = chain.puts
    calls = chain.calls
    
    print(f"ASML Spot: ${spot:.2f}")

    # 1. Trova Put con Delta ~0.10 (Stima: dist ~15-20%)
    # In assenza di delta reale, usiamo la distanza e l'IV
    target_put_strike = spot * 0.85 # -15%
    short_put = puts[puts['strike'] <= target_put_strike].iloc[-1]
    
    # 2. Trova Call con Delta ~0.10 (Stima: dist ~15%)
    target_call_strike = spot * 1.15 # +15%
    short_call = calls[calls['strike'] >= target_call_strike].iloc[0]
    
    print(f"\nPremi Estratti (Delta Modesto):")
    print(f"Put {short_put['strike']} Bid: ${short_put['bid']}")
    print(f"Call {short_call['strike']} Bid: ${short_call['bid']}")
    
    # Calcolo Strategia A: Bull Put Spread (2 contratti per arrivare a 1000 se delta è basso)
    # Se Bid è $8, con 2 contratti e protezione a $3, abbiamo 1000.
    
    # Calcolo Strategia B: Iron Condor (1 solo contratto)
    # Vendendo la 1250 Put e la 1700 Call, incassiamo entrambi i premi con 1 solo margine.
    ic_credit = (short_put['bid'] * 0.8) + (short_call['bid'] * 0.8) # Stima conservativa
    print(f"\nTest Iron Condor 1 Accordo:")
    print(f"Incasso potenziale: ${ic_credit * 100:.2f}")

if __name__ == "__main__":
    find_smart_income_asml()
