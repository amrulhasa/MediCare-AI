import { useCallback, useEffect, useState } from "react";
import { Activity, BrainCircuit, RefreshCw, TrendingUp } from "lucide-react";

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

export default function DemandPrediction() {
  const { user, accessToken } = useAuth();

  const canPredict = canAccessAIFeature(
    user?.role,
    "demand_prediction"
  );

  const [medicines, setMedicines] = useState([]);
  const [medicineId, setMedicineId] = useState("");
  const [loadingMedicines, setLoadingMedicines] = useState(true);
  const [predicting, setPredicting] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  const loadMedicines = useCallback(async () => {
    if (!accessToken) return;

    setLoadingMedicines(true);
    setError("");

    try {
      const response = await apiRequest("/api/medicines/", {
        token: accessToken,
      });

      const list = Array.isArray(response)
        ? response
        : response?.results ?? [];

      const activeMedicines = list.filter(
        (medicine) => medicine.is_active !== false
      );

      setMedicines(activeMedicines);
    } catch (err) {
      setError(err.message || "Unable to load medicines.");
    } finally {
      setLoadingMedicines(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadMedicines();
  }, [loadMedicines]);

  async function handlePrediction(event) {
    event.preventDefault();

    if (!accessToken || !canPredict || !medicineId) {
      return;
    }

    setPredicting(true);
    setError("");
    setResult(null);

    try {
      const response = await apiRequest(
        "/api/ai/demand-prediction/",
        {
          method: "POST",
          body: {
            medicine_id: medicineId,
          },
          token: accessToken,
        }
      );

      setResult(response);
    } catch (err) {
      setError(err.message || "Demand prediction failed.");
    } finally {
      setPredicting(false);
    }
  }

  if (!canPredict) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
        You do not have permission to access demand prediction.
      </div>
    );
  }

  return (
    <section className="space-y-6">
      <div className="rounded-xl bg-white p-5 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-50 p-3 text-blue-600">
            <BrainCircuit size={25} />
          </div>

          <div>
            <h2 className="text-lg font-semibold text-gray-800">
              Medicine Demand Prediction
            </h2>

            <p className="mt-1 text-sm text-gray-500">
              Estimate next month's medicine demand from historical sales.
            </p>
          </div>
        </div>

        <div className="mt-5 rounded-lg border border-blue-100 bg-blue-50 p-4">
          <p className="text-sm font-medium text-blue-800">
            Forecasting method: 3-Month Moving Average
          </p>

          <p className="mt-1 text-xs text-blue-700">
            Uses the latest three completed calendar months.
            At least three months with actual sales are required
            within the six-month history.
          </p>
        </div>

        <form onSubmit={handlePrediction} className="mt-5 space-y-4">
          <div>
            <label
              htmlFor="demand-medicine"
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              Select Medicine
            </label>

            <select
              id="demand-medicine"
              value={medicineId}
              onChange={(event) => {
                setMedicineId(event.target.value);
                setResult(null);
                setError("");
              }}
              disabled={loadingMedicines || predicting}
              required
              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
            >
              <option value="">Choose a medicine</option>

              {medicines.map((medicine) => (
                <option key={medicine.id} value={medicine.id}>
                  {medicine.name}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              type="submit"
              disabled={!medicineId || predicting || loadingMedicines}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {predicting ? (
                <>
                  <RefreshCw size={16} className="animate-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <TrendingUp size={16} />
                  Generate Forecast
                </>
              )}
            </button>

            <button
              type="button"
              onClick={loadMedicines}
              disabled={loadingMedicines || predicting}
              className="inline-flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2.5 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50"
            >
              <RefreshCw
                size={15}
                className={loadingMedicines ? "animate-spin" : ""}
              />
              Refresh Medicines
            </button>
          </div>
        </form>

        {error && (
          <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
            {error}
          </div>
        )}

        {!loadingMedicines && medicines.length === 0 && (
          <p className="mt-4 text-sm text-gray-500">
            No active medicines are available for prediction.
          </p>
        )}
      </div>

      {result && (
        <>
          {result.saved ? (
            <div className="rounded-xl border border-green-200 bg-white p-5 shadow-sm">
              <div className="flex items-center gap-3">
                <div className="rounded-xl bg-green-50 p-3 text-green-600">
                  <Activity size={24} />
                </div>

                <div>
                  <h3 className="font-semibold text-gray-800">
                    Forecast Generated Successfully
                  </h3>

                  <p className="text-sm text-gray-500">
                    {result.medicine}
                  </p>
                </div>
              </div>

              <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <div className="rounded-lg bg-blue-50 p-4">
                  <p className="text-xs text-blue-700">
                    Predicted Quantity
                  </p>

                  <p className="mt-2 text-3xl font-bold text-blue-800">
                    {result.predicted_quantity}
                  </p>

                  <p className="mt-1 text-xs text-blue-700">
                    Units
                  </p>
                </div>

                <div className="rounded-lg bg-purple-50 p-4">
                  <p className="text-xs text-purple-700">
                    Forecast Month
                  </p>

                  <p className="mt-2 text-lg font-bold text-purple-800">
                    {formatMonth(result.forecast_month)}
                  </p>
                </div>

                <div className="rounded-lg bg-gray-50 p-4">
                  <p className="text-xs text-gray-500">
                    Forecasting Model
                  </p>

                  <p className="mt-2 text-sm font-semibold text-gray-800">
                    {result.model_name}
                  </p>

                  <p className="mt-1 text-xs text-gray-500">
                    Based on {result.based_on_months} months with sales
                  </p>
                </div>
              </div>

              <p className="mt-4 text-xs text-gray-500">
                This is a statistical estimate based on past sales,
                not a guarantee of future demand.
              </p>
            </div>
          ) : (
            <div className="rounded-xl border border-amber-200 bg-amber-50 p-5">
              <h3 className="font-semibold text-amber-800">
                Insufficient Sales History
              </h3>

              <p className="mt-2 text-sm text-amber-700">
                {result.message}
              </p>
            </div>
          )}

          {Array.isArray(result.historical_sales) &&
            result.historical_sales.length > 0 && (
              <div className="overflow-hidden rounded-xl bg-white shadow-sm">
                <div className="border-b border-gray-200 p-5">
                  <h3 className="font-semibold text-gray-800">
                    Historical Monthly Sales
                  </h3>

                  <p className="mt-1 text-sm text-gray-500">
                    Completed calendar months used for forecasting.
                  </p>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                      <tr>
                        <th className="px-5 py-3">Month</th>
                        <th className="px-5 py-3 text-right">
                          Quantity Sold
                        </th>
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-gray-100">
                      {result.historical_sales.map((item) => (
                        <tr key={item.month}>
                          <td className="px-5 py-3 text-gray-700">
                            {formatMonth(item.month)}
                          </td>

                          <td className="px-5 py-3 text-right font-medium text-gray-800">
                            {item.quantity_sold}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
        </>
      )}
    </section>
  );
}