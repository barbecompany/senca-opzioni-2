"""
SENECA GREEKS SENTRY v1.0 — Vanna, Volga, GEX Advanced
Monitoraggio dinamico dei Greeks oltre il Delta.
Rileva il Gamma Flip e la caduta di Vanna (segnale IV Crush imminente).
"""
import yfinance as yf
import numpy as np
from scipy.stats import norm
import math, os, sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(__file__))
REPORT_PATH = r"c:\Users\nicco\Desktop\seneca\obsidian_vault\Wiki\Intelligence_Alerts\GREEKS_SENTRY.md"

def bs_greeks(S, K, T, r, sigma, opt="call"):
    """Calcola tutti i Greeks: Delta, Gamma, Vanna, Volga, Vega."""
    if T <= 0 or sigma <= 0: return {k: 0 for k in ["price","delta","gamma","vanna","volga","vega"]}
    d1 = (math.log(S/K) + (r + 0.5*sigma**2)*T) / (sigma*math.sqrt(T))
    d2 = d1 - sigma*math.sqrt(T)
    phi  = math.exp(-0.5*d1**2) / math.sqrt(2*math.pi)
    Nd1  = norm.cdf(d1 if opt=="call" else -d1)
    Nd2  = norm.cdf(d2 if opt=="call" else -d2)
    sign = 1 if opt=="call" else -1

    price  = sign * (S*norm.cdf(sign*d1) - K*math.exp(-r*T)*norm.cdf(sign*d2))
    delta  = norm.cdf(d1) if opt=="call" else norm.cdf(d1) - 1
    gamma  = phi / (S * sigma * math.sqrt(T))
    vega   = S * phi * math.sqrt(T)
    vanna  = -phi * d2 / sigma           # dDelta/dSigma
    volga  = vega * d1 * d2 / sigma      # dVega/dSigma

    return {"price": round(price,4), "delta": round(delta,4), "gamma": round(gamma,6),
            "vega": round(vega,4), "vanna": round(vanna,4), "volga": round(volga,4)}

def calc_net_gex(ticker_obj, S, sigma, T=15/365, r=0.04):
    """Calcola Net GEX e identifica il Gamma Flip Point."""
    total_gex = 0.0
    flip_candidates = []
    try:
        exps = ticker_obj.options
        if not exps: return {"gex": 0, "flip": None, "status": "NO_DATA"}
        exp = exps[0]
        chain = ticker_obj.option_chain(exp)

        for _, row in chain.calls.iterrows():
            K = row["strike"]; oi = row["openInterest"] or 0
            g = bs_greeks(S, K, T, r, sigma)["gamma"]
            total_gex += g * oi * 100 * S

        for _, row in chain.puts.iterrows():
            K = row["strike"]; oi = row["openInterest"] or 0
            g = bs_greeks(S, K, T, r, sigma)["gamma"]
            total_gex -= g * oi * 100 * S
            if abs(total_gex) < 1e6: flip_candidates.append(K)

        flip = flip_candidates[0] if flip_candidates else None
        status = "POSITIVE ✅" if total_gex > 0 else "NEGATIVE ⚠️"
        return {"gex": round(total_gex, 0), "flip": flip, "status": status}
    except Exception as e:
        return {"gex": 0, "flip": None, "status": f"ERROR: {e}"}

def analyze_vanna_crush(ticker: str, t, S, sigma, T=25/365):
    """Determina se Vanna sta crollando (IV Crush imminente)."""
    r = 0.04; atm_strike = round(S / 5) * 5
    g_now = bs_greeks(S, atm_strike, T, r, sigma)
    g_post = bs_greeks(S, atm_strike, max(T-0.05,0.01), r, sigma*0.6)  # Simula IV crush -40%

    vanna_now   = g_now["vanna"]
    vanna_post  = g_post["vanna"]
    vanna_delta = vanna_post - vanna_now

    alert = abs(vanna_delta) > 0.05
    return {
        "vanna_now": round(vanna_now, 4),
        "vanna_post_crush": round(vanna_post, 4),
        "vanna_delta": round(vanna_delta, 4),
        "crush_alert": alert,
        "volga_now": round(g_now["volga"], 4)
    }

def run_greeks_sentry(tickers=None):
    if tickers is None: tickers = ["CDNS", "NVDA", "LDO"]
    print("\n[SENECA GREEKS SENTRY v1.0] Vanna, Volga, GEX Monitor")
    print("=" * 55)

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    alerts_to_push = []

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(f"# 📐 SENECA GREEKS SENTRY | {datetime.now().strftime('%Y-%m-%d %H:%M')}\n\n")

        for ticker in tickers:
            print(f"  Analisi Greeks: {ticker}...")
            try:
                t = yf.Ticker(ticker)
                hist = t.history(period="30d")
                if hist.empty: continue
                S = hist["Close"].iloc[-1]
                sigma = hist["Close"].pct_change().std() * math.sqrt(252)

                gex    = calc_net_gex(t, S, sigma)
                vanna  = analyze_vanna_crush(ticker, t, S, sigma)

                f.write(f"## {ticker} | ${S:.2f}\n")
                f.write(f"- **Net GEX**: {gex['gex']:,.0f} → `{gex['status']}`\n")
                f.write(f"- **Gamma Flip Point**: ${gex['flip']}\n")
                f.write(f"- **Vanna Ora**: {vanna['vanna_now']} → Post-Crush: {vanna['vanna_post_crush']}\n")
                f.write(f"- **Volga**: {vanna['volga_now']}\n")
                if vanna["crush_alert"]:
                    f.write(f"- ⚠️ **IV CRUSH ALERT**: Vanna Delta = {vanna['vanna_delta']}\n")
                    alerts_to_push.append((ticker, S, gex, vanna))
                f.write("\n---\n")
                print(f"  [OK] {ticker}: GEX={gex['status']}, VannaCrush={vanna['crush_alert']}")
            except Exception as e:
                print(f"  [!] {ticker}: {e}")

    # Telegram per alert critici
    for ticker, S, gex, vanna in alerts_to_push:
        try:
            from seneca_telegram_bridge import push_alert
            push_alert(
                f"📐 *GREEKS SENTRY — {ticker}*\n"
                f"💰 Prezzo: ${S:.2f}\n"
                f"⚠️ *IV CRUSH RILEVATO*\n"
                f"Vanna: {vanna['vanna_now']} → {vanna['vanna_post_crush']}\n"
                f"GEX: `{gex['status']}`\n"
                f"‼️ Chiudere Long Call prima del crush?"
            )
        except: pass

def get_weaponized_strategy(ticker, score):
    """Calcola la strategia in opzioni (Weaponizer) basata su Vanna e Score di Seneca."""
    try:
        t = yf.Ticker(ticker)
        hist = t.history(period="30d")
        if hist.empty: return "NO OPTION DATA"
        S = hist["Close"].iloc[-1]
        sigma = hist["Close"].pct_change().std() * math.sqrt(252)
        gex = calc_net_gex(t, S, sigma)
        vanna = analyze_vanna_crush(ticker, t, S, sigma)
        
        if score <= 4:
            if vanna["crush_alert"]: return "BEAR CALL SPREAD (Protezione IV Crush)"
            if gex["status"] == "POSITIVE ✅": return "PUT BACKSPREAD (Protezione Gamma)"
            return "LONG PUT (Aggressive)"
        elif score >= 7:
            if vanna["crush_alert"]: return "BULL PUT SPREAD (Protezione IV Crush)"
            if gex["status"] == "NEGATIVE ⚠️": return "CALL BACKSPREAD (Hedging Gamma)"
            return "LONG CALL (Aggressive)"
        return "IRON CONDOR (Stab. Neutrale)"
    except Exception as e:
        return f"STRATEGY ERROR: {e}"

if __name__ == "__main__":
    tickers = sys.argv[1:] if len(sys.argv) > 1 else ["CDNS", "NVDA"]
    run_greeks_sentry(tickers)
