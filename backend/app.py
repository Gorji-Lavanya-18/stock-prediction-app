# app.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import yfinance as yf
import numpy as np
import pandas as pd
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import MinMaxScaler
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING
from bson import ObjectId
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo.errors import OperationFailure

# -----------------------------
# Helper for safe index creation
# -----------------------------
def safe_create_index(collection, keys, **kwargs):
    """
    Creates index only if it doesn't already exist.
    Ignores duplicate key errors (E11000) for existing conflicting documents.
    """
    try:
        collection.create_index(keys, **kwargs)
    except OperationFailure as e:
        # Ignore "index already exists" conflict
        if "IndexKeySpecsConflict" in str(e) or "already exists" in str(e):
            print(f"⚠️ Index already exists for '{collection.name}', skipping...")
        else:
            raise e
    except Exception as e:
        if "E11000" in str(e):
            print(f"⚠️ Duplicate keys exist in '{collection.name}', skipping index build...")
        else:
            raise e

# -----------------------------
# Load env and init Flask
# -----------------------------
load_dotenv()
app = Flask(__name__)
CORS(app)  # enable CORS for frontend

# -----------------------------
# MongoDB Connection
# -----------------------------
MONGODB_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017/stockDB')

def setup_database():
    try:
        client = MongoClient(MONGODB_URI)
        print("✅ Connected to MongoDB successfully!")
        db = client["stockDB"]
        print(f"✅ Connected to MongoDB: {db.name}")

        collections = {
            'users': db.users,
            'profiles': db.profiles,
            'watchlist': db.watchlist,
            'stock_data': db.stock_data,
            'stock_predictions': db.stock_predictions,
            'chat_messages': db.chat_messages
        }

        # ---- SAFE INDEXES ----
        safe_create_index(collections['users'], [("email", ASCENDING)], unique=True, sparse=True)
        safe_create_index(collections['profiles'], [("user_id", ASCENDING)], unique=True)
        safe_create_index(collections['watchlist'], [("user_id", ASCENDING)])
        # Stock data (ticker + date) – unique index, removed partialFilterExpression
        safe_create_index(collections['stock_data'], [("ticker", ASCENDING), ("date", ASCENDING)], unique=True)
        safe_create_index(collections['stock_predictions'], [("ticker", ASCENDING), ("predicted_at", ASCENDING)])
        safe_create_index(collections['chat_messages'], [("user_id", ASCENDING), ("created_at", ASCENDING)])

        return client, db, collections
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        raise e

client, db, collections = setup_database()

# -----------------------------
# Stock symbols
# -----------------------------
STOCK_SYMBOLS = {
    "Technology": [
        {"symbol": "AAPL", "name": "Apple Inc."},
        {"symbol": "MSFT", "name": "Microsoft Corporation"},
        {"symbol": "GOOGL", "name": "Alphabet Inc."},
        {"symbol": "AMZN", "name": "Amazon.com Inc."},
        {"symbol": "META", "name": "Meta Platforms Inc."},
        {"symbol": "NVDA", "name": "NVIDIA Corporation"},
        {"symbol": "TSLA", "name": "Tesla Inc."},
        {"symbol": "AMD", "name": "Advanced Micro Devices"},
        {"symbol": "INTC", "name": "Intel Corporation"},
        {"symbol": "CRM", "name": "Salesforce Inc."},
        {"symbol": "ORCL", "name": "Oracle Corporation"},
        {"symbol": "ADBE", "name": "Adobe Inc."},
        {"symbol": "CSCO", "name": "Cisco Systems"},
        {"symbol": "IBM", "name": "IBM Corporation"},
        {"symbol": "NFLX", "name": "Netflix Inc."},
    ],
    "Finance": [
        {"symbol": "JPM", "name": "JPMorgan Chase"},
        {"symbol": "BAC", "name": "Bank of America"},
        {"symbol": "WFC", "name": "Wells Fargo"},
        {"symbol": "GS", "name": "Goldman Sachs"},
        {"symbol": "MS", "name": "Morgan Stanley"},
        {"symbol": "V", "name": "Visa Inc."},
        {"symbol": "MA", "name": "Mastercard Inc."},
        {"symbol": "AXP", "name": "American Express"},
        {"symbol": "C", "name": "Citigroup Inc."},
        {"symbol": "BLK", "name": "BlackRock Inc."},
    ],
    "Healthcare": [
        {"symbol": "JNJ", "name": "Johnson & Johnson"},
        {"symbol": "UNH", "name": "UnitedHealth Group"},
        {"symbol": "PFE", "name": "Pfizer Inc."},
        {"symbol": "MRK", "name": "Merck & Co."},
        {"symbol": "ABBV", "name": "AbbVie Inc."},
        {"symbol": "LLY", "name": "Eli Lilly"},
        {"symbol": "TMO", "name": "Thermo Fisher"},
        {"symbol": "ABT", "name": "Abbott Laboratories"},
        {"symbol": "BMY", "name": "Bristol-Myers Squibb"},
        {"symbol": "AMGN", "name": "Amgen Inc."},
    ],
    "Consumer": [
        {"symbol": "WMT", "name": "Walmart Inc."},
        {"symbol": "PG", "name": "Procter & Gamble"},
        {"symbol": "KO", "name": "Coca-Cola Company"},
        {"symbol": "PEP", "name": "PepsiCo Inc."},
        {"symbol": "COST", "name": "Costco Wholesale"},
        {"symbol": "HD", "name": "Home Depot"},
        {"symbol": "MCD", "name": "McDonald's Corp."},
        {"symbol": "NKE", "name": "Nike Inc."},
        {"symbol": "SBUX", "name": "Starbucks Corp."},
        {"symbol": "TGT", "name": "Target Corporation"},
    ],
    "Energy": [
        {"symbol": "XOM", "name": "Exxon Mobil"},
        {"symbol": "CVX", "name": "Chevron Corporation"},
        {"symbol": "COP", "name": "ConocoPhillips"},
        {"symbol": "SLB", "name": "Schlumberger"},
        {"symbol": "EOG", "name": "EOG Resources"},
    ],
    "Indices": [
        {"symbol": "^GSPC", "name": "S&P 500"},
        {"symbol": "^DJI", "name": "Dow Jones"},
        {"symbol": "^IXIC", "name": "NASDAQ"},
        {"symbol": "^RUT", "name": "Russell 2000"},
    ],
    "Indian": [
        {"symbol": "RELIANCE.NS", "name": "Reliance Industries"},
        {"symbol": "TCS.NS", "name": "Tata Consultancy Services"},
        {"symbol": "INFY.NS", "name": "Infosys Limited"},
        {"symbol": "HDFCBANK.NS", "name": "HDFC Bank"},
        {"symbol": "ICICIBANK.NS", "name": "ICICI Bank"},
        {"symbol": "WIPRO.NS", "name": "Wipro Limited"},
        {"symbol": "BHARTIARTL.NS", "name": "Bharti Airtel"},
        {"symbol": "ITC.NS", "name": "ITC Limited"},
        {"symbol": "SBIN.NS", "name": "State Bank of India"},
        {"symbol": "TATAMOTORS.NS", "name": "Tata Motors"},
    ]
}

def get_all_symbols():
    symbols = []
    for sector, stocks in STOCK_SYMBOLS.items():
        for stock in stocks:
            symbols.append({**stock, "sector": sector})
    return symbols

def search_symbols(query):
    query = query.upper()
    results = []
    for sector, stocks in STOCK_SYMBOLS.items():
        for stock in stocks:
            if query in stock['symbol'].upper() or query in stock['name'].upper():
                results.append({**stock, "sector": sector})
    return results[:20]

def serialize_doc(doc):
    if doc is None:
        return None
    doc['_id'] = str(doc['_id'])
    return doc

# -----------------------------
# Auth Routes
# -----------------------------
@app.route("/api/auth/signup", methods=["POST"])
def signup_user():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")
    if not email or not password:
        return jsonify({"error": "Email and password required"}), 400

    hashed = generate_password_hash(password)
    try:
        collections['users'].insert_one({
            "email": email,
            "password": hashed,
            "created_at": datetime.now()
        })
        return jsonify({"message": "Signup successful"}), 201
    except Exception as e:
        return jsonify({"error": "Email already exists"}), 400

@app.route("/api/auth/login", methods=["POST"])
def login_user():
    data = request.get_json()
    email = data.get("email")
    password = data.get("password")
    user = collections['users'].find_one({"email": email})
    if user and check_password_hash(user["password"], password):
        return jsonify({"message": "Login successful", "user_id": str(user["_id"])}), 200
    return jsonify({"error": "Invalid email or password"}), 401

# -----------------------------
# Stock API endpoints
# -----------------------------
@app.route('/api/symbols', methods=['GET'])
def get_symbols():
    sector = request.args.get('sector')
    search = request.args.get('search')
    if search:
        return jsonify(search_symbols(search)), 200
    if sector and sector in STOCK_SYMBOLS:
        return jsonify(STOCK_SYMBOLS[sector]), 200
    return jsonify(get_all_symbols()), 200

@app.route('/api/sectors', methods=['GET'])
def get_sectors():
    sectors = [{"name": s, "count": len(stocks)} for s, stocks in STOCK_SYMBOLS.items()]
    return jsonify(sectors), 200

# -----------------------------
# Stock Data Fetch
# -----------------------------
def fetch_stock_data_safe(symbol, period="1y"):
    try:
        stock = yf.Ticker(symbol)
        hist = stock.history(period=period)
        if hist.empty:
            return None, "No data found for symbol"
        info = stock.info
        data = []
        for index, row in hist.iterrows():
            data.append({
                'date': index.strftime('%Y-%m-%d'),
                'open': float(row['Open']),
                'high': float(row['High']),
                'low': float(row['Low']),
                'close': float(row['Close']),
                'volume': int(row['Volume'])
            })
        return {
            'symbol': symbol,
            'name': info.get('longName', info.get('shortName', symbol)),
            'sector': info.get('sector', 'Unknown'),
            'current_price': float(hist['Close'].iloc[-1]),
            'previous_close': info.get('previousClose', float(hist['Close'].iloc[-2]) if len(hist) > 1 else None),
            'market_cap': info.get('marketCap', None),
            'pe_ratio': info.get('trailingPE', None),
            'data': data
        }, None
    except Exception as e:
        return None, str(e)

@app.route('/api/get_stock_data/<symbol>', methods=['GET'])
def get_stock_data(symbol):
    try:
        if not symbol:
            return jsonify({'error': 'Ticker symbol is required'}), 400
        period = request.args.get('period', '1y')
        stock_data, error = fetch_stock_data_safe(symbol, period)
        if error:
            return jsonify({'error': error}), 404
        query = {'ticker': symbol, 'date': datetime.now().strftime('%Y-%m-%d')}
        update = {
            '$set': {
                'ticker': symbol,
                'data': stock_data['data'],
                'current_price': stock_data['current_price'],
                'fetched_at': datetime.now()
            }
        }
        collections['stock_data'].update_one(query, update, upsert=True)
        return jsonify(stock_data), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# -----------------------------
# Watchlist
# -----------------------------
@app.route('/api/watchlist/<user_id>', methods=['GET'])
def get_watchlist(user_id):
    try:
        watchlist = list(collections['watchlist'].find({'user_id': user_id}))
        return jsonify([serialize_doc(w) for w in watchlist]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/watchlist', methods=['POST'])
def add_to_watchlist():
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        symbol = data.get('symbol')
        company_name = data.get('company_name', symbol)
        if not user_id or not symbol:
            return jsonify({'error': 'user_id and symbol required'}), 400
        existing = collections['watchlist'].find_one({'user_id': user_id, 'symbol': symbol})
        if existing:
            return jsonify({'error': 'Already in watchlist'}), 400
        result = collections['watchlist'].insert_one({
            'user_id': user_id,
            'symbol': symbol,
            'company_name': company_name,
            'added_at': datetime.now()
        })
        return jsonify({'message': 'Added to watchlist', 'id': str(result.inserted_id)}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/watchlist/<user_id>/<symbol>', methods=['DELETE'])
def remove_from_watchlist(user_id, symbol):
    try:
        result = collections['watchlist'].delete_one({'user_id': user_id, 'symbol': symbol})
        if result.deleted_count == 0:
            return jsonify({'error': 'Not found in watchlist'}), 404
        return jsonify({'message': 'Removed from watchlist'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# -----------------------------
# Chat Messages
# -----------------------------
@app.route('/api/chat/<user_id>', methods=['GET'])
def get_chat_history(user_id):
    try:
        messages = list(collections['chat_messages'].find({'user_id': user_id}).sort('created_at', ASCENDING).limit(100))
        return jsonify([serialize_doc(m) for m in messages]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def save_chat_message():
    try:
        data = request.get_json()
        user_id = data.get('user_id')
        content = data.get('content')
        role = data.get('role', 'user')
        if not user_id or not content:
            return jsonify({'error': 'user_id and content required'}), 400
        result = collections['chat_messages'].insert_one({
            'user_id': user_id,
            'content': content,
            'role': role,
            'created_at': datetime.now()
        })
        return jsonify({'message': 'Message saved', 'id': str(result.inserted_id)}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# -----------------------------
# Predictions
# -----------------------------
@app.route('/api/predict', methods=['POST'])
def predict_stock():
    try:
        data = request.get_json()
        symbol = data.get('symbol')
        user_id = data.get('user_id', 'anonymous')
        model_type = data.get('model_type', 'RandomForest')
        if not symbol:
            return jsonify({'error': 'Symbol is required'}), 400

        stock = yf.Ticker(symbol)
        hist = stock.history(period="1y")
        if hist.empty:
            return jsonify({'error': 'Stock symbol not found'}), 404

        df = hist[['Close']].copy()
        df['Prediction'] = df['Close'].shift(-1)
        df = df.dropna()
        X = np.array(df[['Close']])
        y = np.array(df['Prediction'])
        split = int(0.8 * len(X))
        X_train, X_test = X[:split], X[split:]
        y_train, y_test = y[:split], y[split:]
        scaler = MinMaxScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)

        if model_type == 'SVM':
            model = SVR(kernel='rbf', C=1e3, gamma=0.1)
        elif model_type == 'DecisionTree':
            model = DecisionTreeRegressor(random_state=42)
        else:
            model = RandomForestRegressor(n_estimators=100, random_state=42)
            model_type = 'RandomForest'

        model.fit(X_train_scaled, y_train)
        last_price = np.array([[hist['Close'].iloc[-1]]])
        last_price_scaled = scaler.transform(last_price)
        prediction = model.predict(last_price_scaled)[0]

        train_score = model.score(X_train_scaled, y_train)
        test_score = model.score(X_test_scaled, y_test)
        confidence = max(0, min(1, (train_score + test_score) / 2))

        current_price = float(hist['Close'].iloc[-1])
        predicted_price = float(prediction)
        price_change = ((predicted_price - current_price) / current_price) * 100

        if price_change > 2:
            recommendation = 'BUY'
        elif price_change < -2:
            recommendation = 'SELL'
        else:
            recommendation = 'HOLD'

        response = {
            'symbol': symbol,
            'current_price': current_price,
            'predicted_price': predicted_price,
            'confidence': confidence,
            'recommendation': recommendation,
            'model_type': model_type
        }

        collections['stock_predictions'].insert_one({
            'symbol': symbol,
            'user_id': user_id,
            'predicted_price': predicted_price,
            'recommendation': recommendation,
            'confidence': confidence,
            'model_type': model_type,
            'predicted_at': datetime.now()
        })

        return jsonify(response), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

# -----------------------------
# Health and DB Info
# -----------------------------
@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()}), 200

@app.route("/api/db-info", methods=["GET"])
def database_info():
    try:
        info = {
            "users": collections['users'].count_documents({}),
            "watchlist": collections['watchlist'].count_documents({}),
            "stock_data": collections['stock_data'].count_documents({}),
            "chat_messages": collections['chat_messages'].count_documents({}),
            "stock_predictions": collections['stock_predictions'].count_documents({}),
        }
        return jsonify(info), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# -----------------------------
# Run Flask
# -----------------------------
if __name__ == "__main__":
    print("🚀 Starting Flask Backend with MongoDB...")
    app.run(host="0.0.0.0", port=5000, debug=True)
