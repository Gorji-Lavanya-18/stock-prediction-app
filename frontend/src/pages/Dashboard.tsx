import React, { useState, useEffect } from 'react';
import Navbar from '@/components/Navbar';
import { useAuth } from '@/contexts/AuthContext';
import { stockApi, watchlistApi, predictionApi } from '@/services/api';
import { useToast } from '@/hooks/use-toast';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { TrendingUp, TrendingDown, Plus, Trash2, Search, Brain } from 'lucide-react';

interface WatchlistItem {
  id: string;
  symbol: string;
  company_name: string;
  current_price?: number;
  change_percent?: number;
}

interface Prediction {
  symbol: string;
  predicted_price: number;
  current_price: number;
  confidence: number;
  model_type: string;
}

const Dashboard = () => {
  const { user } = useAuth();
  const { toast } = useToast();
  
  const [watchlist, setWatchlist] = useState<WatchlistItem[]>([]);
  const [searchSymbol, setSearchSymbol] = useState('');
  const [selectedSymbol, setSelectedSymbol] = useState('');
  const [modelType, setModelType] = useState<'RandomForest' | 'SVM' | 'DecisionTree'>('RandomForest');
  const [prediction, setPrediction] = useState<Prediction | null>(null);
  const [loading, setLoading] = useState(false);
  const [predicting, setPredicting] = useState(false);

  useEffect(() => {
    loadWatchlist();
  }, []);

  const loadWatchlist = async () => {
    try {
      setLoading(true);
      const data = await watchlistApi.getWatchlist();
      setWatchlist(data);
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    } finally {
      setLoading(false);
    }
  };

  const handleAddToWatchlist = async () => {
    if (!searchSymbol.trim()) return;
    
    try {
      await watchlistApi.addToWatchlist(searchSymbol.toUpperCase());
      toast({ title: 'Success', description: `${searchSymbol.toUpperCase()} added to watchlist` });
      setSearchSymbol('');
      loadWatchlist();
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    }
  };

  const handleRemoveFromWatchlist = async (symbol: string) => {
    try {
      await watchlistApi.removeFromWatchlist(symbol);
      toast({ title: 'Removed', description: `${symbol} removed from watchlist` });
      loadWatchlist();
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    }
  };

  const handlePredict = async () => {
    if (!selectedSymbol) {
      toast({ title: 'Error', description: 'Please select a stock', variant: 'destructive' });
      return;
    }
    
    try {
      setPredicting(true);
      const result = await predictionApi.predict(selectedSymbol, modelType);
      setPrediction(result);
      toast({ title: 'Prediction Complete', description: `${selectedSymbol} analyzed with ${modelType}` });
    } catch (error: any) {
      toast({ title: 'Error', description: error.message, variant: 'destructive' });
    } finally {
      setPredicting(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar />
      
      <main className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">
          Welcome back, {user?.full_name || 'Trader'}!
        </h1>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Watchlist Section */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5" />
                Your Watchlist
              </CardTitle>
            </CardHeader>
            <CardContent>
              {/* Add to Watchlist */}
              <div className="flex gap-2 mb-6">
                <Input
                  placeholder="Enter stock symbol (e.g., AAPL)"
                  value={searchSymbol}
                  onChange={(e) => setSearchSymbol(e.target.value.toUpperCase())}
                  className="flex-1"
                />
                <Button onClick={handleAddToWatchlist}>
                  <Plus className="h-4 w-4 mr-2" />
                  Add
                </Button>
              </div>

              {/* Watchlist Items */}
              {loading ? (
                <p className="text-muted-foreground">Loading...</p>
              ) : watchlist.length === 0 ? (
                <p className="text-muted-foreground">No stocks in watchlist. Add some to get started!</p>
              ) : (
                <div className="space-y-3">
                  {watchlist.map((item) => (
                    <div
                      key={item.id}
                      className="flex items-center justify-between p-4 bg-muted/50 rounded-lg cursor-pointer hover:bg-muted transition-colors"
                      onClick={() => setSelectedSymbol(item.symbol)}
                    >
                      <div>
                        <p className="font-semibold">{item.symbol}</p>
                        <p className="text-sm text-muted-foreground">{item.company_name}</p>
                      </div>
                      <div className="flex items-center gap-4">
                        {item.current_price && (
                          <div className="text-right">
                            <p className="font-medium">${item.current_price.toFixed(2)}</p>
                            <p className={`text-sm flex items-center ${
                              (item.change_percent || 0) >= 0 ? 'text-green-500' : 'text-red-500'
                            }`}>
                              {(item.change_percent || 0) >= 0 ? (
                                <TrendingUp className="h-3 w-3 mr-1" />
                              ) : (
                                <TrendingDown className="h-3 w-3 mr-1" />
                              )}
                              {Math.abs(item.change_percent || 0).toFixed(2)}%
                            </p>
                          </div>
                        )}
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleRemoveFromWatchlist(item.symbol);
                          }}
                        >
                          <Trash2 className="h-4 w-4 text-destructive" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Prediction Section */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Brain className="h-5 w-5" />
                ML Prediction
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <label className="text-sm font-medium mb-2 block">Stock Symbol</label>
                <Input
                  placeholder="e.g., AAPL"
                  value={selectedSymbol}
                  onChange={(e) => setSelectedSymbol(e.target.value.toUpperCase())}
                />
              </div>

              <div>
                <label className="text-sm font-medium mb-2 block">ML Model</label>
                <Select value={modelType} onValueChange={(v) => setModelType(v as any)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="RandomForest">Random Forest</SelectItem>
                    <SelectItem value="SVM">Support Vector Machine</SelectItem>
                    <SelectItem value="DecisionTree">Decision Tree</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <Button
                className="w-full"
                onClick={handlePredict}
                disabled={predicting || !selectedSymbol}
              >
                {predicting ? 'Analyzing...' : 'Get Prediction'}
              </Button>

              {prediction && (
                <div className="mt-6 p-4 bg-muted rounded-lg">
                  <h3 className="font-semibold text-lg mb-3">{prediction.symbol} Prediction</h3>
                  <div className="space-y-2">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Current Price:</span>
                      <span className="font-medium">${prediction.current_price.toFixed(2)}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Predicted Price:</span>
                      <span className={`font-bold ${
                        prediction.predicted_price > prediction.current_price
                          ? 'text-green-500'
                          : 'text-red-500'
                      }`}>
                        ${prediction.predicted_price.toFixed(2)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Confidence:</span>
                      <span className="font-medium">{(prediction.confidence * 100).toFixed(1)}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Model:</span>
                      <span className="font-medium">{prediction.model_type}</span>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
};

export default Dashboard;