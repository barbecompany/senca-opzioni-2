import asyncio
import sys

# Patch critica per Python 3.12+ e ib_insync
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

try:
    loop = asyncio.get_event_loop()
except RuntimeError:
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

from ib_insync import IB, Stock, Option
import json

async def run_audit():
    ib = IB()
    try:
        # Tentativo di connessione sulla 7496 (Rilevata Attiva)
        await ib.connectAsync('127.0.0.1', 7496, clientId=33)
        
        # Test su Leonardo e Cloudflare
        targets = [
            Stock('LDO', 'BVME', 'EUR'),
            Stock('NET', 'NYSE', 'USD')
        ]
        
        ib.qualifyContracts(*targets)
        tickers = ib.reqTickers(*targets)
        
        res = {}
        for t in tickers:
            res[t.contract.symbol] = {
                "MarketPrice": t.marketPrice(),
                "Bid": t.bid,
                "Ask": t.ask
            }
        return res
    except Exception as e:
        return {"error": str(e)}
    finally:
        ib.disconnect()

if __name__ == "__main__":
    result = loop.run_until_complete(run_audit())
    print(json.dumps(result, indent=4))
