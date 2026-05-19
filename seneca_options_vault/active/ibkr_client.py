import json
import os
import time
import asyncio

# Hotfix per versioni Python >3.10 (Fix RuntimeError event loop)
try:
    asyncio.get_running_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

from ib_insync import IB

def connect_to_ib(client_id=1):
    ib = IB()
    # TWS Live: 7496, TWS Paper: 7497
    # IB Gateway Live: 4001, IB Gateway Paper: 4002
    ports = [7497, 7496, 4001, 4002]
    
    for port in ports:
        try:
            print(f"Tentativo di connessione alla porta {port}...")
            # timeout corto per iterare rapidamente
            ib.connect('127.0.0.1', port, clientId=client_id, timeout=2)
            print(f"Connesso con successo alla porta {port}")
            return ib
        except Exception as e:
            continue
            
    print("Errore: Impossibile connettersi ad alcuna porta IBKR.")
    print("Per favore, assicurati che:")
    print("1. TWS o IB Gateway sia aperto e tu abbia effettuato l'accesso.")
    print("2. Nelle Impostazioni > API > Settings, l'opzione 'Enable ActiveX and Socket Clients' sia spuntata.")
    return None

def fetch_portfolio(ib):
    print("\nScaricamento informazioni conto...")
    
    # Esegue una piccola attesa affinché i dati del conto vengano popolati
    ib.sleep(1)
    
    account_values = ib.accountValues()
    if not account_values:
        # A volte richiede una chiamata esplicita per attivare la sottoscrizione
        print("Richiesta aggiornamenti account...")
        ib.reqAccountUpdates(True)
        ib.sleep(2)
        account_values = ib.accountValues()
    
    # Estraiamo net liquidation
    net_liquidation = next((v.value for v in account_values if v.tag == 'NetLiquidation'), "N/A")
    avail_funds = next((v.value for v in account_values if v.tag == 'AvailableFunds'), "N/A")
    total_cash = next((v.value for v in account_values if v.tag == 'TotalCashValue'), "N/A")
    
    print(f"Net Liquidation Value: {net_liquidation}")
    print(f"Available Funds: {avail_funds}")
    print(f"Total Cash: {total_cash}")
    
    print("\nScaricamento posizioni...")
    positions = ib.positions()
    
    pos_data = []
    print("\nRichiesta dati di mercato in tempo reale (o delayed) per le posizioni...")
    try:
        ib.reqMarketDataType(3)  # Richiede dati ritardati se i live non sono disponibili (evita eccezioni bloccanti)
    except Exception:
        pass
        
    pos_data = []
    print("\n--- POSIZIONI ATTUALI E PREZZI ---")
    tickers_dict = {}
    
    for pos in positions:
        contract = pos.contract
        symbol = contract.symbol
        sec_type = contract.secType
        qty = pos.position
        avg_cost = pos.avgCost
        
        # Qualifica il contratto e richiedi MktData
        ib.qualifyContracts(contract)
        ticker = ib.reqMktData(contract, '', False, False)
        tickers_dict[contract.conId] = ticker
        
        detail = {
            "Symbol": symbol,
            "Type": sec_type,
            "Quantity": qty,
            "AvgCost": avg_cost,
        }
        
        if sec_type == 'OPT':
            detail["Right"] = contract.right
            detail["Strike"] = contract.strike
            detail["Expiry"] = contract.lastTradeDateOrContractMonth
            detail["Multiplier"] = contract.multiplier
            
        # Temporaneamente salviamo il conId per matcharlo dopo
        detail["_conId"] = contract.conId 
        pos_data.append(detail)
    
    # Aspettiamo 2 secondi affinché IBKR popoli i dati (bid, ask, last, marketPrice)
    print("In attesa dei prezzi...")
    ib.sleep(2)
    
    for pd_item in pos_data:
        con_id = pd_item.pop("_conId")
        ticker = tickers_dict[con_id]
        
        # Tentativi di prendere il prezzo migliore disponibile
        current_price = ticker.marketPrice()
        if str(current_price) == 'nan':
            current_price = ticker.last if str(ticker.last) != 'nan' else ticker.close
            
        pd_item["CurrentPrice"] = current_price if str(current_price) != 'nan' else "N/A"
        
        if pd_item["Type"] == 'OPT':
            print(f"{pd_item['Symbol']} {pd_item['Expiry']} {pd_item['Strike']}{pd_item['Right']} | Qty: {pd_item['Quantity']} | AvgCost: {pd_item['AvgCost']:.2f} | Px Attuale: {pd_item['CurrentPrice']}")
        else:
            print(f"{pd_item['Symbol']} ({pd_item['Type']}) | Qty: {pd_item['Quantity']} | AvgCost: {pd_item['AvgCost']:.2f} | Px Attuale: {pd_item['CurrentPrice']}")
    
    return {
        "account": {
            "netLiquidation": net_liquidation,
            "availableFunds": avail_funds,
            "totalCash": total_cash
        },
        "positions": pos_data
    }

def main():
    print("SENECA DATA EXTRATOR v1.0")
    print("-------------------------")
    ib = connect_to_ib()
    if not ib:
        return
        
    try:
        data = fetch_portfolio(ib)
        
        # Save to JSON for Seneca to easily read later
        output_file = "portfolio_data.json"
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=4)
            
        print(f"\nDati esportati con successo in {output_file}")
        
    except Exception as e:
        print(f"\nErrore durante il recupero dei dati: {e}")
    finally:
        ib.disconnect()
        print("Disconnesso da IBKR.")

if __name__ == "__main__":
    main()
