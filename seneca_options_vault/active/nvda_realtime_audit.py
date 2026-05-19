import asyncio
import sys
import json

# STEP 1: Creazione preventiva del loop e settaggio policy
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

# STEP 2: Importazioni che dipendono dal loop
from ib_insync import IB, Stock, Option

async def fetch_nvda_data():
    ib = IB()
    try:
        # Tentativo su porta 7496 
        await ib.connectAsync('127.0.0.1', 7496, clientId=99, timeout=5)
        
        if not ib.isConnected():
            return {"error": "Connection timed out. Check if TWS/Gateway is open."}

        nvda = Stock('NVDA', 'SMART', 'USD')
        await ib.qualifyContractsAsync(nvda)
        
        # Opzioni Collar Giugno 2026
        expiry = '20260619'
        p185 = Option('NVDA', expiry, 185, 'P', 'SMART', currency='USD')
        c200 = Option('NVDA', expiry, 200, 'C', 'SMART', currency='USD')
        
        await ib.qualifyContractsAsync(p185, c200)
        
        # Richiesta Tickers
        tickers = ib.reqTickers(nvda, p185, c200)
        await asyncio.sleep(2) 
        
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
    result = loop.run_until_complete(fetch_nvda_data())
    print(json.dumps(result, indent=4))
