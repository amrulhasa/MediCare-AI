
import { useCallback, useEffect, useState } from "react";
import {
  Pill,
  Package,
  ShoppingCart,
  Wallet,
  TrendingUp,
  Users,
  AlertTriangle,
  CalendarX,
  Clock,
  RefreshCw,
} from "lucide-react";

import {
  ResponsiveContainer,
  ComposedChart,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  Bar,
  Line,
} from "recharts";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

// ==============================
// Stat Card
// ==============================

function StatCard({
  title,
  value,
  description,
  icon: Icon,
  color = "blue",
}) {
  const colors = {
    blue: "bg-blue-50 text-blue-600",
    green: "bg-green-50 text-green-600",
    purple: "bg-purple-50 text-purple-600",
    orange: "bg-orange-50 text-orange-600",
  };

  return (
    <div className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-medium text-gray-500">
            {title}
          </p>

          <p className="mt-3 break-words text-2xl font-bold text-gray-800">
            {value}
          </p>

          {description && (
            <p className="mt-1 text-xs text-gray-500">
              {description}
            </p>
          )}
        </div>

        <div
          className={`shrink-0 rounded-xl p-3 ${
            colors[color] || colors.blue
          }`}
        >
          {Icon && <Icon size={23} />}
        </div>
      </div>
    </div>
  );
}

// ==============================
// Alert Card
// ==============================

function AlertCard({
  title,
  value,
  icon: Icon,
  color = "orange",
}) {
  const colors = {
    orange: "bg-orange-50 text-orange-600",
    red: "bg-red-50 text-red-600",
    yellow: "bg-yellow-50 text-yellow-600",
  };

  return (
    <div className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:shadow-md">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-gray-500">
            {title}
          </p>

          <p className="mt-3 text-2xl font-bold text-gray-800">
            {value ?? 0}
          </p>
        </div>

        <div
          className={`shrink-0 rounded-xl p-3 ${
            colors[color] || colors.orange
          }`}
        >
          {Icon && <Icon size={23} />}
        </div>
      </div>
    </div>
  );
}

// ==============================
// Skeleton Components
// ==============================

function SkeletonBox({ className = "" }) {
  return (
    <div
      className={`animate-pulse rounded-lg bg-gray-200 ${className}`}
    />
  );
}

function DashboardSkeleton() {
  return (
    <div className="space-y-8">
      {/* Pharmacy Information */}

      <section className="rounded-xl bg-white p-6 shadow-sm">
        <SkeletonBox className="mb-6 h-6 w-48" />

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, index) => (
            <div key={index} className="space-y-2">
              <SkeletonBox className="h-4 w-24" />
              <SkeletonBox className="h-5 w-36" />
            </div>
          ))}
        </div>
      </section>

      {/* Summary Cards */}

      {[1, 2].map((section) => (
        <section key={section}>
          <SkeletonBox className="mb-4 h-6 w-48" />

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, index) => (
              <div
                key={index}
                className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm"
              >
                <SkeletonBox className="h-4 w-28" />
                <SkeletonBox className="mt-4 h-8 w-24" />
                <SkeletonBox className="mt-3 h-4 w-32" />
              </div>
            ))}
          </div>
        </section>
      ))}

      {/* Chart */}

      <section className="rounded-xl bg-white p-6 shadow-sm">
        <SkeletonBox className="h-6 w-56" />
        <SkeletonBox className="mt-2 h-4 w-64" />
        <SkeletonBox className="mt-6 h-64 w-full" />
      </section>

      {/* Alerts */}

      <section>
        <SkeletonBox className="mb-4 h-6 w-40" />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <div
              key={index}
              className="rounded-xl bg-white p-5 shadow-sm"
            >
              <SkeletonBox className="h-4 w-32" />
              <SkeletonBox className="mt-4 h-8 w-16" />
            </div>
          ))}
        </div>
      </section>

      {/* Recent Sales */}

      <section className="rounded-xl bg-white p-6 shadow-sm">
        <SkeletonBox className="h-6 w-36" />

        {Array.from({ length: 4 }).map((_, index) => (
          <SkeletonBox
            key={index}
            className="mt-5 h-10 w-full"
          />
        ))}
      </section>
    </div>
  );
}

// ==============================
// Formatting Helpers
// ==============================

function formatCurrency(value) {
  return `৳${Number(value || 0).toFixed(2)}`;
}

function formatDate(value) {
  if (!value) return "N/A";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "N/A";
  }

  return date.toLocaleString("en-BD", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

// ==============================
// Empty State
// ==============================

function EmptyState({ icon: Icon, title, description }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-12 text-center">
      <div className="mb-4 rounded-full bg-blue-50 p-4">
        <Icon size={32} className="text-blue-500" />
      </div>

      <h4 className="text-base font-semibold text-gray-800">
        {title}
      </h4>

      <p className="mt-2 max-w-sm text-sm text-gray-500">
        {description}
      </p>
    </div>
  );
}

// ==============================
// Owner Dashboard
// ==============================

export default function OwnerDashboard() {
  const { user, accessToken, logout } = useAuth();

  const [pharmacy, setPharmacy] = useState(null);
  const [dashboard, setDashboard] = useState(null);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const [error, setError] = useState("");
  const [refreshError, setRefreshError] = useState("");

  // ==============================
  // Load Dashboard Data
  // ==============================

  const loadDashboard = useCallback(
    async (isRefresh = false) => {
      if (!accessToken) {
        setError("Authentication required. Please login again.");
        setLoading(false);
        setRefreshing(false);
        return;
      }

      if (isRefresh) {
        setRefreshing(true);
        setRefreshError("");
      } else {
        setLoading(true);
        setError("");
      }

      try {
        const [pharmacyResponse, dashboardResponse] =
          await Promise.all([
            apiRequest("/api/pharmacies/", {
              token: accessToken,
            }),

            apiRequest("/api/dashboard/", {
              token: accessToken,
            }),
          ]);

        const pharmacies = Array.isArray(pharmacyResponse)
          ? pharmacyResponse
          : pharmacyResponse?.results ?? [];

        // Update data only after both API calls succeed.

        setPharmacy(pharmacies[0] ?? null);
        setDashboard(dashboardResponse);

        setError("");
        setRefreshError("");
      } catch (err) {
        const message =
          err.message || "Failed to load dashboard information.";

       if (isRefresh) {
  setRefreshError(message);
} else {
  setError(message);
}
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [accessToken]
  );

  // ==============================
  // Initial Dashboard Load
  // ==============================

  useEffect(() => {
    loadDashboard(false);
  }, [loadDashboard]);

  // ==============================
  // Dashboard Data
  // ==============================

  const summary = dashboard?.summary ?? {};

  const alerts = dashboard?.inventory_alerts ?? {};

  const recentSales = dashboard?.recent_sales ?? [];

  const salesPerformance =
    dashboard?.sales_performance ?? [];

  // ==============================
  // UI
  // ==============================

  return (
    <div className="min-h-screen bg-gray-100">

      {/* Header */}

      <header className="flex flex-wrap items-center justify-between gap-3 bg-white px-4 py-4 shadow sm:px-6">
        <div>
          <h1 className="text-xl font-bold text-gray-800">
            MediCare AI
          </h1>

          <p className="text-sm text-gray-500">
            Pharmacy Owner Dashboard
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 sm:gap-4">
          <span className="text-sm text-gray-600">
            {user?.username || "Owner"}
          </span>

          <button
            onClick={() => loadDashboard(true)}
            disabled={loading || refreshing || !accessToken}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw
              size={15}
              className={refreshing ? "animate-spin" : ""}
            />

            {refreshing
              ? "Refreshing..."
              : loading
                ? "Loading..."
                : "Refresh"}
          </button>

          <button
            onClick={logout}
            className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white transition hover:bg-red-700"
          >
            Logout
          </button>
        </div>
      </header>

      {/* Main Content */}

      <main className="mx-auto max-w-7xl space-y-8 p-4 sm:p-6">

        {/* Page Heading */}

        <div>
          <h2 className="text-2xl font-bold text-gray-800">
            Dashboard Overview
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Monitor your pharmacy's business and inventory.
          </p>
        </div>

        {/* Initial Loading */}

        {loading && !dashboard && (
          <DashboardSkeleton />
        )}

        {/* Initial Loading Error */}

        {!loading && !dashboard && error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-red-700">
            <p className="font-semibold">
              Unable to load dashboard
            </p>

            <p className="mt-1 text-sm">
              {error}
            </p>

            <button
              onClick={() => loadDashboard(false)}
              className="mt-3 font-semibold underline"
            >
              Try again
            </button>
          </div>
        )}

        {/* Dashboard Content */}

        {dashboard && (
          <>

            {/* Refresh Error */}

            {refreshError && (
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-orange-200 bg-orange-50 p-4 text-orange-800">
                <div>
                  <p className="font-semibold">
                    Refresh failed
                  </p>

                  <p className="mt-1 text-sm">
                    {refreshError}
                  </p>

                  <p className="mt-1 text-xs">
                    Showing previously loaded dashboard data.
                  </p>
                </div>

                <button
                  onClick={() => loadDashboard(true)}
                  disabled={refreshing}
                  className="rounded-lg bg-orange-600 px-4 py-2 text-sm font-medium text-white hover:bg-orange-700 disabled:opacity-50"
                >
                  Retry
                </button>
              </div>
            )}

            {/* Pharmacy Information */}

            {pharmacy ? (
              <section className="rounded-xl bg-white p-6 shadow-sm">
                <h3 className="mb-5 text-lg font-semibold text-gray-800">
                  Pharmacy Information
                </h3>

                <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">

                  <div>
                    <p className="text-sm text-gray-500">
                      Pharmacy Name
                    </p>

                    <p className="break-words font-medium text-gray-800">
                      {pharmacy.name || "N/A"}
                    </p>
                  </div>

                  <div>
                    <p className="text-sm text-gray-500">
                      Owner Name
                    </p>

                    <p className="break-words font-medium text-gray-800">
                      {pharmacy.owner_name || user?.username || "N/A"}
                    </p>
                  </div>

                  <div>
                    <p className="text-sm text-gray-500">
                      Email
                    </p>

                    <p className="break-words font-medium text-gray-800">
                      {pharmacy.email || "N/A"}
                    </p>
                  </div>

                  <div>
                    <p className="text-sm text-gray-500">
                      Phone
                    </p>

                    <p className="font-medium text-gray-800">
                      {pharmacy.phone || "N/A"}
                    </p>
                  </div>

                  <div>
                    <p className="text-sm text-gray-500">
                      Address
                    </p>

                    <p className="whitespace-pre-line font-medium text-gray-800">
                      {pharmacy.address || "N/A"}
                    </p>
                  </div>

                  <div>
                    <p className="text-sm text-gray-500">
                      Status
                    </p>

                    <span className="mt-1 inline-block rounded-full bg-green-100 px-3 py-1 text-sm font-medium capitalize text-green-700">
                      {pharmacy.status || "N/A"}
                    </span>
                  </div>

                </div>
              </section>
            ) : (
              <div className="rounded-lg bg-yellow-100 p-4 text-yellow-800">
                No pharmacy information found.
              </div>
            )}

            {/* Business Summary */}

            <section>
              <h3 className="mb-4 text-lg font-semibold text-gray-800">
                Business Summary
              </h3>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">

                <StatCard
                  title="Total Medicines"
                  value={summary.total_medicines ?? 0}
                  icon={Pill}
                  color="blue"
                />

                <StatCard
                  title="Total Stock"
                  value={summary.total_stock ?? 0}
                  description="Available non-expired stock"
                  icon={Package}
                  color="green"
                />

                <StatCard
                  title="Total Sales"
                  value={summary.total_sales ?? 0}
                  icon={ShoppingCart}
                  color="purple"
                />

                <StatCard
                  title="Total Revenue"
                  value={formatCurrency(summary.total_revenue)}
                  icon={Wallet}
                  color="orange"
                />

              </div>
            </section>

            {/* Stock & Daily Performance */}

            <section>
              <h3 className="mb-4 text-lg font-semibold text-gray-800">
                Stock & Daily Performance
              </h3>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">

                <StatCard
                  title="Stock Value"
                  value={formatCurrency(summary.total_stock_value)}
                  icon={TrendingUp}
                  color="blue"
                />

                <StatCard
                  title="Today's Sales"
                  value={summary.today_sales ?? 0}
                  icon={ShoppingCart}
                  color="purple"
                />

                <StatCard
                  title="Today's Revenue"
                  value={formatCurrency(summary.today_revenue)}
                  icon={Wallet}
                  color="orange"
                />

                <StatCard
                  title="Total Customers"
                  value={summary.total_customers ?? 0}
                  description={`${summary.total_suppliers ?? 0} total suppliers`}
                  icon={Users}
                  color="green"
                />

              </div>
            </section>

            {/* Sales & Revenue Performance */}

            <section className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm sm:p-6">

              <div className="mb-6">
                <h3 className="text-lg font-semibold text-gray-800">
                  Sales & Revenue Performance
                </h3>

                <p className="mt-1 text-sm text-gray-500">
                  Daily sales and revenue over the last 7 days.
                </p>
              </div>

              {salesPerformance.length > 0 &&
              salesPerformance.some(
                (item) =>
                  Number(item.sales) > 0 ||
                  Number(item.revenue) > 0
              ) ? (
                <div className="h-80 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <ComposedChart
                      data={salesPerformance}
                      margin={{
                        top: 10,
                        right: 20,
                        left: 10,
                        bottom: 10,
                      }}
                    >
                      <CartesianGrid
                        strokeDasharray="3 3"
                        stroke="#e5e7eb"
                      />

                      <XAxis
                        dataKey="date"
                        tickFormatter={(value) =>
                          new Date(
                            `${value}T00:00:00`
                          ).toLocaleDateString("en-BD", {
                            month: "short",
                            day: "numeric",
                          })
                        }
                        tick={{
                          fill: "#6b7280",
                          fontSize: 12,
                        }}
                      />

                      <YAxis
                        yAxisId="left"
                        allowDecimals={false}
                        tick={{
                          fill: "#6b7280",
                          fontSize: 12,
                        }}
                      />

                      <YAxis
                        yAxisId="right"
                        orientation="right"
                        tickFormatter={(value) => `৳${value}`}
                        tick={{
                          fill: "#6b7280",
                          fontSize: 12,
                        }}
                      />

                      <Tooltip
                        formatter={(value, name) => [
                          name === "Revenue"
                            ? formatCurrency(value)
                            : value,
                          name,
                        ]}
                        labelFormatter={(value) =>
                          `Date: ${value}`
                        }
                      />

                      <Legend />

                      <Bar
                        yAxisId="left"
                        dataKey="sales"
                        name="Sales"
                        fill="#6366f1"
                        radius={[5, 5, 0, 0]}
                        barSize={35}
                      />

                      <Line
                        yAxisId="right"
                        type="monotone"
                        dataKey="revenue"
                        name="Revenue"
                        stroke="#16a34a"
                        strokeWidth={3}
                        dot={{ r: 4 }}
                        activeDot={{ r: 6 }}
                      />

                    </ComposedChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyState
                  icon={TrendingUp}
                  title="No Sales Performance Yet"
                  description="Sales and revenue analytics will appear here once your pharmacy completes transactions."
                />
              )}

            </section>

            {/* Inventory Alerts */}

            <section>
              <h3 className="mb-4 text-lg font-semibold text-gray-800">
                Inventory Alerts
              </h3>

              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">

                <AlertCard
                  title="Low Stock Medicines"
                  value={alerts.low_stock_count}
                  icon={AlertTriangle}
                  color="orange"
                />

                <AlertCard
                  title="Expired Batches"
                  value={alerts.expired_batches_count}
                  icon={CalendarX}
                  color="red"
                />

                <AlertCard
                  title="Expiring Soon Batches"
                  value={alerts.expiring_soon_batches_count}
                  icon={Clock}
                  color="yellow"
                />

              </div>
            </section>

            {/* Recent Sales */}

            <section className="overflow-hidden rounded-xl bg-white shadow-sm">

              <div className="border-b border-gray-200 p-5">
                <h3 className="text-lg font-semibold text-gray-800">
                  Recent Sales
                </h3>

                <p className="mt-1 text-sm text-gray-500">
                  Your latest pharmacy transactions.
                </p>
              </div>

              {recentSales.length > 0 ? (
                <div className="overflow-x-auto">

                  <table className="w-full text-left text-sm">

                    <thead className="bg-gray-50 text-xs uppercase tracking-wider text-gray-500">
                      <tr>
                        <th className="px-5 py-3 font-semibold">
                          Invoice
                        </th>

                        <th className="px-5 py-3 font-semibold">
                          Customer
                        </th>

                        <th className="px-5 py-3 font-semibold">
                          Payment
                        </th>

                        <th className="px-5 py-3 font-semibold">
                          Amount
                        </th>

                        <th className="hidden px-5 py-3 font-semibold sm:table-cell">
                          Date
                        </th>
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-gray-100">

                      {recentSales.map((sale) => (
                        <tr
                          key={sale.id}
                          className="transition-colors duration-150 hover:bg-blue-50/50"
                        >
                          <td className="whitespace-nowrap px-5 py-4">
                            <span className="font-semibold text-blue-700">
                              {sale.invoice_number || "N/A"}
                            </span>
                          </td>

                          <td className="whitespace-nowrap px-5 py-4 text-gray-600">
                            {sale.customer_name || "Walk-in Customer"}
                          </td>

                          <td className="whitespace-nowrap px-5 py-4">
                            <span className="inline-flex items-center rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold capitalize text-blue-700">
                              {sale.payment_method?.replace(
                                "_",
                                " "
                              ) || "N/A"}
                            </span>
                          </td>

                          <td className="whitespace-nowrap px-5 py-4">
                            <span className="font-bold text-gray-900">
                              {formatCurrency(sale.total_amount)}
                            </span>
                          </td>

                          <td className="hidden whitespace-nowrap px-5 py-4 text-gray-600 sm:table-cell">
                            {formatDate(sale.created_at)}
                          </td>
                        </tr>
                      ))}

                    </tbody>
                  </table>

                </div>
              ) : (
                <EmptyState
                  icon={ShoppingCart}
                  title="No Sales Yet"
                  description="Your recent pharmacy sales will appear here once you complete your first transaction."
                />
              )}

            </section>

            {/* Last Updated / Refresh Information */}

            <div className="flex flex-wrap items-center justify-between gap-2 pb-2 text-xs text-gray-400">
              <span>
                MediCare AI Pharmacy Management System
              </span>

              <span>
                {refreshing
                  ? "Updating dashboard data..."
                  : "Dashboard data loaded"}
              </span>
            </div>

          </>
        )}

      </main>
    </div>
  );
}
