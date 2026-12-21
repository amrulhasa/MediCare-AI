
import { useCallback, useEffect, useState } from "react";
import {
  CalendarDays,
  RefreshCw,
  ShoppingCart,
  Banknote,
  Package,
  TrendingUp,
  Receipt,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

function getToday() {
  const today = new Date();
  const year = today.getFullYear();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");

  return `${year}-${month}-${day}`;
}

function formatMoney(value) {
  return `৳${Number(value || 0).toFixed(2)}`;
}

function SummaryCard({ title, value, icon: Icon, color }) {
  const colors = {
    green: "bg-emerald-50 text-emerald-600",
    blue: "bg-blue-50 text-blue-600",
    purple: "bg-purple-50 text-purple-600",
    orange: "bg-orange-50 text-orange-600",
  };

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
      <div className="flex items-center justify-between">
        <p className="text-sm font-medium text-gray-500">{title}</p>
        <div className={`rounded-lg p-2 ${colors[color]}`}>
          <Icon size={20} />
        </div>
      </div>

      <p className="mt-3 text-2xl font-bold text-gray-900">{value}</p>
    </div>
  );
}

export default function DailySalesReport() {
  const { accessToken } = useAuth();

  const [selectedDate, setSelectedDate] = useState(getToday());
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");

  const loadReport = useCallback(async (isRefresh = false) => {
    if (!accessToken) {
      setError("Authentication required. Please login again.");
      setLoading(false);
      return;
    }

    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const response = await apiRequest(
        `/api/reports/daily-sales-report/?date=${selectedDate}`,
        { token: accessToken }
      );

      setReport(response);
    } catch (err) {
      setError(err.message || "Failed to load daily sales report.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [accessToken, selectedDate]);

  useEffect(() => {
    loadReport();
  }, [loadReport]);

  const summary = report?.summary || {};
  const details = report?.details || [];

  return (
    <section className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-gray-900">
            Daily Sales Report
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Review daily sales performance and transaction details.
          </p>
        </div>

        <button
          type="button"
          onClick={() => loadReport(true)}
          disabled={loading || refreshing}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-60"
        >
          <RefreshCw
            size={16}
            className={refreshing ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </div>

      <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
        <label className="mb-2 flex items-center gap-2 text-sm font-medium text-gray-700">
          <CalendarDays size={17} />
          Select Report Date
        </label>

        <input
          type="date"
          value={selectedDate}
          max={getToday()}
          onChange={(event) => setSelectedDate(event.target.value)}
          className="w-full max-w-xs rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
        />
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <div className="rounded-xl border border-gray-200 bg-white p-10 text-center text-sm text-gray-500">
          Loading daily sales report...
        </div>
      ) : !error && report ? (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <SummaryCard
              title="Total Sales"
              value={summary.total_sales ?? 0}
              icon={ShoppingCart}
              color="blue"
            />

            <SummaryCard
              title="Total Revenue"
              value={formatMoney(summary.total_revenue)}
              icon={Banknote}
              color="green"
            />

            <SummaryCard
              title="Items Sold"
              value={summary.total_items_sold ?? 0}
              icon={Package}
              color="purple"
            />

            <SummaryCard
              title="Average Sale"
              value={formatMoney(summary.average_sale_value)}
              icon={TrendingUp}
              color="orange"
            />
          </div>

          <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
            <div className="flex items-center gap-2 border-b border-gray-200 p-5">
              <Receipt size={19} className="text-emerald-600" />
              <h3 className="font-semibold text-gray-900">
                Sales Transactions
              </h3>
              <span className="ml-auto text-sm text-gray-500">
                {details.length} records
              </span>
            </div>

            {details.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[850px] text-left text-sm">
                  <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                    <tr>
                      <th className="px-5 py-3">Invoice</th>
                      <th className="px-5 py-3">Customer</th>
                      <th className="px-5 py-3">Cashier</th>
                      <th className="px-5 py-3">Time</th>
                      <th className="px-5 py-3">Payment</th>
                      <th className="px-5 py-3 text-right">Amount</th>
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-gray-100">
                    {details.map((sale, index) => (
                      <tr
                        key={`${sale.invoice_number}-${index}`}
                        className="hover:bg-gray-50"
                      >
                        <td className="whitespace-nowrap px-5 py-4 font-semibold text-gray-800">
                          {sale.invoice_number}
                        </td>
                        <td className="px-5 py-4 text-gray-600">
                          {sale.customer_name || "Walk-in Customer"}
                        </td>
                        <td className="px-5 py-4 text-gray-600">
                          {sale.cashier_username}
                        </td>
                        <td className="whitespace-nowrap px-5 py-4 text-gray-600">
                          {sale.time}
                        </td>
                        <td className="px-5 py-4 capitalize text-gray-600">
                          {sale.payment_method}
                        </td>
                        <td className="whitespace-nowrap px-5 py-4 text-right font-semibold text-gray-900">
                          {formatMoney(sale.amount)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="p-10 text-center">
                <ShoppingCart
                  size={32}
                  className="mx-auto text-gray-300"
                />
                <p className="mt-3 font-medium text-gray-700">
                  No Sales Found
                </p>
                <p className="mt-1 text-sm text-gray-500">
                  No transactions were recorded on this date.
                </p>
              </div>
            )}
          </div>
        </>
      ) : null}
    </section>
  );
}
