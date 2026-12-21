
import { useCallback, useEffect, useState } from "react";
import {
  ClipboardList,
  RefreshCw,
  ShoppingCart,
  CheckCircle,
  Clock,
  XCircle,
  Truck,
  AlertCircle,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const formatMoney = (value) =>
  `৳${Number(value || 0).toFixed(2)}`;

const formatDate = (value) => {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return date.toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
};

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

function StatusBadge({ status }) {
  const styles = {
    completed: "bg-green-100 text-green-700",
    pending: "bg-yellow-100 text-yellow-700",
    cancelled: "bg-red-100 text-red-700",
  };

  return (
    <span
      className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
        styles[status] || "bg-gray-100 text-gray-600"
      }`}
    >
      {status || "Unknown"}
    </span>
  );
}

export default function PurchaseReport() {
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
        "/api/reports/purchase-report/",
        { token: accessToken }
      );

      setReport(response);
    } catch (err) {
      setError(
        err.message || "Failed to load purchase report."
      );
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
        <RefreshCw className="mr-2 animate-spin text-emerald-600" size={20} />
        <span className="text-sm text-gray-600">
          Loading purchase report...
        </span>
      </div>
    );
  }

  const summary = report || {};
  const suppliers = summary.supplier_summary || [];
  const details = summary.details || [];

  return (
    <section className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">
            Purchase Report
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Purchase summaries, supplier performance and transaction details.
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

      {error && (
        <div className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <AlertCircle size={18} className="mt-0.5 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Purchase Summary */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <SummaryCard
          title="Total Purchases"
          value={summary.total_purchases ?? 0}
          icon={ShoppingCart}
          color="bg-blue-50 text-blue-600"
        />

        <SummaryCard
          title="Total Purchase Amount"
          value={formatMoney(summary.total_purchase_amount)}
          icon={ClipboardList}
          color="bg-purple-50 text-purple-600"
        />

        <SummaryCard
          title="Completed Purchases"
          value={`${summary.completed_purchases ?? 0} · ${formatMoney(summary.completed_purchase_amount)}`}
          icon={CheckCircle}
          color="bg-green-50 text-green-600"
        />

        <SummaryCard
          title="Pending Purchases"
          value={`${summary.pending_purchases ?? 0} · ${formatMoney(summary.pending_purchase_amount)}`}
          icon={Clock}
          color="bg-yellow-50 text-yellow-700"
        />

        <SummaryCard
          title="Cancelled Purchases"
          value={`${summary.cancelled_purchases ?? 0} · ${formatMoney(summary.cancelled_purchase_amount)}`}
          icon={XCircle}
          color="bg-red-50 text-red-600"
        />
      </div>

      {/* Supplier Summary */}
      <Section title="Supplier-wise Purchase Summary" icon={Truck}>
        {suppliers.length === 0 ? (
          <EmptyState message="No supplier purchase data available." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[600px] text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Supplier</th>
                  <th className="px-5 py-3 text-center">Purchases</th>
                  <th className="px-5 py-3 text-right">Total Amount</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {suppliers.map((supplier) => (
                  <tr key={supplier.supplier_id}>
                    <td className="px-5 py-4 font-medium text-gray-800">
                      {supplier.supplier__name || "Unknown Supplier"}
                    </td>

                    <td className="px-5 py-4 text-center text-gray-600">
                      {supplier.total_purchases ?? 0}
                    </td>

                    <td className="px-5 py-4 text-right font-semibold text-gray-800">
                      {formatMoney(supplier.total_purchase_amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Section>

      {/* Purchase Transactions */}
      <Section title="Purchase Transaction Details" icon={ClipboardList}>
        {details.length === 0 ? (
          <EmptyState message="No purchase transactions available." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[950px] text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-5 py-3">Invoice</th>
                  <th className="px-5 py-3">Supplier</th>
                  <th className="px-5 py-3">Purchased By</th>
                  <th className="px-5 py-3">Purchase Date</th>
                  <th className="px-5 py-3">Status</th>
                  <th className="px-5 py-3 text-right">Amount</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {details.map((purchase) => (
                  <tr key={purchase.id}>
                    <td className="px-5 py-4 font-medium text-gray-800">
                      {purchase.invoice_number}
                    </td>

                    <td className="px-5 py-4 text-gray-600">
                      {purchase.supplier__name || "—"}
                    </td>

                    <td className="px-5 py-4 text-gray-600">
                      {purchase.purchased_by__username || "—"}
                    </td>

                    <td className="px-5 py-4 text-gray-600">
                      {formatDate(purchase.purchase_date)}
                    </td>

                    <td className="px-5 py-4">
                      <StatusBadge status={purchase.status} />
                    </td>

                    <td className="px-5 py-4 text-right font-semibold text-gray-800">
                      {formatMoney(purchase.total_amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Section>
    </section>
  );
}
