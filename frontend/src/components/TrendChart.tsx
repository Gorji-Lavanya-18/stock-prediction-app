/* eslint-disable @typescript-eslint/no-explicit-any */
import { useEffect, useState } from "react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { Loader2 } from "lucide-react";
import { fetchStockData } from "@/services/stockApi";

interface TrendChartProps {
  selectedStock: string | null;
}

const TrendChart = ({ selectedStock }: TrendChartProps) => {
  const [data, setData] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!selectedStock) return;

    const loadStock = async () => {
      setLoading(true);
      try {
        const stock = await fetchStockData(selectedStock);
        if (!stock.history || stock.history.length === 0) {
          setData([]);
          return;
        }

        const chartData = stock.history.slice(-30).map((item: any) => ({
          date: new Date(item.date).toLocaleDateString(), // format date
          price: item.close_price, // match backend field
        }));

        setData(chartData);
      } catch (err) {
        console.error("TrendChart fetch error:", err);
        setData([]);
      } finally {
        setLoading(false);
      }
    };

    loadStock();
  }, [selectedStock]);

  if (loading) return <div className="flex justify-center items-center h-64"><Loader2 className="animate-spin w-8 h-8 text-primary" /></div>;

  if (!data.length) return <p className="text-muted-foreground">No data available</p>;

  return (
    <ResponsiveContainer width="100%" height={300}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="colorPrice" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.3} />
            <stop offset="95%" stopColor="#06b6d4" stopOpacity={0} />
          </linearGradient>
        </defs>
        <XAxis dataKey="date" />
        <YAxis />
        <CartesianGrid strokeDasharray="3 3" />
        <Tooltip />
        <Area type="monotone" dataKey="price" stroke="#06b6d4" fill="url(#colorPrice)" />
      </AreaChart>
    </ResponsiveContainer>
  );
};

export default TrendChart;
