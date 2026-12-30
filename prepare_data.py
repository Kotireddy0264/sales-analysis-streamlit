"""Download the raw Online Retail data, clean it and save sales.csv.gz."""
import pandas as pd

URL = "https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/master/data/retail-data/all/online-retail-dataset.csv"
df = pd.read_csv(URL, dtype={"InvoiceNo": str, "StockCode": str}, encoding_errors="replace")
raw = len(df)
df = df[~df.InvoiceNo.str.startswith("C") & (df.Quantity > 0) & (df.UnitPrice > 0)
        & df.StockCode.str[0].str.isdigit()].copy()
df["Date"] = pd.to_datetime(df.InvoiceDate, format="%m/%d/%Y %H:%M")
df["Revenue"] = df.Quantity * df.UnitPrice
cols = ["InvoiceNo", "Date", "Description", "Quantity", "Revenue", "CustomerID", "Country"]
df[cols].to_csv("sales.csv.gz", index=False)
print(f"Kept {len(df):,} of {raw:,} rows")
