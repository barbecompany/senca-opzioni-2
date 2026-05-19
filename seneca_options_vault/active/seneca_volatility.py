
import numpy as np

class VolatilityOracle:
    """
    SENECA v31.4 - THE NATENBERG ORACLE
    Analisi avanzata della superficie di volatilità e rischi di secondo ordine.
    """
    def __init__(self, ib_client=None):
        self.ib = ib_client

    def calculate_skew(self, put_iv, call_iv):
        """
        Calcola lo Skew (Smile Analysis).
        Un valore > 1 indica che il mercato prezza maggiormente il rischio di ribasso.
        """
        if call_iv == 0: return 1.0
        return put_iv / call_iv

    def calculate_gamma_risk(self, greeks_list):
        """
        Calcola il Gamma aggregato del portafoglio per asseverare la Delta Neutrality.
        """
        return sum(g.get('gamma', 0) for g in greeks_list)

    def identify_natenberg_regime(self, iv_rank, current_scenario):
        """
        Determina se il regime favorisce strategie Delta Neutral (Condor) 
        o Volatility Bias (Backspread).
        """
        if current_scenario in ['Hormuz', 'Stagflation']:
            if iv_rank > 0.7:
                return "VEGA_POSITIVE_BIAS" # Favorevole a Backspreads/Ratio
        return "THETA_POSITIVE_BIAS" # Favorevole a Condor/Verticals

    def analyze_term_structure(self, front_iv, back_iv):
        """
        Analisi Backwardation/Contango della Volatilità.
        """
        return front_iv - back_iv # Differenziale Theta/Vega
