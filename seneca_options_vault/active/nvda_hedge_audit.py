import asyncio
import sys

# Patch preventiva per il loop
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

# Ora importiamo ib_insync
from ib_insync import IB, Stock, Option
import json

async def scan():
    ib = IB()
    try:
        # Tentativo su porte comuni
        for port in [7496, 7497, 4001]:
            try:
                await ib.connectAsync('127.0.0.1', port, clientId=77, timeout=2)
                if ib.isConnected(): break
            except: continue
            
        if not ib.isConnected():
            print(json.dumps({"error": "No IBKR connection found."}))
            return

        nvda = Stock('NVDA', 'SMART', 'USD')
        await ib.qualifyContractsAsync(nvda)
        
        # Scadenza Giugno 19, 2026
        expiry = '20260619'
        strikes = [165, 175, 180, 185, 210]
        
        contracts = []
        for s in strikes:
            contracts.append(Option('NVDA', expiry, s, 'P', 'SMART', currency='USD'))
            contracts.append(Option('NVDA', expiry, s, 'C', 'SMART', currency='USD'))
        
        await ib.qualifyContractsAsync(*contracts)
        tickers = ib.reqTickers(*contracts)
        
        # Sottostante
        u_ticker = ib.reqTickers(nvda)[0]
        
        res = {"Underlying": u_ticker.marketPrice(), "Options": {}}
        for t in tickers:
            key = f"{t.contract.right}_{t.contract.strike}"
            res["Options"][key] = {
                "Bid": t.bid,
                "Ask": t.ask,
                "Delta": t.modelGreeks.delta if t.modelGreeks else "N/A"
            }
        print(json.dumps(res, indent=4))
    except Exception as e:
        print(json.dumps({"error": str(e)}))
    finally:
        ib.disconnect()

if __name__ == "__main__":
    loop.run_until_complete(scan())
