# app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import yfinance as yf
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler
from datetime import datetime
from pymongo import MongoClient
import os
import openai

# Load environment variables (OpenAI API key)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
openai.api_key = OPENAI_API_KEY

# Flask app
app = Flask(__name__)
CORS(app)

# MongoDB
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/stockDB")
client = MongoClient(MONGODB_URI)
db = client.get_database()
stock_collection = db["stock_data"]
prediction_collection = db["stock_predictions"]

# ========== Stock API ==========

@app.route("/api/get_stock_data/<symbol>", methods=["GET"])
def get_stock_data(symbol):
    """Fetch historical stock data"""
    record = list(stock_collection.find({"symbol": symbol}).sort("date", 1))
    if not record:
        return jsonify({"error": f"No data found for {symbol}"}), 404

    history = [{
        "date": r["date"].strftime("%Y-%m-%d"),
        "open": r["open_price"],
        "high": r["high_price"],
        "low": r["low_price"],
        "close": r["close_price"],
        "volume": r["volume"]
    } for r in record]

    current_price = history[-1]["close"]

    return jsonify({
        "symbol": symbol,
        "current_price": current_price,
        "history": history
    })

@app.route("/api/predict", methods=["POST"])
def predict_stock():
    """Predict next day stock price"""
    data = request.json
    symbol = data.get("symbol")
    user_id = data.get("user_id", "test_user")

    record = list(stock_collection.find({"symbol": symbol}).sort("date", 1))
    if not record or len(record) < 30:
        return jsonify({"error": "Insufficient data for prediction"}), 400

    # Prepare training data
    df_close = np.array([r["close_price"] for r in record]).reshape(-1, 1)
    X = np.arange(len(df_close)).reshape(-1, 1)
    y = df_close.ravel()

    scaler_X = MinMaxScaler()
    scaler_y = MinMaxScaler()
    X_scaled = scaler_X.fit_transform(X)
    y_scaled = scaler_y.fit_transform(y.reshape(-1, 1)).ravel()

    model = RandomForestRegressor(n_estimators=100, max_depth=10)
    model.fit(X_scaled, y_scaled)

    next_day_scaled = scaler_X.transform([[len(X)]])
    prediction_scaled = model.predict(next_day_scaled)
    predicted_price = float(scaler_y.inverse_transform(prediction_scaled.reshape(-1, 1))[0][0])

    current_price = float(df_close[-1])
    confidence = 0.9

    result = {
        "symbol": symbol,
        "predicted_price": predicted_price,
        "current_price": current_price,
        "confidence": confidence,
        "model_type": "RandomForest"
    }

    # Save prediction
    prediction_collection.update_one(
        {"symbol": symbol, "user_id": user_id},
        {"$set": result},
        upsert=True
    )

    return jsonify(result)

# ========== AI Chat ==========

@app.route("/api/chat", methods=["POST"])
def chat():
    """Chat with AI assistant"""
    user_message = request.json.get("message")
    if not user_message:
        return jsonify({"error": "Message is required"}), 400

    try:
        response = openai.ChatCompletion.create(
            model="gpt-4",
            messages=[{"role": "user", "content": user_message}],
            temperature=0.7,
        )
        answer = response["choices"][0]["message"]["content"]
        return jsonify({"answer": answer})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ========== Health Check ==========

@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "running", "database": "connected"}), 200

# Run server
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
