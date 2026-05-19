import yfinance as yf
from datetime import datetime
import pandas as pd

def get_options_data(symbol, target_strike_percent):
    print(f"\n--- Estrazione Option Chain Reale: {symbol} ---")
    ticker = yf.Ticker(symbol)
    spot = ticker.history(period="1d")['Close'].iloc[-1]
    print(f"Prezzo Spot ({symbol}): ${spot:.2f}")

    expirations = ticker.options
    # Cerchiamo l'opzione più vicina al 15 Maggio 2026
    target_exp = None
    for exp in expirations:
        if "2026-05" in exp or "2026-06" in exp:
            target_exp = exp
            break
            
    if not target_exp:
        # Fallback alla prossima più lontana se maggio non esiste (es. opzioni illiquide)
        target_exp = expirations[-1] if expirations else None
        
    if not target_exp:
        print(f"[{symbol}] Nessuna catena opzioni trovata.")
        return

    print(f"Scadenza selezionata: {target_exp}")
    chain = ticker.option_chain(target_exp)
    puts = chain.puts
    
    target_strike = spot * target_strike_percent
    
    # Trova lo strike immediatamente sotto al target_strike
    valid_puts = puts[puts['strike'] <= target_strike].sort_values(by='strike', ascending=False)
    
    if valid_puts.empty:
        print(f"[{symbol}] Nessuno strike trovato sotto {target_strike:.2f}")
        return
        
    best_put = valid_puts.iloc[0]
    strike = best_put['strike']
    bid = best_put['bid']
    ask = best_put['ask']
    iv = best_put['impliedVolatility']
    volume = best_put['volume']
    
    print(f"PUT | Strike: ${strike} | Bid: ${bid:.2f} | Ask: ${ask:.2f} | IV: {iv*100:.1f}% | Vol: {volume}")
    return bid

def main():
    print("SENECA FAI TE - DATA FETCHER (API Fallback via YFinance)\n")
    
    # 1. SLB (Target: 5% OTM)
    slb_bid = get_options_data("SLB", 0.95)
    if slb_bid:
        print(f" => Vendendo 10 contratti SLB, incasso reale stimato: ${slb_bid * 100 * 10:.2f}")
        
    # 2. CCJ (Target: 10% OTM)
    ccj_bid = get_options_data("CCJ", 0.90)
    if ccj_bid:
        print(f" => Vendendo 7 contratti CCJ, incasso reale stimato: ${ccj_bid * 100 * 7:.2f}")

    # 3. PANW (Target: Risk Reversal)
    panw_bid = get_options_data("PANW", 0.90)
    if panw_bid:
        print(f" => Sulla gamba Short Put vendendo 3 contratti PANW, incasso: ${panw_bid * 100 * 3:.2f}")

if __name__ == "__main__":
    main()
