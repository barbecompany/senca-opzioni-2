from ib_async import *
import pandas as pd
import asyncio
import sys
from utils import seneca

# SENECA MASTER BRIDGE v6.0 - THE ABSTRACTION UPDATE
# Now using settings.json and utils.py for global logic management.

async def get_rational_data_async():
    print("\n--- SENECA IBKR INTELLIGENT BRIDGE (v6.0) ---")
    
    ib = await seneca.connect_ibkr(clientId=170)
    if not ib:
        return
    
    try:
        # Force Market Data Type from settings or default to 3
        ib.reqMarketDataType(3)
        
        target_expiry = '20260619'
        targets = seneca.settings.get("targets", [])
        
        for config in targets:
            symbol = config['symbol']
            print(f"\nAUDIT: {symbol}...")
            
            contract = Stock(symbol, config['exchange'], config['currency'])
            await ib.qualifyContractsAsync(contract)
            
            # Fetch Delayed Tickers
            tickers = await ib.reqTickersAsync(contract)
            price = tickers[0].marketPrice()
            
            if pd.isna(price) or price <= 0:
                price = tickers[0].close
                if pd.isna(price) or price <= 0:
                    print(f"Attenzione: Prezzo non ricevuto per {symbol}.")
                    continue

            print(f"Prezzo {symbol}: {price}")
            seneca.log_action("BRIDGE", f"Retrieved spot price for {symbol}: {price}")

            # Get Options Grid
            params = await ib.reqSecDefOptParamsAsync(contract.symbol, '', contract.secType, contract.conId)
            if not params:
                continue
                
            chain = next((c for c in params if c.exchange == config['exchange']), params[0])
            
            if target_expiry not in chain.expirations:
                continue

            # Standard strikes
            low = price * 0.9
            high = price * 1.1
            strikes = [s for s in chain.strikes if low < s < high]
            
            contracts = [Option(symbol, target_expiry, s, right, config['exchange']) for s in strikes for right in ['P', 'C']]
            contracts = await ib.qualifyContractsAsync(*contracts)
            tickers = await ib.reqTickersAsync(*contracts)
            
            data = []
            for t in tickers:
                g = seneca.format_greeks(t.modelGreeks)
                data.append({
                    'Strike': t.contract.strike,
                    'Right': t.contract.right,
                    'Bid': t.delayedBid if t.delayedBid > 0 else t.bid,
                    'Ask': t.delayedAsk if t.delayedAsk > 0 else t.ask,
                    'Delta': g['delta']
                })
            
            if data:
                print(f"\n--- {symbol} GRID ---")
                print(pd.DataFrame(data).sort_values(by=['Right', 'Strike']).to_string(index=False))

    except Exception as e:
        print(f"Errore Bridge: {e}")
    finally:
        ib.disconnect()
        print("\nDisconnected.")

if __name__ == '__main__':
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    asyncio.run(get_rational_data_async())
