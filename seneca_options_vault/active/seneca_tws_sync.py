from ib_insync import IB, util
import sys

# CONFIGURATION
TWS_HOST = '127.0.0.1'
TWS_PORT = 7496
CLIENT_ID = 66

def sovereign_detailed_recon():
    """
    SENECA DETAILED RECON v6.2
    Estrae i contratti completi (incluse Opzioni) e i saldi istituzionali.
    """
    ib = IB()
    print("-" * 60)
    print(f"  SENECA DETAILED RECON v6.2 (Python 3.11) | Port {TWS_PORT}")
    print("-" * 60)

    try:
        ib.connect(TWS_HOST, TWS_PORT, clientId=CLIENT_ID, timeout=10)
        
        if ib.isConnected():
            print("[OK] NESSO ATTIVO. Estrazione metadati complessi...")

            # 1. ACCOUNT SUMMARY
            summary = ib.accountSummary()
            print("\n[ACCOUNT METRICS]")
            for item in summary:
                if item.tag in ['NetLiquidation', 'TotalCashValue', 'BuyingPower']:
                    print(f"  - {item.tag}: {item.value} {item.currency}")

            # 2. POSITIONS (With Options Logic)
            print("\n[NODE INVENTORY]")
            positions = ib.positions()
            if not positions:
                print("  - Nessuna posizione rilevata.")
            else:
                for p in positions:
                    c = p.contract
                    if c.secType == 'OPT':
                        # Formato: SYMBOL EXPIRY STRIKE RIGHT
                        node_desc = f"OPT {c.localSymbol} ({c.right} @ {c.strike} | Exp: {c.lastTradeDateOrContractMonth})"
                    else:
                        node_desc = f"{c.secType} {c.symbol} ({c.currency})"
                    
                    print(f"  - Node {node_desc}: Qty {p.position} | AvgCost {round(p.avgCost, 2)}")

            # 3. NEWS Providers
            print("\n[ORACLE DATA FEEDS]")
            news = ib.reqNewsProviders()
            for n in news:
                print(f"  - {n.code}: {n.name}")

            print("\n[SUCCESS] Reconnaissance completata.")
        else:
            print("[ERR] Connessione fallita.")

    except Exception as e:
        print(f"[ERR] Fallimento: {e}")
    finally:
        if ib.isConnected():
            ib.disconnect()
        print("-" * 60)

if __name__ == "__main__":
    sovereign_detailed_recon()
