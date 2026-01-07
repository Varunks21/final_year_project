import yfinance as yf

def get_company_financials(symbol, sector):
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        
        # Check sector
        if info.get("sector") != sector:
            return None  # just return None instead of continue
        
        market_cap = info.get("marketCap")
        if market_cap is None or market_cap < 100_000_000:
            return None
        
        income = ticker.financials  # DataFrame
        print(income)
        
        if income is not None and not income.empty:
            latest_net_income = income.loc["Net Income"].iloc[0] if "Net Income" in income.index else None
            latest_revenue = income.loc["Total Revenue"].iloc[0] if "Total Revenue" in income.index else None
            latest_gross_profit = income.loc["Gross Profit"].iloc[0] if "Gross Profit" in income.index else None
            latest_share_price = info.get("currentPrice")  # price is not in financials
        else:
            latest_net_income = latest_revenue = latest_gross_profit = latest_share_price = None

        return {
            "symbol": symbol,
            "name": info.get("longName"),
            "gross_profit": latest_gross_profit,
            "market_cap": market_cap,
            "net_income": latest_net_income,
            "revenue": latest_revenue,
            "latest_share_price": latest_share_price
        }

    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
        return None

