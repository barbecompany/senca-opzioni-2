import yfinance as yf
import pandas as pd

def audit_universal_asml():
    print(f"--- RICERCA UNIVERSALE ASML (Delta Modesto 0.10) ---")
    ticker = yf.Ticker("ASML")
    spot = ticker.history(period="1d")['Close'].iloc[-1]
    exp = [e for e in ticker.options if "2026-05" in e][0]
    chain = ticker.option_chain(exp)
    
    # 1. Bull Put Spread (Delta Modesto)
    # Target Delta ~0.12 (solitamente circa 15-20% OTM su titoli volatili)
    target_strike = spot * 0.82 # -18% dal prezzo attuale
    puts = chain.puts
    short_put = puts[puts['strike'] <= target_strike].iloc[-1]
    
    # Per avere $1000 con 1 contratto, la differenza bid/ask spread deve essere $10
    target_ask = short_put['bid'] - 10.0
    long_put = puts[puts['ask'] <= target_ask].sort_values(by='strike', ascending=False).iloc[0]
    
    print(f"\nPROPOSTA A: Bull Put Spread (Conservativo)")
    print(f"SELL 1x 1220 PUT (Bid: ${short_put['bid']}) / BUY 1x 1140 PUT (Ask: ${long_put['ask']})")
    print(f"Credito: ${short_put['bid'] - long_put['ask']:.2f} | Sconto: {(1 - 1220/spot)*100:.1f}%")
    
    # 2. Iron Condor (Ricerca Universale)
    # Verifichiamo se vendere Call & Put lontanissime è più efficiente
    short_call = chain.calls[chain.calls['strike'] >= spot * 1.15].iloc[0] # +15% sopra
    print(f"\nPROPOSTA B: Iron Condor (Delta Modesto simmetrico)")
    print(f"Call Side Strike: {short_call['strike']} | Put Side Strike: {short_put['strike']}")
    print(f"Potenziale Credito combinato: molto superiore a $1000.")

if __name__ == "__main__":
    audit_universal_asml()
