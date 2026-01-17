/* eslint-disable @typescript-eslint/no-explicit-any */
import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { supabase } from "@/integrations/supabase/client";
import Navbar from "@/components/Navbar";
import StockSearch from "@/components/StockSearch";
import TrendChart from "@/components/TrendChart";
import Watchlist from "@/components/Watchlist";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { getPrediction } from "@/services/stockApi";
import { useToast } from "@/hooks/use-toast";
import { Loader2 } from "lucide-react";

const Dashboard = () => {
  const [user, setUser] = useState<any>(null);
  const [selectedStock, setSelectedStock] = useState<string>("");
  const [prediction, setPrediction] = useState<any>(null);
  const [modelType, setModelType] = useState<"SVM" | "DecisionTree" | "RandomForest" | "LSTM">("RandomForest");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { toast } = useToast();

  // Check session on mount
  useEffect(() => {
    const checkSession = async () => {
      const { data: { session } } = await supabase.auth.getSession();
      if (!session?.user) {
        navigate("/auth");
      } else {
        setUser(session.user);
      }
    };

    checkSession();

    const { data: subscription } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!session?.user) {
        navigate("/auth");
      } else {
        setUser(session.user);
      }
    });

    return () => subscription.subscription.unsubscribe();
  }, [navigate]);

  const handleSelectStock = (symbol: string) => {
    setSelectedStock(symbol);
    setPrediction(null);
  };

  const handlePredict = async () => {
    if (!selectedStock || !user) return;

    setLoading(true);
    try {
      const result = await getPrediction(selectedStock, user.id, modelType);
      setPrediction(result);
      toast({
        title: "Prediction Complete",
        description: `Predicted price for ${selectedStock}: $${result.predicted_price.toFixed(2)}`,
      });
    } catch (error: unknown) {
      if (error instanceof Error) {
        toast({
          title: "Prediction Failed",
          description: error.message,
          variant: "destructive",
        });
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      <Navbar user={user} />

      <div className="container mx-auto px-4 py-8">
        <h1 className="text-4xl font-bold mb-8 bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">
          Stock Analysis Dashboard
        </h1>

        <div className="grid lg:grid-cols-3 gap-6">
          {/* Left Column */}
          <div className="lg:col-span-2 space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>Search Stock</CardTitle>
              </CardHeader>
              <CardContent>
                <StockSearch onSelectStock={handleSelectStock} />
              </CardContent>
            </Card>

            {selectedStock && (
              <>
                <Card>
                  <CardHeader>
                    <CardTitle>AI Prediction for {selectedStock}</CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex gap-4">
                      <Select value={modelType} onValueChange={(value) => setModelType(value as any)}>
                        <SelectTrigger className="w-[200px]">
                          <SelectValue placeholder="Select Model" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="SVM">SVM</SelectItem>
                          <SelectItem value="DecisionTree">Decision Tree</SelectItem>
                          <SelectItem value="RandomForest">Random Forest</SelectItem>
                          <SelectItem value="LSTM">LSTM</SelectItem>
                        </SelectContent>
                      </Select>

                      <Button onClick={handlePredict} disabled={loading}>
                        {loading ? (
                          <>
                            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                            Predicting...
                          </>
                        ) : (
                          "Get Prediction"
                        )}
                      </Button>
                    </div>

                    {prediction && (
                      <div className="mt-4 p-4 bg-card rounded-lg border">
                        <div className="grid grid-cols-2 gap-4">
                          <div>
                            <p className="text-sm text-muted-foreground">Current Price</p>
                            <p className="text-2xl font-bold">${prediction.current_price.toFixed(2)}</p>
                          </div>
                          <div>
                            <p className="text-sm text-muted-foreground">Predicted Price</p>
                            <p className="text-2xl font-bold text-primary">${prediction.predicted_price.toFixed(2)}</p>
                          </div>
                          <div>
                            <p className="text-sm text-muted-foreground">Model Type</p>
                            <p className="text-lg font-semibold">{prediction.model_type}</p>
                          </div>
                          <div>
                            <p className="text-sm text-muted-foreground">Confidence</p>
                            <p className="text-lg font-semibold">{(prediction.confidence * 100).toFixed(1)}%</p>
                          </div>
                        </div>
                      </div>
                    )}
                  </CardContent>
                </Card>

                <TrendChart selectedStock={selectedStock} />
              </>
            )}
          </div>

          {/* Right Column - Watchlist */}
          <div>
            <Watchlist
              userId={user?.id || ""}
              onSelectStock={handleSelectStock}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;
