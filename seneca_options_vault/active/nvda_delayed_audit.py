import asyncio
import sys
import json

# STEP 1: Loop e policy
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

# STEP 2: Import
from ib_insync import IB, Stock, Option

async def fetch_delayed():
    ib = IB()
    try:
        await ib.connectAsync('127.0.0.1', 7496, clientId=100, timeout=10)
        
        if not ib.isConnected():
            return {"error": "IBKR TWS non raggiungibile sulla porta 7496."}

        # Commutazione su dati ritardati (Market Data Type 3)
        # Questo sblocca i dati se non hai l'abbonamento live o se l'API è limitata
        ib.reqMarketDataType(3) 

        nvda = Stock('NVDA', 'SMART', 'USD')
        await ib.qualifyContractsAsync(nvda)
        
        expiry = '20260619'
        p185 = Option('NVDA', expiry, 185, 'P', 'SMART', currency='USD')
        c200 = Option('NVDA', expiry, 200, 'C', 'SMART', currency='USD')
        
        await ib.qualifyContractsAsync(p185, c200)
        
        # Richiesta Tickers
        tickers = ib.reqTickers(nvda, p185, c200)
        await asyncio.sleep(3) 
        
        res = {
            "NVDA_Price": tickers[0].marketPrice(),
            "Put_185": {"Bid": tickers[1].bid, "Ask": tickers[1].ask, "Last": tickers[1].last},
            "Call_200": {"Bid": tickers[2].bid, "Ask": tickers[2].ask, "Last": tickers[2].last}
        }
        return res
    except Exception as e:
        return {"error": str(e)}
    finally:
        ib.disconnect()

if __name__ == "__main__":
    result = loop.run_until_complete(fetch_delayed())
    print(json.dumps(result, indent=4))
