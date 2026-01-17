const API_BASE = import.meta.env.VITE_FLASK_API_URL;

export const fetchStockData = async (symbol: string) => {
  const response = await fetch(`${API_BASE}/api/get_stock_data/${symbol}`);
  if (!response.ok) {
    const data = await response.json();
    throw new Error(data.error || "Failed to fetch stock data");
  }
  return response.json();
};

export const getPrediction = async (symbol: string, userId: string, modelType: string) => {
  const response = await fetch(`${API_BASE}/api/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symbol, user_id: userId, model_type: modelType }),
  });

  if (!response.ok) {
    const data = await response.json();
    throw new Error(data.error || "Prediction failed");
  }
  return response.json();
};
