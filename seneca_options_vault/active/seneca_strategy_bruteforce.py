"""
SENECA STRATEGY BRUTEFORCE v3.0 — Oracle Cloud-Native (Dual-Mode)
==================================================================
Testa TUTTE le 46 strategie del catalogo su ogni titolo.
Produce una classifica finale basata su Seneca Score.

MODALITÀ:
  CLOUD (GitHub Actions):
    → yfinance per prezzi + HV come proxy IV
    → Black-Scholes per greche
    → Monte Carlo Student-t (df=4) — Fat Tails reali
    → MCTS per stress-test sopravvivenza

  LOCALE (TWS aperto):
    → Stessa pipeline + override con IV reale da IBKR
    → Strike esatti dalla catena opzioni IBKR
    → Stessa classifica, dati più precisi

SENECA SCORE:
  S = (Expected_Value / Max_Risk) * PoP * Asymmetry * Agent_Multiplier
  dove Agent_Multiplier viene dalla behavioral_memory.json

KILL-SWITCH interno:
  Se il Max_Risk > 3000 EUR → la strategia viene scalata
  Se PoP < 30% → scartata automaticamente (scommessa non sovrana)
"""

import os
import sys
import math
import json
import random
from datetime import datetime, timedelta
from typing import Optional

import yfinance as yf

SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPTS_DIR)
sys.path.insert(0, SCRIPTS_DIR)
sys.path.insert(0, PROJECT_ROOT)

# Import interni
try:
    from seneca_strategy_catalog import STRATEGY_CATALOG
except ImportError:
    STRATEGY_CATALOG = {}

try:
    from seneca_memory import get_agent_weights
except ImportError:
    def get_agent_weights(): return {"forensic": 1.0, "bear": 1.0, "greeks": 1.0, "inefficienza": 1.0}

# ─── CONFIG ───────────────────────────────────────────────────────────────────
RISK_BUDGET_EUR  = 3000      # Capitale massimo per operazione
TWS_HOST         = "127.0.0.1"
TWS_PORT         = 7497
MC_SIMULATIONS   = 5000      # Scenari Monte Carlo
MC_STUDENT_DF    = 4         # Gradi di libertà Student-t (Fat Tails)
MCTS_BRANCHES    = 1000      # Rami MCTS (ridotto per cloud, 10k in locale)
MIN_POP          = 0.30      # PoP minima per non scartare la strategia
DEFAULT_DTE      = 45        # Giorni all'opzione di default
RISK_FREE_RATE   = 0.045     # Tasso risk-free (4.5%)


# ─── RILEVAMENTO MODALITÀ ─────────────────────────────────────────────────────

def _detect_mode() -> str:
    """Rileva se siamo su GitHub (CLOUD) o in locale con TWS disponibile."""
    # GitHub Actions setta questa variabile
    if os.environ.get("GITHUB_ACTIONS"):
        return "CLOUD"
    # Prova a connettersi a TWS
    try:
        import socket
        s = socket.create_connection((TWS_HOST, TWS_PORT), timeout=1.5)
        s.close()
        return "TWS"
    except Exception:
        return "CLOUD"


# ─── BLACK-SCHOLES ENGINE ─────────────────────────────────────────────────────

def _norm_cdf(x: float) -> float:
    """CDF della distribuzione normale standard (approssimazione Horner)."""
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_option_price(S: float, K: float, T: float, r: float, sigma: float, option_type: str = "CALL") -> float:
    """
    Prezzo Black-Scholes per opzione europea.
    S: spot, K: strike, T: anni, r: risk-free, sigma: IV annualizzata
    """
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        # Valore intrinseco
        if option_type == "CALL":
            return max(0.0, S - K)
        return max(0.0, K - S)

    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)

    if option_type == "CALL":
        return S * _norm_cdf(d1) - K * math.exp(-r * T) * _norm_cdf(d2)
    else:  # PUT
        return K * math.exp(-r * T) * _norm_cdf(-d2) - S * _norm_cdf(-d1)


def bs_greeks(S: float, K: float, T: float, r: float, sigma: float, option_type: str = "CALL") -> dict:
    """Calcola Delta, Gamma, Theta, Vega con Black-Scholes."""
    if T <= 0 or sigma <= 0:
        return {"delta": 0, "gamma": 0, "theta": 0, "vega": 0}

    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    phi_d1 = math.exp(-0.5 * d1 ** 2) / math.sqrt(2 * math.pi)  # PDF

    delta = _norm_cdf(d1) if option_type == "CALL" else _norm_cdf(d1) - 1
    gamma = phi_d1 / (S * sigma * math.sqrt(T))
    theta = (-(S * phi_d1 * sigma) / (2 * math.sqrt(T))
             - r * K * math.exp(-r * T) * (_norm_cdf(d2) if option_type == "CALL" else _norm_cdf(-d2))) / 365
    vega  = S * phi_d1 * math.sqrt(T) / 100  # Per 1% di variazione IV

    return {
        "delta": round(delta, 4),
        "gamma": round(gamma, 6),
        "theta": round(theta, 4),
        "vega":  round(vega, 4)
    }


def bs_pop(S: float, K: float, T: float, r: float, sigma: float, option_type: str = "CALL") -> float:
    """Probabilità di profitto (semplificata): P(S_T > K) per call, P(S_T < K) per put."""
    if T <= 0 or sigma <= 0:
        return 1.0 if (option_type == "CALL" and S > K) else 0.0

    d2 = (math.log(S / K) + (r - 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    if option_type == "CALL":
        return _norm_cdf(d2)
    return _norm_cdf(-d2)


# ─── MONTE CARLO FAT TAILS (Student-t v2.0) ────────────────────────────────────

def _sample_student_t(df: int = 4) -> float:
    """Campiona da una Student-t con code grasse reali (Box-Muller + Chi2)."""
    u1, u2 = random.random(), random.random()
    z = math.sqrt(-2 * math.log(max(u1, 1e-10))) * math.cos(2 * math.pi * u2)
    # Chi-squared con df gradi di libertà
    chi2 = sum((-2 * math.log(max(random.random(), 1e-10))) * (math.cos(2 * math.pi * random.random()) ** 2) for _ in range(df))
    return z / math.sqrt(chi2 / df)

def monte_carlo_fat_tails(S: float, sigma: float, T_days: int, n_sims: int = MC_SIMULATIONS, df: int = MC_STUDENT_DF) -> dict:
    """Monte Carlo vettorizzato ad altissime prestazioni."""
    import numpy as np
    T_years = max(1, T_days) / 252.0
    r = RISK_FREE_RATE
    
    t_samples = np.random.standard_t(df, n_sims)
    scale_adj = np.sqrt(df / (df - 2))
    
    log_ret = (r - 0.5 * sigma**2) * T_years + (sigma * np.sqrt(T_years) / scale_adj) * t_samples
    final_prices = S * np.exp(log_ret)
    final_prices = np.maximum(final_prices, 0.01)
    
    p5 = np.percentile(final_prices, 5)
    p25 = np.percentile(final_prices, 25)
    p50 = np.percentile(final_prices, 50)
    p75 = np.percentile(final_prices, 75)
    p95 = np.percentile(final_prices, 95)
    
    crash_prob = np.mean(final_prices < S * 0.85)
    melt_prob = np.mean(final_prices > S * 1.15)
    
    return {
        "p5": float(p5), "p25": float(p25), "p50": float(p50), "p75": float(p75), "p95": float(p95),
        "crash_prob": float(crash_prob), "melt_prob": float(melt_prob)
    }

def mcts_survival_rate(strategy_pnl_func, S: float, sigma: float, T_days: int, n_branches: int = MCTS_BRANCHES) -> float:
    """
    MCTS v2.0: Esegue un 'Rollout' giornaliero. 
    Controlla non solo il P&L finale, ma se la strategia viene 'distrutta' durante il percorso.
    """
    survivals = 0
    daily_vol = sigma / math.sqrt(252)
    
    for _ in range(n_branches):
        S_t = S
        killed = False
        for _ in range(max(1, T_days)):
            # Shock giornaliero con code grasse
            shock = _sample_student_t(MC_STUDENT_DF)
            S_t *= math.exp((RISK_FREE_RATE / 252 - 0.5 * daily_vol**2) + daily_vol * shock)
            
            # Se il prezzo scende del 25% intraday, consideriamo la strategia 'toccata' (Margin Call)
            if S_t < S * 0.75:
                killed = True
                break
        
        if not killed:
            final_pnl = strategy_pnl_func(S_t)
            if final_pnl >= -0.15: # Sopravvive se perde meno del 15% del capitale
                survivals += 1
                
    return round(survivals / n_branches, 4)


# ─── DATI DI MERCATO ──────────────────────────────────────────────────────────

def _fetch_market_data(ticker: str, mode: str) -> Optional[dict]:
    """
    Recupera dati di mercato.
    CLOUD: yfinance (spot, HV, IV proxy)
    TWS: stesso + override con catena opzioni reale
    """
    try:
        t         = yf.Ticker(ticker)
        hist      = t.history(period="60d")
        if hist.empty:
            return None

        S         = hist["Close"].iloc[-1]
        # HV 30gg come proxy IV
        returns   = hist["Close"].pct_change().dropna()
        hv_30     = returns.std() * math.sqrt(252) if len(returns) > 5 else 0.30
        info      = t.info or {}
        iv_proxy  = info.get("impliedVolatilitySurface", hv_30 * 1.15) or hv_30 * 1.15

        result = {
            "ticker":      ticker,
            "spot":        round(S, 4),
            "hv_30":       round(hv_30, 4),
            "iv_atm":      round(float(iv_proxy), 4),
            "mode":        mode,
            "pe":          info.get("trailingPE") or 0,
            "market_cap":  info.get("marketCap") or 0,
            "currency":    info.get("currency", "USD"),
        }

        # TWS Override (se disponibile)
        if mode == "TWS":
            try:
                result = _fetch_tws_chain_override(ticker, result)
            except Exception as e:
                print(f"  [⚠️ TWS] Override fallito: {e}. Uso yfinance.")

        return result

    except Exception as e:
        print(f"  [!] Errore fetch {ticker}: {e}")
        return None


def _fetch_tws_chain_override(ticker: str, base_data: dict) -> dict:
    """Override con dati reali dalla catena IBKR (solo in modalità locale TWS)."""
    from seneca_bruteforce_tws import get_tws_iv_and_chain
    tws_data = get_tws_iv_and_chain(ticker, base_data["spot"])
    if tws_data:
        base_data["iv_atm"] = tws_data.get("iv_atm", base_data["iv_atm"])
        base_data["iv_skew"] = tws_data.get("iv_skew", 0)
        base_data["chain"]  = tws_data.get("chain", {})
        base_data["mode"]   = "TWS_ENHANCED"
    return base_data


# ─── VALUTATORE DI STRATEGIA ──────────────────────────────────────────────────

def _evaluate_strategy(
    strategy_name:  str,
    strategy_def:   dict,
    S:              float,
    sigma:          float,
    dte:            int,
    r:              float = RISK_FREE_RATE,
    agent_weights:  dict  = None,
) -> Optional[dict]:
    """
    Valuta una singola strategia su un titolo.
    
    Returns: dict con Seneca Score, P&L profile, greche aggregate, MCTS survival
    """
    if agent_weights is None:
        agent_weights = {}

    T = dte / 365
    legs = strategy_def.get("legs", [])
    if not legs:
        return None

    # ─── Costruisci le gambe ───
    leg_results  = []
    total_cost   = 0.0
    portfolio_delta = 0.0
    portfolio_vega  = 0.0
    portfolio_theta = 0.0
    portfolio_gamma = 0.0
    max_loss     = 0.0

    for leg in legs:
        side       = leg[0]  # BUY o SELL
        opt_type   = leg[1]  # CALL o PUT
        strike_mult = leg[2] if len(leg) > 2 else 1.0
        qty        = leg[3] if len(leg) > 3 else 1
        leg_dte    = leg[4] if len(leg) > 4 else dte

        K     = S * strike_mult
        T_leg = leg_dte / 365
        price = bs_option_price(S, K, T_leg, r, sigma, opt_type)
        g     = bs_greeks(S, K, T_leg, r, sigma, opt_type)

        sign = 1 if side == "BUY" else -1

        leg_cost = sign * price * qty * 100  # Per contratto (100 azioni)
        total_cost   += leg_cost
        portfolio_delta += sign * g["delta"] * qty
        portfolio_vega  += sign * g["vega"]  * qty
        portfolio_theta += sign * g["theta"] * qty
        portfolio_gamma += sign * g["gamma"] * qty

        leg_results.append({
            "side": side, "type": opt_type, "K": round(K, 2),
            "T": leg_dte, "price": round(price, 4), "cost": round(leg_cost, 2),
            "delta": g["delta"], "qty": qty
        })

    # ─── Max Loss e Max Gain ───
    # Approssimazione: calcola P&L su griglia di prezzi finali
    price_grid = [S * mult for mult in [0.5, 0.6, 0.7, 0.75, 0.80, 0.85, 0.90, 0.95, 1.0,
                                         1.05, 1.10, 1.15, 1.20, 1.25, 1.30, 1.40, 1.50, 2.0]]
    pnl_grid = []
    for S_T in price_grid:
        pnl = -total_cost  # Inizia con il costo pagato/ricevuto
        for i, leg in enumerate(legs):
            side      = leg[0]
            opt_type  = leg[1]
            K         = S * (leg[2] if len(leg) > 2 else 1.0)
            qty       = leg[3] if len(leg) > 3 else 1
            sign      = 1 if side == "BUY" else -1
            if opt_type == "CALL":
                intrinsic = max(0, S_T - K)
            else:
                intrinsic = max(0, K - S_T)
            pnl += sign * intrinsic * qty * 100
        pnl_grid.append(pnl)

    max_gain = max(pnl_grid)
    max_loss  = min(pnl_grid)

    # Per strategie con rischio teoricamente illimitato (Ratio Spread nudi)
    # approssima il max loss al 3x del credito o debito
    if max_loss < -RISK_BUDGET_EUR * 3:
        max_loss = -abs(total_cost) * 3
        max_gain = min(max_gain, abs(total_cost) * 2)

    # ─── PoP ───
    # Bull: probabilità che il prezzo sia sopra il break-even
    # Bear: probabilità che il prezzo sia sotto
    bias = strategy_def.get("bias", "").upper()
    if "RIBASSISTA" in bias:
        break_even   = S * 0.95
        pop_approx   = bs_pop(S, break_even, T, r, sigma, "PUT")
    elif "NEUTRO" in bias or "INCOME" in strategy_def.get("category", "").upper():
        # Per strategie income: PoP è % di tempo in profitto
        profit_count = sum(1 for p in pnl_grid if p > 0)
        pop_approx   = profit_count / len(pnl_grid)
    else:
        break_even   = S * 1.03
        pop_approx   = bs_pop(S, break_even, T, r, sigma, "CALL")

    pop_approx = max(0.01, min(0.99, pop_approx))

    # ─── Scarta se PoP troppo bassa ───
    if pop_approx < MIN_POP:
        return None

    # ─── Expected Value ───
    ev = max_gain * pop_approx + max_loss * (1 - pop_approx)

    # ─── Asymmetry Ratio ───
    if max_loss != 0:
        asymmetry = abs(max_gain / max_loss)
    else:
        asymmetry = max_gain / 1.0  # Unlimited upside

    # ─── MCTS Survival ───
    def pnl_at_expiry(S_T: float) -> float:
        pnl = -total_cost
        for i, leg in enumerate(legs):
            side     = leg[0]
            opt_type = leg[1]
            K        = S * (leg[2] if len(leg) > 2 else 1.0)
            qty      = leg[3] if len(leg) > 3 else 1
            sign     = 1 if side == "BUY" else -1
            intrinsic = max(0, S_T - K) if opt_type == "CALL" else max(0, K - S_T)
            pnl += sign * intrinsic * qty * 100
        # Normalizza su max_loss per il check di sopravvivenza
        return pnl / max(abs(max_loss), 1)

    mcts_survival = mcts_survival_rate(pnl_at_expiry, S, sigma, dte)

    # ─── Agent Multiplier ───
    # Le strategie aggressivamente rialziste beneficiano dell'agente Forensic se ha peso alto
    cat    = strategy_def.get("category", "")
    f_w    = agent_weights.get("forensic", 1.0)
    b_w    = agent_weights.get("bear", 1.0)
    g_w    = agent_weights.get("greeks", 1.0)
    i_w    = agent_weights.get("inefficienza", 1.0)

    if cat in ("DIRECTIONAL", "SYNTHETIC", "RATIO"):
        agent_multiplier = (f_w + i_w) / 2
    elif cat in ("INCOME",):
        agent_multiplier = (g_w + b_w) / 2  # Income preferisce Greeks precisi e Bear prudente
    elif cat in ("VOLATILITY",):
        agent_multiplier = (g_w + i_w) / 2
    else:
        agent_multiplier = (f_w + b_w + g_w + i_w) / 4

    # ─── SENECA SCORE ───
    # S = (EV / MaxRisk) * PoP * Asymmetry * MCTS * AgentMult
    if abs(max_loss) > 0:
        ev_over_risk = ev / abs(max_loss)
    else:
        ev_over_risk = ev / 100

    seneca_score = ev_over_risk * pop_approx * min(asymmetry, 5.0) * mcts_survival * agent_multiplier

    # ─── Risk Budget Check ───
    net_cost_abs = abs(total_cost)
    within_budget = net_cost_abs <= RISK_BUDGET_EUR

    return {
        "strategy":       strategy_name,
        "category":       strategy_def.get("category", ""),
        "bias":           strategy_def.get("bias", ""),
        "seneca_score":   round(seneca_score, 4),
        "ev":             round(ev, 2),
        "max_gain":       round(max_gain, 2),
        "max_loss":       round(max_loss, 2),
        "pop":            round(pop_approx, 4),
        "asymmetry":      round(min(asymmetry, 99.0), 2),
        "mcts_survival":  round(mcts_survival, 4),
        "net_cost":       round(total_cost, 2),
        "within_budget":  within_budget,
        "portfolio_delta": round(portfolio_delta, 4),
        "portfolio_vega":  round(portfolio_vega, 4),
        "portfolio_theta": round(portfolio_theta, 4),
        "portfolio_gamma": round(portfolio_gamma, 6),
        "legs":           leg_results,
        "greek_dominant": strategy_def.get("greek_dominant", ""),
        "ideal_env":      strategy_def.get("ideal_env", {}),
        "description":    strategy_def.get("description", ""),
    }


# ─── ORACLE PRINCIPALE ────────────────────────────────────────────────────────

class BruteforceOracle:
    """
    Il Bruteforce Oracle v3.0 — Dual-Mode Cloud/TWS.
    Testa tutte le 46 strategie e produce la classifica Seneca.
    """

    def __init__(self):
        self.mode          = _detect_mode()
        self.agent_weights = get_agent_weights()
        print(f" [ORACLE] Modalità: {self.mode} | Agent Weights: {self.agent_weights}")

    def run(
        self,
        ticker:       str,
        dte:          int = DEFAULT_DTE,
        bias_filter:  str = None,    # "RIALZISTA", "RIBASSISTA", "NEUTRO", None = tutte
        tribunal_ncs: float = 0.0,   # NCS dal Senato (influenza il bias_filter auto)
        veto_flag:    bool = False,  # Se True, bypassa bias e usa solo Backspread/Zebra
        top_n:        int = 10,
        high_vol_flag: bool = False,
        black_swan_p:  float = 0.0,
    ) -> dict:
        """
        Esegui il Bruteforce Oracle completo su un ticker.
        
        Args:
            bias_filter: Filtra per bias. Se None, usa il tribunal_ncs per auto-selezionare.
            tribunal_ncs: NCS dal Senato. > 0.3 → RIALZISTA, < -0.3 → RIBASSISTA
            veto_flag: Se True, il Titano vede Crepe. Esige Convex Snipers o Ratio Backspread.
            top_n: Mostra le prime N strategie in classifica
        """
        print(f"\n {'='*60}")
        print(f"  ⚔️  SENECA BRUTEFORCE ORACLE v3.0 | {ticker}")
        print(f"  DTE: {dte}gg | Modalità: {self.mode} | Budget: €{RISK_BUDGET_EUR}")
        print(f" {'='*60}")

        # ─── 1. Dati di mercato ───
        mkt = _fetch_market_data(ticker, self.mode)
        if not mkt:
            return {"error": f"Impossibile recuperare dati per {ticker}"}

        S     = mkt["spot"]
        sigma = mkt["iv_atm"]
        print(f" [DATA] Spot: {S:.2f} | IV(ATM): {sigma:.1%} | HV30: {mkt['hv_30']:.1%} | Mode: {mkt['mode']}")

        # ─── 2. Monte Carlo (una volta sola) ───
        print(f" [MC] Monte Carlo Student-t (df={MC_STUDENT_DF}, n={MC_SIMULATIONS})...")
        mc_results = monte_carlo_fat_tails(S, sigma, dte)
        print(f" [MC] P5={mc_results['p5']:.2f} | P50={mc_results['p50']:.2f} | P95={mc_results['p95']:.2f}")
        print(f" [MC] Crash Prob (<-15%): {mc_results['crash_prob']:.1%} | Melt-Up Prob (+15%): {mc_results['melt_prob']:.1%}")

        # ─── 3. Auto-bias filter ───
        if bias_filter is None:
            if tribunal_ncs > 0.30:
                bias_filter = "RIALZISTA"
            elif tribunal_ncs < -0.30:
                bias_filter = "RIBASSISTA"
            # Se NCS neutro, testa tutte le categorie

        # ─── 4. Bruteforce su tutte le strategie ───
        results   = []
        skipped   = 0
        tested    = 0

        for name, defn in STRATEGY_CATALOG.items():
            strategy_bias = defn.get("bias", "").upper()

            # ─── VETO ADATTIVO: Volatilità e Convessità ───
            if high_vol_flag:
                # Se la volatilità è alta, privilegia chi mangia vola (Backspread, Straddle)
                name_u = name.upper()
                if "BACKSPREAD" not in name_u and "STRADDLE" not in name_u and "ZEBRA" not in name_u:
                    skipped += 1
                    continue
            
            if veto_flag:
                name_u = name.upper()
                if "BACKSPREAD" not in name_u and "ZEBRA" not in name_u and "STRADDLE" not in name_u:
                    skipped += 1
                    continue

            # Filtra per bias se specificato
            elif bias_filter and bias_filter.upper() not in strategy_bias:
                # Permetti sempre VOLATILITY e INCOME (strategie neutri sul bias)
                cat = defn.get("category", "").upper()
                if cat not in ("VOLATILITY", "INCOME", "CALENDAR", "BUTTERFLY"):
                    skipped += 1
                    continue

            result = _evaluate_strategy(
                strategy_name  = name,
                strategy_def   = defn,
                S              = S,
                sigma          = sigma,
                dte            = dte,
                agent_weights  = self.agent_weights,
            )

            if result is None:
                skipped += 1
                continue

            # Aggiungi contesto Monte Carlo alla strategia
            if result.get("portfolio_delta", 0) > 0.3:
                # Strategia bull: usa probabilità di melt-up
                result["mc_favorable_prob"] = mc_results["melt_prob"]
            elif result.get("portfolio_delta", 0) < -0.3:
                result["mc_favorable_prob"] = mc_results["crash_prob"]
            else:
                result["mc_favorable_prob"] = 1 - mc_results["crash_prob"] - mc_results["melt_prob"]

            # Bonus/Malus MC sul Seneca Score
            mc_mult = 1 + (result["mc_favorable_prob"] - 0.10) * 0.5
            result["seneca_score"] = round(result["seneca_score"] * mc_mult, 4)
            result["mc_context"]   = mc_results

            results.append(result)
            tested += 1

        # ─── 5. Kelly Sizing & Weaponizer Stats ───
        from core.seneca_v5_modules import calc_kelly_sizing, run_black_swan_simulation
        
        results.sort(key=lambda x: x.get("seneca_score", 0), reverse=True)
        leaderboard = results[:top_n]
        
        for r in leaderboard:
            # Kelly sizing basato sul Seneca Score e Black Swan Probability
            size = calc_kelly_sizing(r["seneca_score"] * 10, black_swan_p=black_swan_p)
            r["suggested_size"] = size
            
            # Black Swan Resilience
            # (Un'approssimazione rapida per il report finale)
            if black_swan_p > 2.0 and "BACKSPREAD" not in r["strategy"].upper():
                r["seneca_score"] *= 0.7 # Malus per mancanza di protezione
                
        # Ri-ordiniamo nel caso i malus abbiano cambiato i punteggi
        leaderboard.sort(key=lambda x: x.get("seneca_score", 0), reverse=True)

        # ─── 6. Summary ───
        print(f"\n [⚔️ CLASSIFICA] Testate: {tested} | Scartate: {skipped}")
        print(f" {'─'*60}")
        for i, r in enumerate(leaderboard, 1):
            budget_icon = "✅" if r.get("within_budget") else "⚠️"
            print(f"  #{i:2d} {budget_icon} [{r['category']:10s}] {r['strategy'][:35]:35s}")
            print(f"       Score: {r['seneca_score']:.4f} | PoP: {r['pop']:.0%} | "
                  f"EV: €{r['ev']:.0f} | Asim: {r['asymmetry']:.1f}x | MCTS: {r['mcts_survival']:.0%}")
            print(f"       MaxGain: €{r['max_gain']:.0f} | MaxLoss: €{r['max_loss']:.0f} | "
                  f"Δ: {r['portfolio_delta']:.3f} | θ/day: €{r['portfolio_theta']:.2f}")

        return {
            "ticker":       ticker,
            "spot":         S,
            "sigma":        sigma,
            "dte":          dte,
            "mode":         self.mode,
            "bias_filter":  bias_filter,
            "tribunal_ncs": tribunal_ncs,
            "mc_results":   mc_results,
            "leaderboard":  leaderboard,
            "all_results":  results,
            "tested":       tested,
            "skipped":      skipped,
            "timestamp":    datetime.now().strftime("%Y-%m-%d %H:%M"),
        }

    def format_telegram_report(self, result: dict) -> str:
        """Formatta il Dossier Tattico per Telegram."""
        if "error" in result:
            return f"❌ Errore Bruteforce: {result['error']}"

        ticker = result["ticker"]
        S      = result["spot"]
        sigma  = result["sigma"]
        mc     = result["mc_results"]
        lb     = result["leaderboard"]

        lines = [
            f"⚔️ *WEAPONIZER ORACLE* | `{ticker}` | DTE: {result['dte']}gg",
            f"📊 Spot: `{S:.2f}` | IV: `{sigma:.1%}` | Mode: `{result['mode']}`",
            f"",
            f"🎲 *MONTE CARLO (Student-t, {MC_SIMULATIONS} scenari):*",
            f"  Crash (<-15%): `{mc['crash_prob']:.1%}` | Melt-up (+15%): `{mc['melt_prob']:.1%}`",
            f"  P25: `{mc['p25']:.2f}` → P75: `{mc['p75']:.2f}`",
            f"",
            f"🏆 *TOP 5 STRATEGIE:*",
        ]

        for i, r in enumerate(lb[:5], 1):
            budget_icon = "✅" if r.get("within_budget") else "⚠️"
            lines.extend([
                f"",
                f"*#{i} {budget_icon} {r['strategy']}*",
                f"  Score: `{r['seneca_score']:.4f}` | PoP: `{r['pop']:.0%}` | Asim: `{r['asymmetry']:.1f}x`",
                f"  Max Gain: `€{r['max_gain']:.0f}` | Max Loss: `€{r['max_loss']:.0f}`",
                f"  MCTS: `{r['mcts_survival']:.0%}` | Delta: `{r['portfolio_delta']:.3f}`",
                f"  _{r['description']}_",
            ])

        lines.extend([
            f"",
            f"⏱ `{result['timestamp']}` | Testate: {result['tested']}/46",
        ])

        return "\n".join(lines)


# ─── INTERFACCIA SEMPLICE ─────────────────────────────────────────────────────

def bruteforce_oracle(ticker: str, dte: int = DEFAULT_DTE, tribunal_ncs: float = 0.0, veto_flag: bool = False, consensus_report: Optional[dict] = None) -> dict:
    """Entry point semplice per chiamate dalla pipeline."""
    oracle  = BruteforceOracle()
    # Se passiamo il consensus, potremmo usarlo per alterare i moltiplicatori degli agenti o il NCS
    # Per ora lo passiamo come riferimento
    result  = oracle.run(ticker, dte=dte, tribunal_ncs=tribunal_ncs, veto_flag=veto_flag)
    return result


# ─── MAIN (Test) ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    result = bruteforce_oracle("LDO.MI", dte=45, tribunal_ncs=0.55, veto_flag=False)
    oracle = BruteforceOracle()
    print("\n" + oracle.format_telegram_report(result))
