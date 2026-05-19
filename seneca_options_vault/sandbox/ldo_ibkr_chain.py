# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')
from ib_insync import IB, Stock, Option
from datetime import date

ib = IB()
try:
    ib.connect('127.0.0.1', 7496, clientId=18, timeout=8)
    print(f"Connesso!\n")

    # Dati DIFFERITI gratuiti (15-20 min ritardo) — nessun costo
    ib.reqMarketDataType(3)
    print("Modalita' dati: DIFFERITI (gratuiti)\n")

    ldo = Stock('LDO', 'BVME', 'EUR')
    ib.qualifyContracts(ldo)

    cp = 56.31  # chiusura precedente
    exp = '20260514'  # 14 Maggio 2026 (34 giorni)
    
    # Strikes OTM zone: 44-58 EUR (da delta ~0.05 a ~0.45)
    strikes_target = [44.0, 45.0, 46.0, 47.0, 48.0, 49.0, 50.0, 51.0, 52.0, 53.0, 54.0, 55.0, 56.0, 57.0, 58.0]
    
    # IDEM
    puts = [Option('LDO', exp, s, 'P', 'IDEM') for s in strikes_target]
    ib.qualifyContracts(*puts)
    
    # Richiedo snapshot prezzi
    tickers = []
    for p in puts:
        td = ib.reqMktData(p, '', True, False)  # snapshot=True
        tickers.append((td, p))
    
    ib.sleep(4)
    
    print(f"--- PUT OPTIONS LDO | IDEM | Scadenza {exp} | Spot EUR {cp:.2f} ---")
    print(f"{'Strike':>8} {'Bid':>8} {'Ask':>8} {'Mid':>8} {'IV%':>7} {'Delta':>8} {'OI':>6}")
    print("-" * 58)
    
    for td, ctr in tickers:
        bid = td.bid if td.bid and td.bid > 0 else 0
        ask = td.ask if td.ask and td.ask > 0 else 0
        mid = round((bid + ask) / 2, 3)
        greeks = td.modelGreeks
        iv = round(greeks.impliedVol * 100, 1) if greeks and greeks.impliedVol else '-'
        delta = round(greeks.delta, 3) if greeks and greeks.delta else '-'
        oi = td.openInterest if hasattr(td, 'openInterest') and td.openInterest and td.openInterest > 0 else '-'
        print(f"{ctr.strike:>8.1f} {bid:>8.3f} {ask:>8.3f} {mid:>8.3f} {str(iv)+'%':>7} {str(delta):>8} {str(oi):>6}")

    ib.disconnect()

except Exception as e:
    print(f"Errore: {e}")
    try: ib.disconnect()
    except: pass
