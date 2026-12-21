import { useCallback, useEffect, useState } from "react";
import { History, RefreshCw, TrendingUp } from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";
import { canAccessAIFeature } from "../config/dashboardConfig";

function formatMonth(value) {
  if (!value) return "—";

  const [year, month] = value.split("-");

  return new Date(Number(year), Number(month) - 1, 1)
    .toLocaleDateString("en-US", {
      month: "long",
      year: "numeric",
    });
}

function formatDate(value) {
  if (!value) return "—";

  return new Date(value).toLocaleString("en-BD", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function ForecastHistory() {
  const { user, accessToken } = useAuth();

  const canViewHistory = canAccessAIFeature(
    user?.role,
    "forecast_history"
  );

  const [history, setHistory] = useState([]);
  const [totalForecasts, setTotalForecasts] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadHistory = useCallback(async () => {
    if (!accessToken) return;

    setLoading(true);
    setError("");

    try {
      const response = await apiRequest(
        "/api/ai/demand-prediction-history/",
        {
          token: accessToken,
        }
      );

      setHistory(
        Array.isArray(response?.history)
          ? response.history
          : []
      );

      setTotalForecasts(response?.total_forecasts ?? 0);
    } catch (err) {
      setError(
        err.message || "Unable to load forecast history."
      );
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  if (!canViewHistory) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
        You do not have permission to access forecast history.
      </div>
    );
  }

  return (
    <section className="space-y-5">
      <div className="rounded-xl bg-white p-5 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-purple-50 p-3 text-purple-600">
              <History size={24} />
            </div>

            <div>
              <h2 className="text-lg font-semibold text-gray-800">
                Demand Forecast History
              </h2>

              <p className="mt-1 text-sm text-gray-500">
                Review previously generated medicine demand forecasts.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={loadHistory}
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            <RefreshCw
              size={15}
              className={loading ? "animate-spin" : ""}
            />
            Refresh
          </button>
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <div className="rounded-lg bg-purple-50 p-4">
            <p className="text-sm text-purple-700">
              Total Forecasts
            </p>

            <p className="mt-2 text-3xl font-bold text-purple-800">
              {totalForecasts}
            </p>
          </div>

          <div className="rounded-lg bg-blue-50 p-4">
            <p className="text-sm text-blue-700">
              Displayed Records
            </p>

            <p className="mt-2 text-3xl font-bold text-blue-800">
              {history.length}
            </p>
          </div>
        </div>

        {error && (
          <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}
      </div>

      <div className="overflow-hidden rounded-xl bg-white shadow-sm">
        <div className="border-b border-gray-200 p-5">
          <div className="flex items-center gap-2">
            <TrendingUp size={19} className="text-blue-600" />

            <h3 className="font-semibold text-gray-800">
              Forecast Records
            </h3>
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-2 p-10 text-sm text-gray-500">
            <RefreshCw size={17} className="animate-spin" />
            Loading forecast history...
          </div>
        ) : history.length === 0 ? (
          <div className="p-10 text-center">
            <History
              size={35}
              className="mx-auto text-gray-300"
            />

            <p className="mt-3 font-medium text-gray-700">
              No forecast history found
            </p>

            <p className="mt-1 text-sm text-gray-500">
              Generate a demand prediction to create your first record.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Medicine</th>
                  <th className="px-5 py-3">Forecast Month</th>
                  <th className="px-5 py-3 text-right">
                    Predicted Quantity
                  </th>
                  <th className="px-5 py-3">Model</th>
                  <th className="px-5 py-3">Generated At</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {history.map((item, index) => (
                  <tr
                    key={`${item.medicine_id}-${item.forecast_month}-${index}`}
                    className="hover:bg-gray-50"
                  >
                    <td className="px-5 py-4 font-medium text-gray-800">
                      {item.medicine_name}
                    </td>

                    <td className="px-5 py-4 text-gray-600">
                      {formatMonth(item.forecast_month)}
                    </td>

                    <td className="px-5 py-4 text-right font-semibold text-blue-700">
                      {item.predicted_quantity}
                    </td>

                    <td className="px-5 py-4 text-gray-600">
                      {item.model_name}
                    </td>

                    <td className="whitespace-nowrap px-5 py-4 text-gray-500">
                      {formatDate(item.generated_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <p className="text-xs text-gray-500">
        The API returns up to the latest 100 forecast records for your pharmacy.
      </p>
    </section>
  );
}