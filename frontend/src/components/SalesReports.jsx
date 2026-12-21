
import { useCallback, useEffect, useState } from "react";
import {
  CalendarDays,
  RefreshCw,
  ShoppingCart,
  Banknote,
  Package,
  TrendingUp,
  Receipt,
  ChartColumn,
  Award,
  Wallet,
  Users,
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

function formatNumber(value) {
  return Number(value || 0).toLocaleString();
}

function Section({ title, icon: Icon, children, action }) {
  return (
    <section className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
      <div className="flex items-center gap-2 border-b border-gray-200 p-5">
        <Icon size={19} className="text-emerald-600" />
        <h3 className="font-semibold text-gray-900">{title}</h3>
        {action && <div className="ml-auto">{action}</div>}
      </div>
      <div className="p-5">{children}</div>
    </section>
  );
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

function EmptyState({ message = "No data available." }) {
  return (
    <p className="py-8 text-center text-sm text-gray-500">{message}</p>
  );
}

function DataError({ message }) {
  if (!message) return null;

  return (
    <div className="mb-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
      {message}
    </div>
  );
}

export default function SalesReports() {
  const { accessToken, user } = useAuth();

  const role = user?.role;
  const canViewProfit = [
    "pharmacy_owner",
    "manager",
    "accountant",
  ].includes(role);

  const [selectedDate, setSelectedDate] = useState(getToday());
  const [reports, setReports] = useState({
    daily: null,
    monthly: [],
    trend: [],
    topSelling: [],
    profit: null,
  });
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadReports = useCallback(async (isRefresh = false) => {
    if (!accessToken) {
      setErrors({
        general: "Authentication required. Please login again.",
      });
      setLoading(false);
      return;
    }

    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setErrors({});

    const requests = {
      daily: `/api/reports/daily-sales-report/?date=${selectedDate}`,
      monthly: "/api/reports/monthly-sales-report/",
      trend: "/api/reports/sales-trend-report/",
      topSelling: "/api/reports/top-selling-medicines/",
    };

    if (canViewProfit) {
      requests.profit = "/api/reports/profit-report/";
    }

    const results = await Promise.all(
      Object.entries(requests).map(async ([key, url]) => {
        try {
          const response = await apiRequest(url, {
            token: accessToken,
          });

          return { key, data: response, error: null };
        } catch (err) {
          return {
            key,
            data: null,
            error: err.message || `Failed to load ${key} report.`,
          };
        }
      })
    );

    const nextReports = {
      daily: null,
      monthly: [],
      trend: [],
      topSelling: [],
      profit: null,
    };

    const nextErrors = {};

    results.forEach(({ key, data, error }) => {
      if (error) {
        nextErrors[key] = error;
      } else {
        nextReports[key] = data;
      }
    });

    setReports(nextReports);
    setErrors(nextErrors);
    setLoading(false);
    setRefreshing(false);
  }, [accessToken, selectedDate, canViewProfit]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const dailySummary = reports.daily?.summary || {};
  const transactions = reports.daily?.details || [];

  // Calculate cashier performance from daily transactions.
  const cashierMap = {};

  transactions.forEach((sale) => {
    const cashier = sale.cashier_username || "Unknown";

    if (!cashierMap[cashier]) {
      cashierMap[cashier] = {
        cashier,
        total_sales: 0,
        total_revenue: 0,
      };
    }

    cashierMap[cashier].total_sales += 1;
    cashierMap[cashier].total_revenue += Number(sale.amount || 0);
  });

  const cashierPerformance = Object.values(cashierMap).sort(
    (a, b) => b.total_revenue - a.total_revenue
  );

  const maxTrendRevenue = Math.max(
    1,
    ...reports.trend.map((item) => Number(item.total_revenue || 0))
  );

  return (
    <section className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-xl font-bold text-gray-900">
            Sales Reports
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Monitor sales, revenue, products, trends and cashier performance.
          </p>
        </div>

        <button
          type="button"
          onClick={() => loadReports(true)}
          disabled={loading || refreshing}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-60"
        >
          <RefreshCw
            size={16}
            className={refreshing ? "animate-spin" : ""}
          />
          Refresh Reports
        </button>
      </div>

      {/* Date Filter */}
      <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
        <label className="mb-2 flex items-center gap-2 text-sm font-medium text-gray-700">
          <CalendarDays size={17} />
          Daily Report Date
        </label>

        <input
          type="date"
          value={selectedDate}
          max={getToday()}
          onChange={(event) => setSelectedDate(event.target.value)}
          className="w-full max-w-xs rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
        />

        <p className="mt-2 text-xs text-gray-500">
          The selected date applies to Daily Sales and Cashier Performance.
          Other reports currently show all available data.
        </p>
      </div>

      <DataError message={errors.general} />

      {loading ? (
        <div className="rounded-xl border border-gray-200 bg-white p-10 text-center text-sm text-gray-500">
          Loading sales reports...
        </div>
      ) : (
        <>
          {/* Daily Sales Summary */}
          <div>
            <h3 className="mb-3 font-semibold text-gray-900">
              Daily Sales Summary
            </h3>

            <DataError message={errors.daily} />

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <SummaryCard
                title="Total Sales"
                value={formatNumber(dailySummary.total_sales)}
                icon={ShoppingCart}
                color="blue"
              />

              <SummaryCard
                title="Total Revenue"
                value={formatMoney(dailySummary.total_revenue)}
                icon={Banknote}
                color="green"
              />

              <SummaryCard
                title="Items Sold"
                value={formatNumber(dailySummary.total_items_sold)}
                icon={Package}
                color="purple"
              />

              <SummaryCard
                title="Average Sale"
                value={formatMoney(dailySummary.average_sale_value)}
                icon={TrendingUp}
                color="orange"
              />
            </div>
          </div>

          {/* Monthly Sales */}
          <Section title="Monthly Sales Summary" icon={ChartColumn}>
            <DataError message={errors.monthly} />

            {reports.monthly.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[600px] text-left text-sm">
                  <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                    <tr>
                      <th className="px-4 py-3">Month</th>
                      <th className="px-4 py-3 text-right">Sales</th>
                      <th className="px-4 py-3 text-right">Items Sold</th>
                      <th className="px-4 py-3 text-right">Revenue</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {reports.monthly.map((item) => (
                      <tr key={item.month} className="hover:bg-gray-50">
                        <td className="px-4 py-3 font-medium text-gray-800">
                          {item.month}
                        </td>
                        <td className="px-4 py-3 text-right">
                          {formatNumber(item.total_sales)}
                        </td>
                        <td className="px-4 py-3 text-right">
                          {formatNumber(item.total_items_sold)}
                        </td>
                        <td className="px-4 py-3 text-right font-semibold">
                          {formatMoney(item.total_revenue)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              !errors.monthly && <EmptyState message="No monthly sales data found." />
            )}
          </Section>

          {/* Sales Trend */}
          <Section title="Sales Trend" icon={TrendingUp}>
            <DataError message={errors.trend} />

            {reports.trend.length > 0 ? (
              <div className="space-y-4">
                {reports.trend.map((item) => {
                  const revenue = Number(item.total_revenue || 0);
                  const width = Math.max(
                    1,
                    (revenue / maxTrendRevenue) * 100
                  );

                  return (
                    <div key={String(item.date)} className="space-y-1">
                      <div className="flex flex-wrap justify-between gap-2 text-sm">
                        <span className="font-medium text-gray-700">
                          {String(item.date)}
                        </span>
                        <span className="text-gray-600">
                          {formatNumber(item.total_sales)} sales · {formatMoney(revenue)}
                        </span>
                      </div>
                      <div className="h-3 overflow-hidden rounded-full bg-gray-100">
                        <div
                          className="h-full rounded-full bg-emerald-500"
                          style={{ width: `${width}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              !errors.trend && <EmptyState message="No sales trend data found." />
            )}
          </Section>

          {/* Top Selling Medicines */}
          <Section title="Top Selling Medicines" icon={Award}>
            <DataError message={errors.topSelling} />

            {reports.topSelling.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[650px] text-left text-sm">
                  <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                    <tr>
                      <th className="px-4 py-3">Medicine</th>
                      <th className="px-4 py-3 text-right">Quantity Sold</th>
                      <th className="px-4 py-3 text-right">Sales</th>
                      <th className="px-4 py-3 text-right">Revenue</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {reports.topSelling.map((item) => (
                      <tr key={item.medicine__id} className="hover:bg-gray-50">
                        <td className="px-4 py-3 font-medium text-gray-800">
                          {item.medicine__name}
                        </td>
                        <td className="px-4 py-3 text-right">
                          {formatNumber(item.total_quantity_sold)}
                        </td>
                        <td className="px-4 py-3 text-right">
                          {formatNumber(item.total_sales)}
                        </td>
                        <td className="px-4 py-3 text-right font-semibold">
                          {formatMoney(item.total_revenue)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              !errors.topSelling && <EmptyState message="No medicine sales data found." />
            )}
          </Section>

          {/* Profit Analysis */}
          {canViewProfit && (
            <Section title="Profit Analysis" icon={Wallet}>
              <DataError message={errors.profit} />

              {reports.profit && (
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <SummaryCard
                    title="Total Revenue"
                    value={formatMoney(reports.profit.total_revenue)}
                    icon={Banknote}
                    color="blue"
                  />

                  <SummaryCard
                    title="Total Cost"
                    value={formatMoney(reports.profit.total_cost)}
                    icon={Package}
                    color="orange"
                  />

                  <SummaryCard
                    title="Gross Profit"
                    value={formatMoney(reports.profit.gross_profit)}
                    icon={TrendingUp}
                    color="green"
                  />

                  <SummaryCard
                    title="Missing Cost Items"
                    value={formatNumber(reports.profit.missing_cost_items)}
                    icon={Receipt}
                    color="purple"
                  />
                </div>
              )}
            </Section>
          )}

          {/* Cashier Performance */}
          <Section title="Cashier-wise Sales Performance" icon={Users}>
            {cashierPerformance.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[550px] text-left text-sm">
                  <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                    <tr>
                      <th className="px-4 py-3">Cashier</th>
                      <th className="px-4 py-3 text-right">Transactions</th>
                      <th className="px-4 py-3 text-right">Total Revenue</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {cashierPerformance.map((item) => (
                      <tr key={item.cashier} className="hover:bg-gray-50">
                        <td className="px-4 py-3 font-medium text-gray-800">
                          {item.cashier}
                        </td>
                        <td className="px-4 py-3 text-right">
                          {formatNumber(item.total_sales)}
                        </td>
                        <td className="px-4 py-3 text-right font-semibold">
                          {formatMoney(item.total_revenue)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <EmptyState message="No cashier transactions found for this date." />
            )}
          </Section>

          {/* Transaction Details */}
          <Section
            title="Transaction Details"
            icon={Receipt}
            action={
              <span className="text-sm text-gray-500">
                {transactions.length} records
              </span>
            }
          >
            <DataError message={errors.daily} />

            {transactions.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[850px] text-left text-sm">
                  <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                    <tr>
                      <th className="px-4 py-3">Invoice</th>
                      <th className="px-4 py-3">Customer</th>
                      <th className="px-4 py-3">Cashier</th>
                      <th className="px-4 py-3">Time</th>
                      <th className="px-4 py-3">Payment</th>
                      <th className="px-4 py-3 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {transactions.map((sale, index) => (
                      <tr
                        key={`${sale.invoice_number}-${index}`}
                        className="hover:bg-gray-50"
                      >
                        <td className="whitespace-nowrap px-4 py-3 font-semibold text-gray-800">
                          {sale.invoice_number}
                        </td>
                        <td className="px-4 py-3 text-gray-600">
                          {sale.customer_name || "Walk-in Customer"}
                        </td>
                        <td className="px-4 py-3 text-gray-600">
                          {sale.cashier_username}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-gray-600">
                          {sale.time}
                        </td>
                        <td className="px-4 py-3 capitalize text-gray-600">
                          {sale.payment_method}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-right font-semibold text-gray-900">
                          {formatMoney(sale.amount)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <EmptyState message="No transactions were recorded on this date." />
            )}
          </Section>
        </>
      )}
    </section>
  );
}
