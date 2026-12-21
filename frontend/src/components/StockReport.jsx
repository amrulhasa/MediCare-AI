
import { useCallback, useEffect, useState } from "react";
import {
  RefreshCw,
  Pill,
  Boxes,
  Banknote,
  AlertTriangle,
  CalendarX,
  TrendingUp,
  Package,
  AlertCircle,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const formatMoney = (value) =>
  `৳${Number(value || 0).toFixed(2)}`;

function SummaryCard({ title, value, icon: Icon, color }) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-gray-500">{title}</p>
          <h3 className="mt-2 text-2xl font-bold text-gray-800">
            {value}
          </h3>
        </div>

        <div className={`rounded-xl p-3 ${color}`}>
          <Icon size={22} />
        </div>
      </div>
    </div>
  );
}

function Section({ title, icon: Icon, children }) {
  return (
    <section className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
      <div className="flex items-center gap-2 border-b border-gray-200 p-5">
        <Icon size={19} className="text-emerald-600" />
        <h3 className="font-semibold text-gray-800">{title}</h3>
      </div>

      {children}
    </section>
  );
}

function EmptyState({ message }) {
  return (
    <p className="py-8 text-center text-sm text-gray-500">
      {message}
    </p>
  );
}

export default function StockReport() {
  const { accessToken } = useAuth();

  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadReport = useCallback(async (isRefresh = false) => {
    if (!accessToken) return;

    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const response = await apiRequest(
        "/api/reports/stock-report/",
        { token: accessToken }
      );

      setReport(response);
    } catch (err) {
      setError(err.message || "Failed to load stock report.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  if (loading) {
    return (
      <div className="flex items-center justify-center rounded-xl bg-white p-12 shadow-sm">
        <RefreshCw
          className="mr-2 animate-spin text-emerald-600"
          size={20}
        />
        <span className="text-sm text-gray-600">
          Loading stock report...
        </span>
      </div>
    );
  }

  const summary = report || {};
  const lowStockMedicines = summary.low_stock_medicines || [];

  return (
    <section className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">
            Stock Report
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Monitor available inventory, stock value, low-stock medicines
            and expired stock.
          </p>
        </div>

        <button
          type="button"
          onClick={() => loadReport(true)}
          disabled={refreshing}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-gray-300 bg-white px-4 py-2.5 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <RefreshCw
            size={16}
            className={refreshing ? "animate-spin" : ""}
          />

          {refreshing ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {/* Error Message */}
      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={18} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Stock Summary */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <SummaryCard
          title="Total Medicines"
          value={summary.total_medicines ?? 0}
          icon={Pill}
          color="bg-blue-50 text-blue-600"
        />

        <SummaryCard
          title="Available Stock Quantity"
          value={summary.total_stock_quantity ?? 0}
          icon={Boxes}
          color="bg-indigo-50 text-indigo-600"
        />

        <SummaryCard
          title="Low Stock Medicines"
          value={summary.low_stock_medicines_count ?? 0}
          icon={AlertTriangle}
          color="bg-yellow-50 text-yellow-700"
        />

        <SummaryCard
          title="Expired Stock Quantity"
          value={summary.expired_stock_quantity ?? 0}
          icon={CalendarX}
          color="bg-red-50 text-red-600"
        />

        <SummaryCard
          title="Available Stock Selling Value"
          value={formatMoney(summary.available_stock_value)}
          icon={TrendingUp}
          color="bg-green-50 text-green-600"
        />

        <SummaryCard
          title="Inventory Purchase Cost"
          value={formatMoney(summary.inventory_cost_value)}
          icon={Banknote}
          color="bg-purple-50 text-purple-600"
        />
      </div>

      {/* Low Stock Medicines */}
      <Section title="Low Stock Medicines" icon={AlertTriangle}>
        {lowStockMedicines.length === 0 ? (
          <EmptyState message="No low-stock medicines found." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[600px] text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Medicine Name</th>
                  <th className="px-5 py-3 text-center">
                    Current Stock
                  </th>
                  <th className="px-5 py-3 text-center">
                    Reorder Level
                  </th>
                  <th className="px-5 py-3 text-center">
                    Status
                  </th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {lowStockMedicines.map((medicine, index) => (
                  <tr
                    key={`${medicine.medicine_name}-${index}`}
                    className="hover:bg-gray-50"
                  >
                    <td className="px-5 py-4 font-medium text-gray-800">
                      {medicine.medicine_name}
                    </td>

                    <td className="px-5 py-4 text-center font-semibold text-red-600">
                      {medicine.current_stock ?? 0}
                    </td>

                    <td className="px-5 py-4 text-center text-gray-600">
                      {medicine.reorder_level ?? 0}
                    </td>

                    <td className="px-5 py-4 text-center">
                      <span className="inline-flex rounded-full bg-red-100 px-2.5 py-1 text-xs font-semibold text-red-700">
                        Low Stock
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Section>

      {/* Inventory Information */}
      <Section title="Inventory Valuation" icon={Package}>
        <div className="grid grid-cols-1 gap-4 p-5 sm:grid-cols-2">
          <div className="rounded-lg bg-green-50 p-4">
            <p className="text-sm font-medium text-green-700">
              Potential Selling Value
            </p>

            <p className="mt-2 text-xl font-bold text-green-800">
              {formatMoney(summary.available_stock_value)}
            </p>

            <p className="mt-1 text-xs text-green-700">
              Based on available stock and medicine selling prices.
            </p>
          </div>

          <div className="rounded-lg bg-purple-50 p-4">
            <p className="text-sm font-medium text-purple-700">
              Actual Inventory Cost
            </p>

            <p className="mt-2 text-xl font-bold text-purple-800">
              {formatMoney(summary.inventory_cost_value)}
            </p>

            <p className="mt-1 text-xs text-purple-700">
              Based on available batches and their purchase prices.
            </p>
          </div>
        </div>
      </Section>
    </section>
  );
}
