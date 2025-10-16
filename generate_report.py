# generate_report.py
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
from datetime import datetime

# ---------- CONFIG ----------
SHEET_ID = "1lz55pLAHcdtBf-FTD1ZCW1doIs88BkznufsLYmDHNHk"   # your sheet id
SHEET_NAME = "Sheet1"   # change if your sheet tab is different
CREDENTIALS_FILE = "credentials.json"   # keep this file in project folder (ignored by git)
# ----------------------------

def load_sheet(sheet_id, sheet_name):
    scopes = ["https://www.googleapis.com/auth/spreadsheets.readonly"]
    creds = Credentials.from_service_account_file(CREDENTIALS_FILE, scopes=scopes)
    client = gspread.authorize(creds)
    ws = client.open_by_key(sheet_id).worksheet(sheet_name)
    records = ws.get_all_records()
    df = pd.DataFrame(records)
    return df

def compute_metrics(df):
    # ensure columns have expected names
    df.columns = [c.strip() for c in df.columns]
    # parse date and month
    df['date'] = pd.to_datetime(df['date'])
    df['month'] = df['date'].dt.to_period('M').astype(str)
    # closed deals only
    closed = df[df['status'].str.lower() == 'closed']
    total_sales = closed['Deal_Value'].sum()
    avg_deal = closed['Deal_Value'].mean() if not closed.empty else 0
    closed_rate = len(closed) / max(len(df), 1)
    # top rep by sum
    top_rep = closed.groupby('Rep_Name')['Deal_Value'].sum().idxmax() if not closed.empty else None
    # month totals and M/M growth (last two months)
    month_totals = closed.groupby('month')['Deal_Value'].sum().sort_index()
    mom_growth = None
    if len(month_totals) >= 2:
        last = month_totals.iloc[-1]
        prev = month_totals.iloc[-2]
        mom_growth = (last - prev) / prev if prev != 0 else None
    return {
        "total_sales": float(total_sales),
        "avg_deal": float(avg_deal) if avg_deal is not None else 0,
        "closed_rate": float(closed_rate),
        "top_rep": top_rep,
        "month_totals": month_totals.to_dict(),
        "mom_growth": float(mom_growth) if mom_growth is not None else None
    }

def main():
    print("Loading sheet...")
    df = load_sheet(SHEET_ID, SHEET_NAME)
    print("Rows loaded:", len(df))
    print(df.head())

    metrics = compute_metrics(df)
    print("\n=== Metrics ===")
    for k, v in metrics.items():
        print(f"{k}: {v}")

if __name__ == "__main__":
    main()
