import json
import asyncio
import threading

# Hotfix per versioni Python >3.10
try:
    asyncio.get_running_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

from ib_insync import IB, Stock, Option

def get_option_chain_data(symbol, exchange, expiry_month):
    ib = IB()
    ports = [7497, 7496, 4001, 4002]
    connected = False
    for port in ports:
        try:
            ib.connect('127.0.0.1', port, clientId=12, timeout=2)
            connected = True
            break
        except: continue
    
    if not connected:
        return {"error": "Connection failed to IBKR TWS/Gateway"}

    try:
        stock = Stock(symbol, exchange)
        ib.qualifyContracts(stock)
        
        # Prezzo attuale sottostante
        ticker = ib.reqMktData(stock)
        ib.sleep(2)
        price = ticker.marketPrice()
        
        return {
            "Symbol": symbol,
            "Price": price,
            "Status": "Connected",
            "Note": "Chain verification required manually for precise Greeks if liquidity is low"
        }
    except Exception as e:
        return {"error": str(e)}
    finally:
        ib.disconnect()

if __name__ == "__main__":
    # Test per i titoli chiave
    print(json.dumps(get_option_chain_data('LDO', 'BVME', '202605'), indent=4))
