# insert_test_data.py
from pymongo import MongoClient
from datetime import datetime

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017/")
db = client["stockDB"]

# Collections
stock_data_collection = db["stock_data"]
stock_predictions_collection = db["stock_predictions"]

# Test stock data for 5 symbols
symbols_data = {
    "AAPL": [188.5, 190.25, 191, 187.9, 45678900],
    "MSFT": [415, 420, 422, 410, 25000000],
    "GOOGL": [1640, 1655, 1665, 1630, 1200000],
    "AMZN": [3300, 3350, 3360, 3290, 3000000],
    "TSLA": [800, 820, 825, 790, 20000000]
}

for symbol, values in symbols_data.items():
    open_price, close_price, high_price, low_price, volume = values
    # Insert stock data
    stock_data_collection.update_one(
        {"symbol": symbol},
        {"$set": {
            "symbol": symbol,
            "data": [
                {"date": "2025-10-17", "open": open_price, "high": high_price, "low": low_price, "close": close_price, "volume": volume},
                {"date": "2025-10-18", "open": open_price+1, "high": high_price+1, "low": low_price+1, "close": close_price+1, "volume": volume+10000},
                {"date": "2025-10-19", "open": open_price+2, "high": high_price+2, "low": low_price+2, "close": close_price+2, "volume": volume+20000}
            ],
            "updated_at": datetime.utcnow()
        }},
        upsert=True
    )
    # Insert dummy prediction
    stock_predictions_collection.update_one(
        {"symbol": symbol, "user_id": "test_user"},
        {"$set": {
            "symbol": symbol,
            "user_id": "test_user",
            "predicted_price": close_price + 5,
            "current_price": close_price,
            "confidence": 0.9,
            "model_type": "RandomForest",
            "created_at": datetime.utcnow()
        }},
        upsert=True
    )

print("✅ Test data for 5 symbols inserted into stockDB!")
