const API_URL = import.meta.env.VITE_FLASK_API_URL || 'http://localhost:5000';

// Token management
export const getToken = (): string | null => {
  return localStorage.getItem('auth_token');
};

export const setToken = (token: string): void => {
  localStorage.setItem('auth_token', token);
};

export const removeToken = (): void => {
  localStorage.removeItem('auth_token');
};

// API request helper
const apiRequest = async (
  endpoint: string,
  options: RequestInit = {}
): Promise<unknown> => {
  const token = getToken();
  
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  
  if (options.headers instanceof Headers) {
    options.headers.forEach((value, key) => {
      headers[key] = value;
    });
  } else if (options.headers) {
    Object.assign(headers, options.headers);
  }
  
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  
  const response = await fetch(`${API_URL}${endpoint}`, {
    ...options,
    headers,
  });
  
  const data = await response.json();
  
  if (!response.ok) {
    throw new Error(data.error || 'Request failed');
  }
  
  return data;
};

// ============================================
// AUTH API
// ============================================

export const authApi = {
  signup: async (email: string, password: string, fullName: string) => {
    const data = await apiRequest('/api/auth/signup', {
      method: 'POST',
      body: JSON.stringify({ email, password, full_name: fullName }),
    });
    if ((data as Record<string, unknown>).access_token) {
      setToken((data as Record<string, string>).access_token);
    }
    return data;
  },
  
  login: async (email: string, password: string) => {
    const data = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if ((data as Record<string, unknown>).access_token) {
      setToken((data as Record<string, string>).access_token);
    }
    return data;
  },
  
  logout: async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' });
    } finally {
      removeToken();
    }
  },
  
  getCurrentUser: async () => {
    return apiRequest('/api/auth/me');
  },
};

// ============================================
// PROFILE API
// ============================================

export const profileApi = {
  getProfile: async () => {
    return apiRequest('/api/profile');
  },
  
  updateProfile: async (data: { full_name?: string; email?: string }) => {
    return apiRequest('/api/profile', {
      method: 'PUT',
      body: JSON.stringify(data),
    });
  },
};

// ============================================
// STOCK API
// ============================================

export const stockApi = {
  getSymbols: async (sector?: string, search?: string) => {
    const params = new URLSearchParams();
    if (sector) params.append('sector', sector);
    if (search) params.append('search', search);
    return apiRequest(`/api/symbols?${params}`);
  },
  
  getSectors: async () => {
    return apiRequest('/api/sectors');
  },
  
  getStockData: async (symbol: string, period: string = '1y') => {
    return apiRequest(`/api/get_stock_data/${symbol}?period=${period}`);
  },
  
  getMultipleStocks: async (symbols: string[]) => {
    return apiRequest('/api/get_multiple_stocks', {
      method: 'POST',
      body: JSON.stringify({ symbols }),
    });
  },
  
  getMarketOverview: async () => {
    return apiRequest('/api/market_overview');
  },
  
  getSectorStocks: async (sector: string, limit: number = 10) => {
    return apiRequest(`/api/get_sector_stocks/${sector}?limit=${limit}`);
  },
  
  searchStocks: async (query: string) => {
    return apiRequest(`/api/search/${query}`);
  },
};

// ============================================
// WATCHLIST API
// ============================================

export const watchlistApi = {
  getWatchlist: async () => {
    return apiRequest('/api/watchlist');
  },
  
  addToWatchlist: async (symbol: string) => {
    return apiRequest('/api/watchlist', {
      method: 'POST',
      body: JSON.stringify({ symbol }),
    });
  },
  
  removeFromWatchlist: async (symbol: string) => {
    return apiRequest(`/api/watchlist/${symbol}`, {
      method: 'DELETE',
    });
  },
};

// ============================================
// PREDICTION API
// ============================================

export const predictionApi = {
  predict: async (
    symbol: string,
    modelType: 'SVM' | 'DecisionTree' | 'RandomForest' = 'RandomForest'
  ) => {
    return apiRequest('/api/predict', {
      method: 'POST',
      body: JSON.stringify({ symbol, model_type: modelType }),
    });
  },
  
  getHistory: async (limit: number = 20) => {
    return apiRequest(`/api/predictions/history?limit=${limit}`);
  },
};

// ============================================
// CHAT API
// ============================================

export const chatApi = {
  getMessages: async (limit: number = 50) => {
    return apiRequest(`/api/chat/messages?limit=${limit}`);
  },
  
  saveMessage: async (role: string, content: string) => {
    return apiRequest('/api/chat/messages', {
      method: 'POST',
      body: JSON.stringify({ role, content }),
    });
  },
  
  clearMessages: async () => {
    return apiRequest('/api/chat/messages', {
      method: 'DELETE',
    });
  },
};

// ============================================
// HEALTH CHECK
// ============================================

export const checkBackendHealth = async (): Promise<boolean> => {
  try {
    const response = await fetch(`${API_URL}/health`);
    return response.ok;
  } catch {
    return false;
  }
};

export const fetchStockData = async (symbol: string) => {
  const res = await fetch(`http://localhost:5000/stock/${symbol}`);
  if (!res.ok) throw new Error("Failed to fetch stock data");
  return res.json();
};