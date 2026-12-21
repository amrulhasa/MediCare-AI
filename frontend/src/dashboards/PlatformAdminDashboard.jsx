import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const statusStyles = {
  pending: "bg-amber-100 text-amber-800",
  approved: "bg-green-100 text-green-800",
  rejected: "bg-red-100 text-red-800",
  suspended: "bg-gray-200 text-gray-700",
};

export default function PlatformAdminDashboard() {
  const { user, accessToken, logout } = useAuth();

  const [pharmacies, setPharmacies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [filter, setFilter] = useState("all");

  const loadPharmacies = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await apiRequest("/api/pharmacies/", {
        token: accessToken,
      });

      const records = Array.isArray(response)
        ? response
        : response.results || [];

      setPharmacies(records);
    } catch (err) {
      setError(err.message || "Failed to load pharmacy registrations.");
    } finally {
      setLoading(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadPharmacies();
  }, [loadPharmacies]);

  const updateStatus = async (pharmacyId, action) => {
    const actionLabel = action.charAt(0).toUpperCase() + action.slice(1);

    const confirmed = window.confirm(
      `Are you sure you want to ${action} this pharmacy?`
    );

    if (!confirmed) return;

    setActionLoading(`${pharmacyId}-${action}`);
    setError("");
    setSuccess("");

    try {
      await apiRequest(`/api/pharmacies/${pharmacyId}/${action}/`, {
        method: "POST",
        token: accessToken,
      });

     const successMessages = {
  approve: "Pharmacy approved successfully.",
  reject: "Pharmacy rejected successfully.",
  suspend: "Pharmacy suspended successfully.",
};

setSuccess(successMessages[action]);
      await loadPharmacies();
    } catch (err) {
      setError(err.message || `Failed to ${action} pharmacy.`);
    } finally {
      setActionLoading(null);
    }
  };

  const filteredPharmacies =
    filter === "all"
      ? pharmacies
      : pharmacies.filter((pharmacy) => pharmacy.status === filter);

  const counts = {
    total: pharmacies.length,
    pending: pharmacies.filter((p) => p.status === "pending").length,
    approved: pharmacies.filter((p) => p.status === "approved").length,
    rejected: pharmacies.filter((p) => p.status === "rejected").length,
    suspended: pharmacies.filter((p) => p.status === "suspended").length,
  };

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div>
            <h1 className="text-xl font-bold text-slate-900">
              MediCare AI
            </h1>
            <p className="text-sm text-slate-500">
              Platform Administration
            </p>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right">
              <p className="text-sm font-semibold text-slate-800">
                {user?.username || "Platform Admin"}
              </p>
              <p className="text-xs text-slate-500">Platform Administrator</p>
            </div>

            <button
              onClick={logout}
              className="rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8">
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-slate-900">
            Dashboard Overview
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Review pharmacy registrations and manage platform access.
          </p>
        </div>

        <section className="mb-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {[
            ["Total Pharmacies", counts.total],
            ["Pending", counts.pending],
            ["Approved", counts.approved],
            ["Rejected", counts.rejected],
            ["Suspended", counts.suspended],
          ].map(([label, value]) => (
            <div
              key={label}
              className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
            >
              <p className="text-sm text-slate-500">{label}</p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {value}
              </p>
            </div>
          ))}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex flex-col justify-between gap-4 border-b p-5 sm:flex-row sm:items-center">
            <div>
              <h3 className="text-lg font-semibold text-slate-900">
                Pharmacy Registrations
              </h3>
              <p className="text-sm text-slate-500">
                View registration details and review pending applications.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <select
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              >
                <option value="all">All Pharmacies</option>
                <option value="pending">Pending</option>
                <option value="approved">Approved</option>
                <option value="rejected">Rejected</option>
                <option value="suspended">Suspended</option>
              </select>

              <button
                onClick={loadPharmacies}
                disabled={loading}
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-medium hover:bg-slate-50 disabled:opacity-50"
              >
                {loading ? "Loading..." : "Refresh"}
              </button>
            </div>
          </div>

          {error && (
            <div className="mx-5 mt-5 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {success && (
            <div className="mx-5 mt-5 rounded-lg bg-green-50 p-3 text-sm text-green-700">
              {success}
            </div>
          )}

          {loading ? (
            <div className="p-10 text-center text-slate-500">
              Loading pharmacy registrations...
            </div>
          ) : filteredPharmacies.length === 0 ? (
            <div className="p-10 text-center text-slate-500">
              No pharmacy registrations found.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[900px] text-left text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-4">Pharmacy</th>
                    <th className="px-5 py-4">Owner</th>
                    <th className="px-5 py-4">Contact</th>
                    <th className="px-5 py-4">Registration Date</th>
                    <th className="px-5 py-4">Status</th>
                    <th className="px-5 py-4">Actions</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-slate-100">
                  {filteredPharmacies.map((pharmacy) => (
                    <tr key={pharmacy.id} className="hover:bg-slate-50">
                      <td className="px-5 py-4">
                        <p className="font-semibold text-slate-800">
                          {pharmacy.name}
                        </p>
                        <p className="text-xs text-slate-500">
                          ID: {pharmacy.id}
                        </p>
                      </td>

                      <td className="px-5 py-4">
                        <p className="text-slate-800">
                          {pharmacy.owner_name}
                        </p>
                        <p className="text-xs text-slate-500">
                          {pharmacy.email}
                        </p>
                      </td>

                      <td className="px-5 py-4 text-slate-600">
                        {pharmacy.phone || "—"}
                      </td>

                      <td className="px-5 py-4 text-slate-600">
                        {pharmacy.registration_date
                          ? new Date(
                              pharmacy.registration_date
                            ).toLocaleDateString()
                          : "—"}
                      </td>

                      <td className="px-5 py-4">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-semibold ${
                            statusStyles[pharmacy.status] ||
                            "bg-gray-100 text-gray-700"
                          }`}
                        >
                          {pharmacy.status}
                        </span>
                      </td>

                      <td className="px-5 py-4">
                        <div className="flex flex-wrap gap-2">
                          {pharmacy.status === "pending" && (
                            <>
                              <button
                                onClick={() =>
                                  updateStatus(pharmacy.id, "approve")
                                }
                                disabled={actionLoading !== null}
                                className="rounded-md bg-green-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-green-700 disabled:opacity-50"
                              >
                                {actionLoading ===
                                `${pharmacy.id}-approve`
                                  ? "Approving..."
                                  : "Approve"}
                              </button>

                              <button
                                onClick={() =>
                                  updateStatus(pharmacy.id, "reject")
                                }
                                disabled={actionLoading !== null}
                                className="rounded-md bg-red-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-red-700 disabled:opacity-50"
                              >
                                {actionLoading ===
                                `${pharmacy.id}-reject`
                                  ? "Rejecting..."
                                  : "Reject"}
                              </button>
                            </>
                          )}

                          {pharmacy.status === "approved" && (
                            <button
                              onClick={() =>
                                updateStatus(pharmacy.id, "suspend")
                              }
                              disabled={actionLoading !== null}
                              className="rounded-md bg-amber-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-amber-700 disabled:opacity-50"
                            >
                              {actionLoading ===
                              `${pharmacy.id}-suspend`
                                ? "Suspending..."
                                : "Suspend"}
                            </button>
                          )}

                          {pharmacy.status === "rejected" && (
                            <span className="text-xs text-slate-400">
                              Rejected
                            </span>
                          )}

                          {pharmacy.status === "suspended" && (
                            <span className="text-xs text-slate-400">
                              Suspended
                            </span>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}