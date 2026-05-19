import yfinance as yf
import pandas as pd
from datetime import datetime

def get_options_data(ticker_symbol, target_expiry):
    print(f"\n--- Data for {ticker_symbol} ---")
    ticker = yf.Ticker(ticker_symbol)
    
    try:
        expirations = ticker.options
        # Find the closest expiry to target
        target_dt = datetime.strptime(target_expiry, '%Y-%m-%d')
        best_expiry = min(expirations, key=lambda x: abs(datetime.strptime(x, '%Y-%m-%d') - target_dt))
        print(f"Using expiry: {best_expiry}")
        
        opt_chain = ticker.option_chain(best_expiry)
        calls = opt_chain.calls
        puts = opt_chain.puts
        
        # Current price
        price = ticker.history(period="1d")['Close'].iloc[-1]
        print(f"Current Price: {price:.2f}")
        
        return {
            "price": price,
            "calls": calls[['strike', 'lastPrice', 'bid', 'ask', 'impliedVolatility']],
            "puts": puts[['strike', 'lastPrice', 'bid', 'ask', 'impliedVolatility']]
        }
    except Exception as e:
        print(f"Error fetching data for {ticker_symbol}: {e}")
        return None

# Target
target_date = "2026-05-15"
stocks = ["STM.PA", "ISP.MI", "AMZN"]

for s in stocks:
    data = get_options_data(s, target_date)
    if data:
        # Filter for relevant strikes
        price = data['price']
        
        print("\nRelevant Puts:")
        print(data['puts'][(data['puts']['strike'] > price * 0.8) & (data['puts']['strike'] < price * 1.1)].to_string())
        
        print("\nRelevant Calls:")
        print(data['calls'][(data['calls']['strike'] > price * 0.9) & (data['calls']['strike'] < price * 1.2)].to_string())
