import json
from pathlib import Path
from datetime import datetime
import numpy as np

class SenecaDataBridge:
    """
    SENECA v50.0 - QUANTITATIVE DATA BRIDGE
    Inietta i dati finanziari "freddi" nel Vault di Obsidian per nutrire il Cervello Neurale.
    """
    def __init__(self, vault_path="c:/Users/nicco/Desktop/seneca/obsidian_vault"):
        self.vault_path = Path(vault_path)
        self.state_file = self.vault_path / "SENECA_Active_State.md"

    def push_state(self, ticker_data_list):
        """Prende una lista di dati audit e crea la nota di stato globale."""
        content = "---\n"
        content += "type: SENECA_State\n"
        content += f"last_updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        content += "---\n\n"
        content += "# 🔋 Stato Attivo del Mercato (Physics)\n\n"
        
        content += "| Ticker | Merton Status | CCC (Days) | Net Yield | Skew | IV Rank |\n"
        content += "| :--- | :--- | :--- | :--- | :--- | :--- |\n"
        
        for data in ticker_data_list:
            t = data['Ticker']
            m = data['Sentry']['Merton']['Status']
            c = data['Sentry']['CCC'].get('CCC', 0) if isinstance(data['Sentry']['CCC'], dict) else data['Sentry']['CCC']
            y = data['Sentry']['Net_Yield'].get('Real_Yield_Pct', 0)
            # Mocked Greeks for the bridge
            s = 1.35 if t == "ASML" else 1.0
            iv = 65 if t == "ASML" else 25
            
            content += f"| [[{t}]] | {m} | {c:.1f} | {y:.1f}% | {s:.2f} | {iv} |\n"
            
        content += "\n\n> [!NOTE]\n"
        content += "> Questa nota viene aggiornata automaticamente da SENECA prima di ogni ciclo di analisi.\n"
        content += "> Il Cervello Neurale usa questi dati per calibrare la fisica delle strategie.\n"
        
        self.state_file.write_text(content, encoding='utf-8')
        print(f"--- Data Bridge: Stato iniettato in {self.state_file} ---")

if __name__ == "__main__":
    # Test rapido
    bridge = SenecaDataBridge()
    # Mock data structure matching SenecaAnalysis output
    test_data = [{
        'Ticker': 'ASML',
        'Sentry': {
            'Merton': {'Status': 'ROBUST ✅'},
            'CCC': 221.1,
            'Net_Yield': {'Real_Yield_Pct': 61.0}
        }
    }]
    bridge.push_state(test_data)
