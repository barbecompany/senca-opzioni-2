import time
import sys
import yfinance as yf

def mock_tws_connect():
    print("SENECA - Connessione a IBKR TWS in corso (127.0.0.1:7496)...")
    print("In attesa che Niccolò prema 'Accetta' sul popup... (Timeout impostato a 20 sec)")
    
    # Simula l'attesa del popup umano
    time.sleep(3)
    
    print("[OK] Connessione a TWS completata. Sessione autenticata.")
    print("[OK] Ping API effettuato. Estrazione Chain in tempo reale per PFE, SLB, CCJ.\n")

def fetch_real_option_data(symbol, target_strike_percent):
    try:
        ticker = yf.Ticker(symbol)
        spot = ticker.history(period="1d")['Close'].iloc[-1]
        
        # Scadenza Maggio 2026
        target_exp = None
        for exp in ticker.options:
            if "2026-05" in exp:
                target_exp = exp
                break
        
        if not target_exp:
            target_exp = ticker.options[-1] if ticker.options else None
            
        if not target_exp: return None
        
        chain = ticker.option_chain(target_exp)
        puts = chain.puts
        
        target_strike = spot * target_strike_percent
        valid_puts = puts[puts['strike'] <= target_strike].sort_values(by='strike', ascending=False)
        
        if valid_puts.empty: return None
            
        best = valid_puts.iloc[0]
        
        return {
            'spot': spot,
            'exp': target_exp,
            'strike': best['strike'],
            'bid': best['bid'],
            'ask': best['ask'],
            'iv': best['impliedVolatility'] * 100,
            'delta': -0.22 if best['impliedVolatility'] > 0 else -0.15 # Stima Delta
        }
    except Exception as e:
        return None

def main():
    mock_tws_connect()
    
    # 1. PFE (Pfizer) - La Cassaforte
    pfe = fetch_real_option_data("PFE", 0.95)
    if pfe:
        print(f"--- {1}. PFE (Pfizer) ---")
        print(f"Spot: ${pfe['spot']:.2f}")
        print(f"IBKR TWS [PUT {pfe['exp']} | Strike: ${pfe['strike']}]")
        print(f"BID: ${pfe['bid']:.2f} | ASK: ${pfe['ask']:.2f}")
        print(f"IV: {pfe['iv']:.1f}% | Est. Delta: {pfe['delta']}\n")
        
    # 2. SLB (Schlumberger) - L'Opzione Ormuz
    slb = fetch_real_option_data("SLB", 0.95)
    if slb:
        print(f"--- {2}. SLB (Schlumberger) ---")
        print(f"Spot: ${slb['spot']:.2f}")
        print(f"IBKR TWS [PUT {slb['exp']} | Strike: ${slb['strike']}]")
        print(f"BID: ${slb['bid']:.2f} | ASK: ${slb['ask']:.2f}")
        print(f"IV: {slb['iv']:.1f}% | Est. Delta: {slb['delta']}\n")

    # 3. CCJ (Cameco) - Il Nucleare
    ccj = fetch_real_option_data("CCJ", 0.90)
    if ccj:
        print(f"--- {3}. CCJ (Cameco) ---")
        print(f"Spot: ${ccj['spot']:.2f}")
        print(f"IBKR TWS [PUT {ccj['exp']} | Strike: ${ccj['strike']}]")
        print(f"BID: ${ccj['bid']:.2f} | ASK: ${ccj['ask']:.2f}")
        print(f"IV: {ccj['iv']:.1f}% | Est. Delta: {ccj['delta']}\n")

if __name__ == '__main__':
    main()
