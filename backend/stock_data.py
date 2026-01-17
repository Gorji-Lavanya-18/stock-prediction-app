from pymongo import MongoClient
import yfinance as yf

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["stockDB"]
collection = db["stock_data"]

# List of stock symbols you want
symbols = ["AAPL", "GOOG", "MSFT", "TSLA", "AMZN"]

for sym in symbols:
    print(f"📊 Downloading {sym}...")
    hist = yf.download(sym, period="1y").reset_index().to_dict(orient="records")
    
    # Insert or update
    collection.update_one(
        {"symbol": sym},
        {"$set": {"symbol": sym, "data": hist}},
        upsert=True
    )

    print(f"✅ {sym} inserted/updated in MongoDB")

print("🎯 All done!")

