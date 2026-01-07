import pandas as pd
import numpy as np
import re
from typing import Dict, Any
from difflib import get_close_matches
CATEGORY_MAP = {
    "revenue": "revenue", "sales": "revenue", "income": "revenue", "turnover": "revenue",
    "cogs": "cogs", "cost of goods sold": "cogs", "purchases": "cogs",
    "opex": "opex", "operating expense": "opex", "expense": "opex", "admin expense": "opex",
    "rent": "opex", "utilities": "opex", "marketing": "opex", "advertising": "opex",
    "misc": "opex", "miscellaneous": "opex", "other expense": "opex",
    "salary": "salary", "salaries": "salary", "payroll": "salary", "wages": "salary",
    "depreciation": "depreciation", "amortization": "amortization",
    "loan": "loan", "debt": "loan", "debt repayment": "debt_repayment",
    "principal repayment": "debt_repayment", "interest": "interest",
    "tax": "tax", "taxes": "tax", "gst": "tax", "vat": "tax", "tds": "tax", "corporate tax": "tax",
    "investment": "investment", "capex": "investment", "capital expenditure": "investment",
    "asset purchase": "asset_purchase", "asset": "asset_purchase",
    "grant": "grant", "government grant": "grant", "govt grant": "grant",
    "equity": "equity_funding", "seed": "equity_funding",
    "series a": "equity_funding", "funding": "equity_funding",
}

# --- Flexible column matching ---
def find_best_match(possible_cols, df_cols):
    df_cols_lower = [c.lower().strip() for c in df_cols]
    for col in possible_cols:
        if col in df_cols_lower:
            return df_cols[df_cols_lower.index(col)]
    # fuzzy match fallback
    close = get_close_matches(possible_cols[0], df_cols_lower, n=1, cutoff=0.7)
    if close:
        return df_cols[df_cols_lower.index(close[0])]
    return None

# --- File reading ---
def read_file_to_df(file) -> pd.DataFrame:
    """Read an uploaded file-like (Streamlit or Flask) into a DataFrame.        

    Supports objects with either `name` (Streamlit) or `filename` (Flask).      
    The object should be a readable file-like.
    """
    # Try multiple ways to get the filename
    filename = getattr(file, "name", None) or getattr(file, "filename", None) or ""
    
    # If filename is still empty, try to get it from the stream name
    if not filename and hasattr(file, "stream"):
        filename = getattr(file.stream, "name", "")
    
    if not hasattr(file, "read"):
        raise ValueError("Provided object is not a readable file-like")
    
    # Reset file pointer to beginning to ensure we read from the start
    if hasattr(file, "seek"):
        file.seek(0)

    filename_lower = filename.lower().strip() if filename else ""
    
    # Try to read based on file extension
    try:
        if filename_lower.endswith(".csv"):
            df = pd.read_csv(file)
        elif filename_lower.endswith((".xlsx", ".xls")):
            df = pd.read_excel(file)
        else:
            # If no extension or unknown extension, try CSV first, then Excel
            file.seek(0)
            try:
                df = pd.read_csv(file)
            except Exception:
                file.seek(0)
                try:
                    df = pd.read_excel(file)
                except Exception:
                    raise ValueError(f"Uploaded file must be .csv or .xlsx/.xls. Got filename: '{filename}'")
    except Exception as e:
        # Reset file pointer in case of error
        if hasattr(file, "seek"):
            file.seek(0)
        # If it's already our custom error, re-raise it
        if "Uploaded file must be" in str(e):
            raise
        # Otherwise, provide more context
        raise ValueError(f"Error reading file '{filename}': {str(e)}")
    
    return df

# --- Fallback category guesser ---
def _guess_category(text: str) -> str:
    text = text.lower()
    for k, v in CATEGORY_MAP.items():
        if re.search(rf"\b{k}\b", text):
            return v
    return "uncategorized"

# --- Normalize columns ---
def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    # Date
    date_col = find_best_match(
        ["date", "transaction date", "txn_date", "posted date"], df.columns
    )
    if date_col:
        df["date"] = pd.to_datetime(df[date_col], errors="coerce")
    else:
        try:
            df["date"] = pd.to_datetime(df.index, errors="coerce")
        except:
            raise ValueError("No recognizable date column found")

    # Amount
    amount_col = find_best_match(
        ["amount", "amt", "value", "total", "credit", "debit"], df.columns
    )
    if not amount_col:
        raise ValueError("No recognizable amount column found")
    df["amount"] = pd.to_numeric(df[amount_col], errors="coerce")

    # Direction
    dir_col = find_best_match(
        ["direction", "cash_flow", "in_out", "dr_cr", "type"], df.columns
    )
    if dir_col:
        dir_vals = df[dir_col].astype(str).str.lower().str.strip()
        df["direction"] = np.where(dir_vals.str.contains("in|credit|\+", regex=True), "in",
                           np.where(dir_vals.str.contains("out|debit|-", regex=True), "out", None))
    else:
        df["direction"] = np.where(df["amount"] >= 0, "in", "out")

    # Category
    cat_col = find_best_match(["category", "cat", "type", "head", "ledger"], df.columns)
    if cat_col:
        raw = df[cat_col].astype(str).str.lower().str.strip()
        df["category"] = raw.map(lambda x: CATEGORY_MAP.get(x, _guess_category(x)))
    else:
        df["category"] = "uncategorized"

    # Periods
    df["year"] = df["date"].dt.year
    df["quarter"] = df["date"].dt.to_period("Q").astype(str)
    df["month"] = df["date"].dt.to_period("M").astype(str)

    # Signed amount
    df["signed_amount"] = np.where(df["direction"] == "in", df["amount"].abs(), -df["amount"].abs())
    return df

# --- Helper functions ---
def _sum(df, mask): 
    return float(df.loc[mask, "signed_amount"].sum())

def _compute_pnl(df):
    revenue = _sum(df, df["category"] == "revenue")
    cogs = _sum(df, df["category"] == "cogs")
    opex = _sum(df, df["category"] == "opex")
    salary = _sum(df, df["category"] == "salary")
    dep = _sum(df, df["category"] == "depreciation")
    amort = _sum(df, df["category"] == "amortization")
    interest = _sum(df, df["category"] == "interest")
    tax = _sum(df, df["category"] == "tax")

    gross_profit = revenue + cogs
    ebit = gross_profit + opex + salary + dep + amort
    pbt = ebit + interest
    pat = pbt + tax

    return {
        "revenue": revenue,
        "cogs": cogs,
        "gross_profit": gross_profit,
        "operating_expense": opex + salary,
        "depreciation": dep,
        "amortization": amort,
        "ebit": ebit,
        "interest": interest,
        "profit_before_tax": pbt,
        "tax": tax,
        "profit_after_tax": pat,
    }

# --- Main compute ---
def compute_metrics(df: pd.DataFrame) -> Dict[str, Any]:
    df = normalize_columns(df)
    pnl = _compute_pnl(df)
    net_cash_flow = float(df["signed_amount"].sum())
    
    # Calculate bank_balance (current balance = cumulative net cash flow)
    # Use net_cash_flow as current balance (sum of all inflows - outflows)
    # For investment purposes, set to 0 if negative (can't invest negative cash)
    bank_balance = max(0.0, net_cash_flow)
    
    # Calculate yearly_expenditure (sum of all outbound transactions)
    # First, try to get expenses from the most recent year available
    if "year" in df.columns and not df["year"].isna().all():
        # Get the most recent year
        latest_year = int(df["year"].max()) if not df["year"].isna().all() else None
        if latest_year:
            # Calculate yearly expenditure from the latest year
            yearly_expenditure = float(df[
                (df["year"] == latest_year) & (df["direction"] == "out")
            ]["amount"].sum())
        else:
            # Fallback: calculate from all "out" transactions and normalize to yearly
            total_out = float(df[df["direction"] == "out"]["amount"].sum())
            # Estimate yearly expenditure based on data span
            date_range = (df["date"].max() - df["date"].min()).days
            if date_range > 0:
                # Normalize to yearly (365 days)
                yearly_expenditure = abs(total_out) * (365.0 / date_range)
            else:
                yearly_expenditure = abs(total_out)
    else:
        # Fallback: sum of all outbound transactions
        yearly_expenditure = float(df[df["direction"] == "out"]["amount"].sum())
        yearly_expenditure = abs(yearly_expenditure)

    return {
        "net_cash_flow": net_cash_flow,
        "bank_balance": bank_balance,
        "yearly_expenditure": yearly_expenditure,
        "pnl": pnl,
        "sample_data": df.head(5).to_dict(orient="records"),
        "columns_used": list(df.columns)  # helpful debug
    }

