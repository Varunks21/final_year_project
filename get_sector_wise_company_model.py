import pandas as pd
import os
from get_comapny_finance_model import get_company_financials

# Load CSV from the same directory as this script
csv_path = os.path.join(os.path.dirname(__file__), "companies_list_final.csv")
df = pd.read_csv(csv_path)

# Function to get symbols for a given sector
def get_symbols_by_sector(sector_name):
    filtered = df[df['sector'] == sector_name]  # filter rows by sector
    return filtered['symbol'].tolist()          # return list of symbols


def safe_divide(numerator, denominator):
    if numerator is None or denominator is None or denominator == 0:
        return None   # fallback value
    return (numerator / denominator) * 100


def predict(all_companies_in_sector,mode,sector,threshold):
    # threshold=100000000000
    results=[]
    for sym in all_companies_in_sector:  
        data=get_company_financials(sym,sector)
        
        if not data or data['revenue'] is None :
            continue
            
        
        print(data['revenue'])
        
        gross_profit = data["gross_profit"]
        print("this is the profit",gross_profit)
        revenue = data["revenue"]
        print("this is the revenue",revenue)
        revenue_growth=safe_divide(gross_profit,revenue)
        print("this is revenue growth",revenue_growth)
        market_cap = data["market_cap"]
        print("market_cap",market_cap)
        
        if revenue_growth == "Nan" or revenue_growth == None:
            continue

        if mode == "high_growth":
            if gross_profit is not None and revenue_growth is not None:
                if gross_profit > 0 and revenue_growth > 25 and market_cap<threshold:
                    results.append({**data, "growth": revenue_growth , "market_cap": market_cap})
                else:
                    continue
            else:
                continue
        elif mode == "loss_high_cap":
            if gross_profit is not None and market_cap is not None:
                if gross_profit < 0 and market_cap <threshold:
                    results.append({**data, "growth": revenue_growth , "market_cap": market_cap})
                else:
                    continue
            else:
                continue

        elif mode == "profitable":
            if gross_profit is not None:
                if gross_profit > 0 and market_cap<threshold:
                    results.append({**data, "growth": revenue_growth , "market_cap": market_cap})
                else:
                    continue
            else:
                continue
    return results            
        
