# load_data.py
import yfinance as yf
from pymongo import MongoClient
from datetime import datetime

# MongoDB setup
client = MongoClient("mongodb://localhost:27017/")
db = client["stockDB"]
stock_collection = db["stock_data"]

# Symbols to fetch
symbols = ["AAPL", "MSFT", "GOOGL", "AMZN", "TSLA"]

for symbol in symbols:
    print(f"📊 Fetching {symbol} data...")
    try:
        data = yf.download(symbol, period="6mo")
        if data.empty:
            print(f"⚠️ No data found for {symbol}")
            continue

        records = []
        for date, row in data.iterrows():
            records.append({
                "symbol": symbol,
                "date": date.to_pydatetime(),
                "open_price": float(row["Open"]),
                "high_price": float(row["High"]),
                "low_price": float(row["Low"]),
                "close_price": float(row["Close"]),
                "volume": int(row["Volume"]),
                "created_at": datetime.utcnow()
            })

        # Remove old data for symbol to avoid duplicates
        stock_collection.delete_many({"symbol": symbol})
        stock_collection.insert_many(records)
        print(f"✅ Inserted {len(records)} records for {symbol}")

    except Exception as e:
        print(f"❌ Failed to fetch/insert {symbol}: {e}")

print("🎉 All done! Data inserted into stockDB.stock_data")
