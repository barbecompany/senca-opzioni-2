import yfinance as yf
import pandas as pd

t = yf.Ticker("CME")
cp = t.history(period="1d")['Close'].iloc[-1]
print(f"CME Prezzo attuale: ${cp:.2f}")

# Info generali
info = t.info
iv = info.get('impliedVolatility', None)
print(f"IV implicita annua: {iv}")

# Prossime scadenze disponibili
print("\nScadenze disponibili:")
print(t.options[:8])

# Prendiamo la chain del mese prossimo (~30-45 giorni)
exp = t.options[1] if len(t.options) > 1 else t.options[0]
print(f"\nScadenza selezionata: {exp}")

chain = t.option_chain(exp)
puts = chain.puts[['strike','bid','ask','impliedVolatility','openInterest','volume']].copy()
puts['mid'] = ((puts['bid'] + puts['ask']) / 2).round(2)

# Filtro: strike tra 250 e 295 (OTM zone)
puts_otm = puts[(puts['strike'] >= 250) & (puts['strike'] <= 295)].sort_values('strike', ascending=False)
print("\n--- PUT OPTIONS CME (OTM zone) ---")
print(puts_otm.to_string(index=False))
