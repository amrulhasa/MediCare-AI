
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  ArrowDown,
  ArrowUp,
  ArrowUpDown,
  Bell,
  Building2,
  CalendarDays,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Clock3,
  Eye,
  Filter,
  LayoutDashboard,
  LogOut,
  Mail,
  Menu,
  MoreHorizontal,
  Phone,
  RefreshCw,
  Search,
  ShieldCheck,
  ShieldAlert,
  Store,
  TrendingUp,
  Users,
  X,
  XCircle,
  Ban,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const STATUS = {
  pending: {
    label: "Pending",
    badge: "bg-amber-50 text-amber-700 ring-amber-200",
    dot: "bg-amber-500",
  },
  approved: {
    label: "Approved",
    badge: "bg-emerald-50 text-emerald-700 ring-emerald-200",
    dot: "bg-emerald-500",
  },
  rejected: {
    label: "Rejected",
    badge: "bg-rose-50 text-rose-700 ring-rose-200",
    dot: "bg-rose-500",
  },
  suspended: {
    label: "Suspended",
    badge: "bg-slate-100 text-slate-600 ring-slate-200",
    dot: "bg-slate-500",
  },
};

const FILTERS = [
  { value: "all", label: "All Pharmacies" },
  { value: "pending", label: "Pending" },
  { value: "approved", label: "Approved" },
  { value: "rejected", label: "Rejected" },
  { value: "suspended", label: "Suspended" },
];

const PAGE_SIZE = 8;

function formatDate(value) {
  if (!value) return "Not available";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Not available";

  return new Intl.DateTimeFormat("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(date);
}

function getInitials(name = "") {
  return name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join("") || "PH";
}

function StatusBadge({ status }) {
  const config = STATUS[status] || STATUS.suspended;

  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold ring-1 ring-inset ${config.badge}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${config.dot}`} />
      {config.label}
    </span>
  );
}

function StatCard({ title, value, description, icon: Icon, color }) {
  const colors = {
    blue: "bg-blue-50 text-blue-600",
    amber: "bg-amber-50 text-amber-600",
    green: "bg-emerald-50 text-emerald-600",
    red: "bg-rose-50 text-rose-600",
    slate: "bg-slate-100 text-slate-600",
  };

  return (
    <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm transition duration-200 hover:-translate-y-0.5 hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-sm font-medium text-slate-500">{title}</p>
          <p className="mt-3 text-3xl font-bold tracking-tight text-slate-900">
            {value}
          </p>
        </div>

        <div className={`rounded-xl p-3 ${colors[color]}`}>
          <Icon size={21} strokeWidth={1.8} />
        </div>
      </div>

      <p className="mt-4 text-xs text-slate-400">{description}</p>
    </div>
  );
}

function DetailRow({ icon: Icon, label, value }) {
  return (
    <div className="flex items-start gap-3 py-3">
      <div className="mt-0.5 rounded-lg bg-slate-100 p-2 text-slate-500">
        <Icon size={16} />
      </div>

      <div className="min-w-0 flex-1">
        <p className="text-xs font-medium text-slate-400">{label}</p>
        <p className="mt-1 break-words text-sm font-medium text-slate-800">
          {value || "Not available"}
        </p>
      </div>
    </div>
  );
}


function PharmacyDetailsModal({ pharmacy, auditLogs = [], onClose }) {
  if (!pharmacy) return null;

  const pharmacyActivities = auditLogs
    .filter((log) => String(log.pharmacy) === String(pharmacy.id))
    .slice(0, 5);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-2xl bg-white shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between border-b border-slate-100 p-6">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-blue-50 text-lg font-bold text-blue-700">
              {getInitials(pharmacy.name)}
            </div>

            <div>
              <h3 className="text-lg font-bold text-slate-900">
                {pharmacy.name}
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Pharmacy ID #{pharmacy.id}
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="rounded-lg p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close details"
          >
            <X size={19} />
          </button>
        </div>

        {/* Scrollable Content */}
        <div className="overflow-y-auto px-6 py-5">
          {/* Pharmacy Information */}
          <div>
            <div className="mb-2 flex items-center gap-2">
              <Building2 size={17} className="text-blue-600" />
              <h4 className="font-bold text-slate-900">
                Pharmacy Information
              </h4>
            </div>

            <div className="divide-y divide-slate-100">
              <DetailRow
                icon={Store}
                label="Pharmacy Name"
                value={pharmacy.name}
              />
              <DetailRow
                icon={Building2}
                label="Pharmacy Address"
                value={pharmacy.address}
              />
              <DetailRow
                icon={CalendarDays}
                label="Registration Date"
                value={formatDate(pharmacy.registration_date)}
              />
            </div>
          </div>

          {/* Owner & Contact */}
          <div className="mt-6 border-t border-slate-100 pt-5">
            <div className="mb-2 flex items-center gap-2">
              <Users size={17} className="text-blue-600" />
              <h4 className="font-bold text-slate-900">
                Owner & Contact Information
              </h4>
            </div>

            <div className="divide-y divide-slate-100">
              <DetailRow
                icon={Users}
                label="Pharmacy Owner"
                value={pharmacy.owner_name}
              />
              <DetailRow
                icon={Mail}
                label="Email Address"
                value={pharmacy.email}
              />
              <DetailRow
                icon={Phone}
                label="Contact Number"
                value={pharmacy.phone}
              />
            </div>
          </div>

          {/* Account Status */}
          <div className="mt-6 border-t border-slate-100 pt-5">
            <div className="mb-4 flex items-center gap-2">
              <ShieldCheck size={17} className="text-blue-600" />
              <h4 className="font-bold text-slate-900">
                Account & Verification Status
              </h4>
            </div>

            <div className="space-y-3">
              <div className="flex items-center justify-between gap-3">
                <span className="text-sm text-slate-500">
                  Approval Status
                </span>
                <StatusBadge status={pharmacy.status} />
              </div>

              <div className="flex items-center justify-between gap-3">
                <span className="text-sm text-slate-500">
                  Email Verification
                </span>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    pharmacy.is_verified
                      ? "bg-emerald-50 text-emerald-700"
                      : "bg-amber-50 text-amber-700"
                  }`}
                >
                  {pharmacy.is_verified ? "Verified" : "Not Verified"}
                </span>
              </div>

              <div className="flex items-center justify-between gap-3">
                <span className="text-sm text-slate-500">
                  Account Access
                </span>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    pharmacy.is_active
                      ? "bg-emerald-50 text-emerald-700"
                      : "bg-rose-50 text-rose-700"
                  }`}
                >
                  {pharmacy.is_active ? "Active" : "Inactive"}
                </span>
              </div>
            </div>
          </div>

          {/* Administrative History */}
          <div className="mt-6 border-t border-slate-100 pt-5">
            <div className="mb-4 flex items-center gap-2">
              <Activity size={17} className="text-blue-600" />
              <h4 className="font-bold text-slate-900">
                Administrative History
              </h4>
            </div>

            {pharmacyActivities.length === 0 ? (
              <div className="rounded-xl border border-dashed border-slate-200 py-6 text-center">
                <Clock3 size={23} className="mx-auto mb-2 text-slate-300" />
                <p className="text-sm font-medium text-slate-600">
                  No administrative activities
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Pharmacy status changes will appear here.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {pharmacyActivities.map((log) => {
                  const labels = {
                    approve: "Approved",
                    reject: "Rejected",
                    suspend: "Suspended",
                    reactivate: "Reactivated",
                  };

                  const colors = {
                    approve: "bg-emerald-50 text-emerald-700",
                    reject: "bg-rose-50 text-rose-700",
                    suspend: "bg-amber-50 text-amber-700",
                    reactivate: "bg-blue-50 text-blue-700",
                  };

                  return (
                    <div
                      key={log.id}
                      className="rounded-xl border border-slate-100 p-4"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-semibold ${
                            colors[log.action] || "bg-slate-100 text-slate-600"
                          }`}
                        >
                          {labels[log.action] || log.action}
                        </span>

                        <span className="text-xs text-slate-400">
                          {log.created_at
                            ? new Date(log.created_at).toLocaleString("en-GB")
                            : "Date unavailable"}
                        </span>
                      </div>

                      <p className="mt-3 text-sm font-medium text-slate-800">
                        {log.old_status} {"\u2192"} {log.new_status}
                      </p>

                      <p className="mt-1 text-xs text-slate-500">
                        Administrator: {log.actor_username || "Unknown"}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex justify-end border-t border-slate-100 bg-slate-50 px-6 py-4">
          <button
            onClick={onClose}
            className="rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-slate-700"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}


export default function PlatformAdminDashboard() {
  const { user, accessToken, logout } = useAuth();

  const [pharmacies, setPharmacies] = useState([]);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(null);
  const [confirmation, setConfirmation] = useState(null);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [filter, setFilter] = useState("all");
  const [search, setSearch] = useState("");
  const [sortBy, setSortBy] = useState("newest");
  const [page, setPage] = useState(1);

  const [verificationFilter, setVerificationFilter] = useState("all");
const [accountFilter, setAccountFilter] = useState("all");
const [dateFrom, setDateFrom] = useState("");
const [dateTo, setDateTo] = useState("");

  const [selectedPharmacy, setSelectedPharmacy] = useState(null);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeNav, setActiveNav] = useState("overview");

  // Platform Audit Logs
const [auditLogs, setAuditLogs] = useState([]);
const [auditLoading, setAuditLoading] = useState(false);
const [auditError, setAuditError] = useState("");
const [auditActionFilter, setAuditActionFilter] = useState("all");
const [auditSearch, setAuditSearch] = useState("");
const [auditDateFrom, setAuditDateFrom] = useState("");
const [auditDateTo, setAuditDateTo] = useState("");
const [auditPage, setAuditPage] = useState(1);
const auditPageSize = 10;

  useEffect(() => {
    setAuditPage(1);
  }, [auditSearch, auditActionFilter, auditDateFrom, auditDateTo]);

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
  const loadAuditLogs = useCallback(async () => {
    setAuditLoading(true);
    setAuditError("");

    try {
      const response = await apiRequest(
        "/api/pharmacies/audit-logs/",
        {
          token: accessToken,
        }
      );

      const records = Array.isArray(response)
        ? response
        : response.results || [];

      setAuditLogs(records);
    } catch (err) {
      setAuditError(
        err.message || "Failed to load platform audit logs."
      );
    } finally {
      setAuditLoading(false);
    }
  }, [accessToken]);

 useEffect(() => {
  loadPharmacies();
  loadAuditLogs();
}, [loadPharmacies, loadAuditLogs]);

const recentActivities = useMemo(
  () => auditLogs.slice(0, 5),
  [auditLogs]
);

  const counts = useMemo(() => {
    const total = pharmacies.length;
    const approved = pharmacies.filter((p) => p.status === "approved").length;
    const rejected = pharmacies.filter((p) => p.status === "rejected").length;

    const active = pharmacies.filter((p) => p.is_active).length;
    const inactive = pharmacies.filter((p) => !p.is_active).length;

    const verified = pharmacies.filter((p) => p.is_verified).length;
    const unverified = pharmacies.filter((p) => !p.is_verified).length;

    const reviewed = approved + rejected;
    const approvalRate =
      reviewed > 0 ? Math.round((approved / reviewed) * 100) : 0;

    return {
      total,
      pending: pharmacies.filter((p) => p.status === "pending").length,
      approved,
      rejected,
      suspended: pharmacies.filter((p) => p.status === "suspended").length,
      active,
      inactive,
      verified,
      unverified,
      approvalRate,
    };
  }, [pharmacies]);

  const filteredPharmacies = useMemo(() => {
    const normalizedSearch = search.trim().toLowerCase();

        let records = pharmacies.filter((pharmacy) => {
      const matchesFilter =
        filter === "all" || pharmacy.status === filter;

      const matchesVerification =
        verificationFilter === "all" ||
        (verificationFilter === "verified"
          ? pharmacy.is_verified
          : !pharmacy.is_verified);

      const matchesAccount =
        accountFilter === "all" ||
        (accountFilter === "active"
          ? pharmacy.is_active
          : !pharmacy.is_active);

      const registrationDate = pharmacy.registration_date
        ? String(pharmacy.registration_date).slice(0, 10)
        : "";

      const matchesDateFrom =
        !dateFrom || (registrationDate && registrationDate >= dateFrom);

      const matchesDateTo =
        !dateTo || (registrationDate && registrationDate <= dateTo);

      const searchableText = [
        pharmacy.name,
        pharmacy.owner_name,
        pharmacy.email,
        pharmacy.phone,
        String(pharmacy.id),
      ]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();

      return (
        matchesFilter &&
        matchesVerification &&
        matchesAccount &&
        matchesDateFrom &&
        matchesDateTo &&
        (!normalizedSearch || searchableText.includes(normalizedSearch))
      );
    });
    records = [...records].sort((a, b) => {
      if (sortBy === "oldest") {
        return (
          new Date(a.registration_date || 0) -
          new Date(b.registration_date || 0)
        );
      }

      if (sortBy === "name") {
        return (a.name || "").localeCompare(b.name || "");
      }

      if (sortBy === "id") return a.id - b.id;

      return (
        new Date(b.registration_date || 0) -
        new Date(a.registration_date || 0)
      );
    });

    return records;
   }, [
    pharmacies,
    filter,
    search,
    sortBy,
    verificationFilter,
    accountFilter,
    dateFrom,
    dateTo,
  ]);

  const totalPages = Math.max(
    1,
    Math.ceil(filteredPharmacies.length / PAGE_SIZE)
  );

  const currentPage = Math.min(page, totalPages);

  const paginatedPharmacies = filteredPharmacies.slice(
    (currentPage - 1) * PAGE_SIZE,
    currentPage * PAGE_SIZE
  );

  const registrationTrend = useMemo(() => {
    const months = [];

    for (let offset = 5; offset >= 0; offset--) {
      const date = new Date();
      date.setDate(1);
      date.setMonth(date.getMonth() - offset);

      months.push({
        key: `${date.getFullYear()}-${date.getMonth()}`,
        month: date.toLocaleDateString("en-US", {
          month: "short",
        }),
        registrations: 0,
        year: date.getFullYear(),
        monthIndex: date.getMonth(),
      });
    }

    pharmacies.forEach((pharmacy) => {
      if (!pharmacy.registration_date) return;

      const date = new Date(pharmacy.registration_date);
      if (Number.isNaN(date.getTime())) return;

      const matchingMonth = months.find(
        (item) =>
          item.year === date.getFullYear() &&
          item.monthIndex === date.getMonth()
      );

      if (matchingMonth) matchingMonth.registrations += 1;
    });

    return months;
  }, [pharmacies]);

  const statusDistribution = [
    { name: "Approved", value: counts.approved, color: "#10b981" },
    { name: "Pending", value: counts.pending, color: "#f59e0b" },
    { name: "Rejected", value: counts.rejected, color: "#f43f5e" },
    { name: "Suspended", value: counts.suspended, color: "#64748b" },
  ];

  const updateStatus = async (pharmacyId, action) => {
    const pharmacy = pharmacies.find(
      (item) => String(item.id) === String(pharmacyId)
    );

    if (!pharmacy) return;

    setConfirmation({
      pharmacyId,
      pharmacyName: pharmacy.name,
      action,
    });
  };

  const confirmStatusUpdate = async () => {
    if (!confirmation) return;

    const { pharmacyId, action } = confirmation;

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
        reactivate: "Pharmacy reactivated successfully.",
      };

      setSuccess(successMessages[action]);
      setConfirmation(null);
      await loadPharmacies();
      await loadAuditLogs();
    } catch (err) {
      setError(err.message || `Failed to ${action} pharmacy.`);
    } finally {
      setActionLoading(null);
    }
  };

   const navigateTo = (section) => {
    setActiveNav(section);
    setMobileMenuOpen(false);

    if (section === "pharmacies") {
      document.getElementById("pharmacy-management")?.scrollIntoView({
        behavior: "smooth",
      });
    } else if (section === "audit-logs") {
      loadAuditLogs();

      setTimeout(() => {
        document.getElementById("audit-logs")?.scrollIntoView({
          behavior: "smooth",
        });
      }, 100);
    } else {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  };

  const navigation = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "pharmacies", label: "Pharmacy Management", icon: Store },
    { id: "audit-logs", label: "Audit Logs", icon: Activity },
  ];
  return (
    <div className="min-h-screen bg-[#f6f8fc] text-slate-800">
      {mobileMenuOpen && (
        <button
          className="fixed inset-0 z-30 bg-slate-950/40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
          aria-label="Close navigation"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-[270px] flex-col bg-[#111c35] text-white transition-transform duration-300 lg:translate-x-0 ${
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-[82px] items-center gap-3 border-b border-white/10 px-6">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-500 shadow-lg shadow-blue-500/20">
            <ShieldCheck size={23} />
          </div>

          <div>
            <h1 className="text-lg font-bold tracking-tight">MediCare AI</h1>
            <p className="mt-0.5 text-[10px] font-semibold uppercase tracking-[0.19em] text-slate-400">
              Platform Console
            </p>
          </div>

          <button
            className="ml-auto rounded-lg p-2 text-slate-400 hover:bg-white/10 lg:hidden"
            onClick={() => setMobileMenuOpen(false)}
          >
            <X size={18} />
          </button>
        </div>

        <div className="px-5 pt-8">
          <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">
            Workspace
          </p>

          <nav className="space-y-1">
            {navigation.map((item) => {
              const Icon = item.icon;
              const active = activeNav === item.id;

              return (
                <button
                  key={item.id}
                  onClick={() => navigateTo(item.id)}
                  className={`flex w-full items-center gap-3 rounded-xl px-3 py-3 text-left text-sm font-medium transition ${
                    active
                      ? "bg-blue-500 text-white shadow-lg shadow-blue-950/30"
                      : "text-slate-400 hover:bg-white/5 hover:text-white"
                  }`}
                >
                  <Icon size={19} strokeWidth={1.8} />
                  {item.label}
                  {item.id === "pharmacies" && (
                    <span className="ml-auto rounded-md bg-white/10 px-2 py-0.5 text-[11px]">
                      {counts.total}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="mt-auto border-t border-white/10 p-5">
          <div className="mb-4 flex items-center gap-3 rounded-xl bg-white/5 p-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-blue-500/20 text-sm font-bold text-blue-300">
              {getInitials(user?.username || "Admin")}
            </div>

            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-semibold text-white">
                {user?.username || "Platform Admin"}
              </p>
              <p className="mt-0.5 text-xs text-slate-400">
                Platform Administrator
              </p>
            </div>
          </div>

          <button
            onClick={logout}
            className="flex w-full items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium text-slate-400 transition hover:bg-rose-500/10 hover:text-rose-300"
          >
            <LogOut size={18} />
            Sign out
          </button>

          <p className="mt-5 text-center text-[10px] text-slate-600">
            MediCare AI Â· Platform Console
          </p>
        </div>
      </aside>

      <div className="min-h-screen lg:pl-[270px]">
        <header className="sticky top-0 z-20 flex h-[76px] items-center justify-between border-b border-slate-200/80 bg-white/90 px-5 backdrop-blur-xl sm:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu size={21} />
            </button>

            <div>
              <p className="text-xs text-slate-400">
                Platform / Administration
              </p>
              <h2 className="mt-0.5 text-sm font-bold text-slate-900 sm:text-base">
                Platform Overview
              </h2>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-2 rounded-full border border-emerald-100 bg-emerald-50 px-3 py-2 sm:flex">
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              <span className="text-xs font-semibold text-emerald-700">
                Admin Access
              </span>
            </div>

            <div className="hidden h-9 w-px bg-slate-200 sm:block" />

            <div className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-100 text-sm font-bold text-slate-700 ring-1 ring-slate-200">
              {getInitials(user?.username || "Admin")}
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-[1600px] space-y-7 p-5 sm:p-8">
          <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-blue-600">
                <ShieldCheck size={15} />
                ADMINISTRATIVE WORKSPACE
              </div>

              <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                Dashboard Overview
              </h1>

              <p className="mt-2 max-w-xl text-sm leading-6 text-slate-500">
                Monitor pharmacy registrations, review applications and manage
                access across your platform.
              </p>
            </div>

            <button
              onClick={loadPharmacies}
              disabled={loading}
              className="inline-flex items-center justify-center gap-2 self-start rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:border-blue-200 hover:bg-blue-50 disabled:opacity-50 sm:self-auto"
            >
              <RefreshCw
                size={16}
                className={loading ? "animate-spin" : ""}
              />
              Refresh data
            </button>
          </section>

          {error && (
            <div className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
              <AlertCircle size={19} className="mt-0.5 shrink-0" />
              <div className="flex-1">{error}</div>
              <button onClick={() => setError("")}>
                <X size={17} />
              </button>
            </div>
          )}

          {success && (
            <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm font-medium text-emerald-700">
              <CheckCircle2 size={19} />
              <span className="flex-1">{success}</span>
              <button onClick={() => setSuccess("")}>
                <X size={17} />
              </button>
            </div>
          )}

          <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <StatCard
              title="Total Pharmacies"
              value={counts.total}
              description="Total registered pharmacies"
              icon={Building2}
              color="blue"
            />
            <StatCard
              title="Pending Review"
              value={counts.pending}
              description="Applications awaiting review"
              icon={Clock3}
              color="amber"
            />
            <StatCard
              title="Approved"
              value={counts.approved}
              description="Approved pharmacy accounts"
              icon={CheckCircle2}
              color="green"
            />
            <StatCard
              title="Rejected"
              value={counts.rejected}
              description="Rejected applications"
              icon={XCircle}
              color="red"
            />
            <StatCard
              title="Suspended"
              value={counts.suspended}
              description="Restricted pharmacy accounts"
              icon={Ban}
              color="slate"
            />
          </section>

                    {/* Advanced Pharmacy Statistics */}
          <section className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            {/* Account Status */}
            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <h3 className="font-bold text-slate-900">
                Account Status
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Active and inactive pharmacy accounts
              </p>

              <div className="mt-5 flex items-end justify-between">
                <div>
                  <p className="text-3xl font-bold text-emerald-600">
                    {counts.active}
                  </p>
                  <p className="text-xs text-slate-500">Active</p>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-bold text-slate-500">
                    {counts.inactive}
                  </p>
                  <p className="text-xs text-slate-500">Inactive</p>
                </div>
              </div>

              <div className="mt-4 flex h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="bg-emerald-500 transition-all"
                  style={{
                    width: `${counts.total ? (counts.active / counts.total) * 100 : 0}%`,
                  }}
                />
                <div
                  className="bg-slate-400 transition-all"
                  style={{
                    width: `${counts.total ? (counts.inactive / counts.total) * 100 : 0}%`,
                  }}
                />
              </div>
            </div>

            {/* Verification Status */}
            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <h3 className="font-bold text-slate-900">
                Verification Status
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Verified and unverified pharmacies
              </p>

              <div className="mt-5 flex items-end justify-between">
                <div>
                  <p className="text-3xl font-bold text-blue-600">
                    {counts.verified}
                  </p>
                  <p className="text-xs text-slate-500">Verified</p>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-bold text-amber-600">
                    {counts.unverified}
                  </p>
                  <p className="text-xs text-slate-500">Unverified</p>
                </div>
              </div>

              <div className="mt-4 flex h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="bg-blue-500 transition-all"
                  style={{
                    width: `${counts.total ? (counts.verified / counts.total) * 100 : 0}%`,
                  }}
                />
                <div
                  className="bg-amber-400 transition-all"
                  style={{
                    width: `${counts.total ? (counts.unverified / counts.total) * 100 : 0}%`,
                  }}
                />
              </div>
            </div>

            {/* Approval Rate */}
            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm">
              <h3 className="font-bold text-slate-900">
                Approval Rate
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Percentage of reviewed applications approved
              </p>

              <div className="mt-5">
                <p className="text-3xl font-bold text-emerald-600">
                  {counts.approvalRate}%
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  {counts.approved} approved out of{" "}
                  {counts.approved + counts.rejected} reviewed applications
                </p>
              </div>

              <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-emerald-500 transition-all"
                  style={{
                    width: `${counts.approvalRate}%`,
                  }}
                />
              </div>
            </div>
          </section>

          <section className="grid grid-cols-1 gap-5 xl:grid-cols-3">
            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm xl:col-span-2 sm:p-6">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h3 className="font-bold text-slate-900">
                    Registration Overview
                  </h3>
                  <p className="mt-1 text-xs text-slate-400">
                    Monthly registrations Â· Last 6 months
                  </p>
                </div>

                <div className="flex items-center gap-2 rounded-lg bg-blue-50 px-3 py-2 text-xs font-semibold text-blue-700">
                  <TrendingUp size={15} />
                  Registration trend
                </div>
              </div>

              <div className="mt-5 h-[245px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={registrationTrend}
                    margin={{ top: 10, right: 10, left: -20, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient
                        id="registrationGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#3b82f6"
                          stopOpacity={0.2}
                        />
                        <stop
                          offset="95%"
                          stopColor="#3b82f6"
                          stopOpacity={0}
                        />
                      </linearGradient>
                    </defs>

                    <CartesianGrid
                      stroke="#eef2f7"
                      strokeDasharray="4 4"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="month"
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: "#94a3b8", fontSize: 12 }}
                      dy={10}
                    />

                    <YAxis
                      allowDecimals={false}
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: "#94a3b8", fontSize: 12 }}
                    />

                    <Tooltip
                      contentStyle={{
                        border: "1px solid #e2e8f0",
                        borderRadius: "12px",
                        boxShadow: "0 8px 25px rgba(15,23,42,0.08)",
                      }}
                    />

                    <Area
                      type="monotone"
                      dataKey="registrations"
                      name="Registrations"
                      stroke="#3b82f6"
                      strokeWidth={2.5}
                      fill="url(#registrationGradient)"
                      activeDot={{ r: 6, strokeWidth: 0 }}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>

              <p className="mt-2 text-[11px] text-slate-400">
                Based on pharmacy registration dates available in the current
                API response.
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200/80 bg-white p-5 shadow-sm sm:p-6">
              <h3 className="font-bold text-slate-900">
                Pharmacy Distribution
              </h3>
              <p className="mt-1 text-xs text-slate-400">
                Current registration status
              </p>

              <div className="relative mt-4 h-[190px]">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={statusDistribution}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={57}
                      outerRadius={82}
                      paddingAngle={3}
                      stroke="none"
                    >
                      {statusDistribution.map((entry) => (
                        <Cell key={entry.name} fill={entry.color} />
                      ))}
                    </Pie>

                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>

                <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
                  <span className="text-3xl font-bold text-slate-900">
                    {counts.total}
                  </span>
                  <span className="mt-1 text-[10px] font-medium uppercase tracking-wider text-slate-400">
                    Pharmacies
                  </span>
                </div>
              </div>

              <div className="mt-3 space-y-3">
                {statusDistribution.map((item) => (
                  <div
                    key={item.name}
                    className="flex items-center justify-between"
                  >
                    <div className="flex items-center gap-2">
                      <span
                        className="h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: item.color }}
                      />
                      <span className="text-xs font-medium text-slate-600">
                        {item.name}
                      </span>
                    </div>

                    <span className="text-xs font-bold text-slate-800">
                      {item.value}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </section>


          {/* Activity Monitoring */}
          <section
            id="activity-monitoring"
            className="scroll-mt-24 overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm"
          >
            <div className="border-b border-slate-100 p-5 sm:p-6">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div>
                  <div className="flex items-center gap-2">
                    <div className="rounded-lg bg-indigo-50 p-2 text-indigo-600">
                      <Activity size={18} />
                    </div>
                    <h3 className="text-lg font-bold text-slate-900">
                      Activity Monitoring
                    </h3>
                  </div>

                  <p className="mt-2 text-sm text-slate-500">
                    Monitor recent pharmacy approval, rejection and suspension
                    activities across the platform.
                  </p>
                </div>

                <button
                  onClick={() => {
                    document
                      .getElementById("audit-logs")
                      ?.scrollIntoView({ behavior: "smooth" });
                  }}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:bg-indigo-50"
                >
                  View All Activities
                  <ChevronRight size={16} />
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-3 p-5 sm:grid-cols-3 sm:p-6">
              {[
                {
                  label: "Approvals",
                  value: auditLogs.filter(
                    (log) => log.action === "approve"
                  ).length,
                  icon: CheckCircle2,
                  color: "emerald",
                },
                {
                  label: "Rejections",
                  value: auditLogs.filter(
                    (log) => log.action === "reject"
                  ).length,
                  icon: XCircle,
                  color: "rose",
                },
                {
                  label: "Suspensions",
                  value: auditLogs.filter(
                    (log) => log.action === "suspend"
                  ).length,
                  icon: Ban,
                  color: "amber",
                },
                {
                  label: "Reactivations",
                  value: auditLogs.filter(
                    (log) => log.action === "reactivate"
                  ).length,
                  icon: CheckCircle2,
                  color: "blue",
                },
              ].map((item) => {
                const Icon = item.icon;

                const styles = {
                  emerald: "bg-emerald-50 text-emerald-600",
                  rose: "bg-rose-50 text-rose-600",
                  amber: "bg-amber-50 text-amber-600",
                  blue: "bg-blue-50 text-blue-600",
                };

                return (
                  <div
                    key={item.label}
                    className="rounded-xl border border-slate-200 p-4"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium text-slate-500">
                        {item.label}
                      </span>
                      <span className={`rounded-lg p-2 ${styles[item.color]}`}>
                        <Icon size={17} />
                      </span>
                    </div>
                    <p className="mt-3 text-2xl font-bold text-slate-900">
                      {item.value}
                    </p>
                  </div>
                );
              })}
            </div>

            <div className="border-t border-slate-100 p-5 sm:p-6">
              <div className="mb-5 flex items-center justify-between">
                <h4 className="font-bold text-slate-900">
                  Recent Activities
                </h4>
                <span className="text-xs font-medium text-slate-500">
                  Latest 5 records
                </span>
              </div>

              {auditLoading ? (
                <div className="py-8 text-center text-sm text-slate-500">
                  Loading recent activities...
                </div>
              ) : auditError ? (
                <div className="rounded-xl border border-rose-100 bg-rose-50 p-4 text-sm text-rose-600">
                  {auditError}
                </div>
              ) : recentActivities.length === 0 ? (
                <div className="rounded-xl border border-dashed border-slate-200 py-10 text-center">
                  <Activity
                    size={28}
                    className="mx-auto mb-3 text-slate-300"
                  />
                  <p className="font-semibold text-slate-700">
                    No activities yet
                  </p>
                  <p className="mt-1 text-sm text-slate-500">
                    Administrative activities will appear here.
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {recentActivities.map((log) => {
                    const actionStyles = {
                      approve: "bg-emerald-50 text-emerald-700",
                      reject: "bg-rose-50 text-rose-700",
                      suspend: "bg-amber-50 text-amber-700",
                      reactivate: "bg-blue-50 text-blue-700",
                    };

                    const actionLabels = {
                      approve: "Approved",
                      reject: "Rejected",
                      suspend: "Suspended",
                      reactivate: "Reactivated",
                    };

                    return (
                      <div
                        key={log.id}
                        className="flex flex-col justify-between gap-3 rounded-xl border border-slate-100 p-4 transition hover:border-slate-200 sm:flex-row sm:items-center"
                      >
                        <div className="flex min-w-0 items-start gap-3">
                          <div className="mt-1 rounded-lg bg-slate-100 p-2 text-slate-600">
                            <Activity size={16} />
                          </div>

                          <div className="min-w-0">
                            <p className="font-semibold text-slate-900">
                              {log.pharmacy_name || "Unknown Pharmacy"}
                            </p>
                            <p className="mt-1 text-sm text-slate-500">
                              By {log.actor_username || "Unknown Admin"}
                            </p>
                            <p className="mt-1 text-xs text-slate-400">
                              {log.old_status} {"\u2192"} {log.new_status}
                            </p>
                          </div>
                        </div>

                        <div className="flex shrink-0 flex-row items-center justify-between gap-3 sm:flex-col sm:items-end">
                          <span
                            className={`rounded-full px-3 py-1 text-xs font-semibold ${
                              actionStyles[log.action] ||
                              "bg-slate-100 text-slate-600"
                            }`}
                          >
                            {actionLabels[log.action] || log.action}
                          </span>

                          <span className="text-xs text-slate-500">
                            {log.created_at
                              ? new Date(log.created_at).toLocaleString(
                                  "en-GB",
                                  {
                                    day: "2-digit",
                                    month: "short",
                                    year: "numeric",
                                    hour: "2-digit",
                                    minute: "2-digit",
                                  }
                                )
                              : "Date unavailable"}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </section>


          <section
            id="pharmacy-management"
            className="scroll-mt-24 overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm"
          >
            <div className="border-b border-slate-100 p-5 sm:p-6">
              <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
                <div>
                  <div className="flex items-center gap-2">
                    <div className="rounded-lg bg-blue-50 p-2 text-blue-600">
                      <Store size={18} />
                    </div>
                    <h3 className="text-lg font-bold text-slate-900">
                      Pharmacy Management
                    </h3>
                  </div>

                  <p className="mt-2 text-sm text-slate-500">
                    Review and manage pharmacy registrations and platform
                    access.
                  </p>
                </div>

                <div className="flex flex-col gap-2 sm:flex-row">
                  <div className="relative min-w-0 sm:w-80 lg:w-96">
                    <Search
                      size={17}
                      className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />

                    <input
                      type="search"
                      value={search}
                      onChange={(event) => {
                        setSearch(event.target.value);
                        setPage(1);
                      }}
                      placeholder="Search by name, owner, email, phone or ID..."
                      className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2.5 pl-10 pr-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:bg-white focus:ring-4 focus:ring-blue-50"
                    />
                  </div>

                  <div className="relative">
                    <ArrowUpDown
                      size={15}
                      className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />

                    <select
                      value={sortBy}
                      onChange={(event) => {
                        setSortBy(event.target.value);
                        setPage(1);
                      }}
                      className="w-full appearance-none rounded-xl border border-slate-200 bg-white py-2.5 pl-9 pr-9 text-sm font-medium text-slate-600 outline-none focus:border-blue-400 sm:w-auto"
                    >
                      <option value="newest">Newest first</option>
                      <option value="oldest">Oldest first</option>
                      <option value="name">Name Aâ€“Z</option>
                      <option value="id">Pharmacy ID</option>
                    </select>

                    <ChevronDown
                      size={14}
                      className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-400"
                    />
                  </div>
                </div>
              </div>

              <div className="mt-5 flex gap-2 overflow-x-auto pb-1">
                {FILTERS.map((item) => {
                  const count =
                    item.value === "all"
                      ? counts.total
                      : counts[item.value];

                  const active = filter === item.value;

                  return (
                    <button
                      key={item.value}
                      onClick={() => {
                        setFilter(item.value);
                        setPage(1);
                      }}
                      className={`inline-flex shrink-0 items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition ${
                        active
                          ? "bg-blue-600 text-white shadow-sm"
                          : "bg-slate-100 text-slate-500 hover:bg-slate-200 hover:text-slate-800"
                      }`}
                    >
                      {item.label}
                      <span
                        className={`rounded-md px-1.5 py-0.5 text-[10px] ${
                          active
                            ? "bg-white/20 text-white"
                            : "bg-white text-slate-500"
                        }`}
                      >
                        {count}
                      </span>
                    </button>
                  );
                })}
              </div>
                            {/* Advanced Filters */}
              <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-500">
                    Verification Status
                  </label>
                  <select
                    value={verificationFilter}
                    onChange={(event) => {
                      setVerificationFilter(event.target.value);
                      setPage(1);
                    }}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-600 outline-none focus:border-blue-400"
                  >
                    <option value="all">All Verification</option>
                    <option value="verified">Verified</option>
                    <option value="not_verified">Not Verified</option>
                  </select>
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-500">
                    Account Status
                  </label>
                  <select
                    value={accountFilter}
                    onChange={(event) => {
                      setAccountFilter(event.target.value);
                      setPage(1);
                    }}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-600 outline-none focus:border-blue-400"
                  >
                    <option value="all">All Accounts</option>
                    <option value="active">Active</option>
                    <option value="inactive">Inactive</option>
                  </select>
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-500">
                    Registration From
                  </label>
                  <input
                    type="date"
                    value={dateFrom}
                    max={dateTo || undefined}
                    onChange={(event) => {
                      setDateFrom(event.target.value);
                      setPage(1);
                    }}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-600 outline-none focus:border-blue-400"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-500">
                    Registration To
                  </label>
                  <input
                    type="date"
                    value={dateTo}
                    min={dateFrom || undefined}
                    onChange={(event) => {
                      setDateTo(event.target.value);
                      setPage(1);
                    }}
                    className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-600 outline-none focus:border-blue-400"
                  />
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 bg-slate-50/70 px-5 py-3 sm:px-6">
              <div className="flex items-center gap-2 text-xs text-slate-500">
                <Filter size={14} />
                Showing{" "}
                <strong className="text-slate-800">
                  {filteredPharmacies.length}
                </strong>{" "}
                matching pharmacies
              </div>

              <button
                                onClick={() => {
                  setSearch("");
                  setFilter("all");
                  setSortBy("newest");
                  setVerificationFilter("all");
                  setAccountFilter("all");
                  setDateFrom("");
                  setDateTo("");
                  setPage(1);
                }}
                className="text-xs font-semibold text-blue-600 transition hover:text-blue-800"
              >
                Clear filters
              </button>
            </div>

            {loading ? (
              <div className="flex flex-col items-center justify-center gap-3 py-20">
                <RefreshCw
                  size={25}
                  className="animate-spin text-blue-500"
                />
                <p className="text-sm text-slate-500">
                  Loading pharmacy records...
                </p>
              </div>
            ) : filteredPharmacies.length === 0 ? (
              <div className="flex flex-col items-center justify-center px-5 py-20 text-center">
                <div className="rounded-2xl bg-slate-100 p-4 text-slate-400">
                  <Search size={25} />
                </div>

                <h4 className="mt-4 font-semibold text-slate-800">
                  No pharmacies found
                </h4>

                <p className="mt-1 max-w-sm text-sm text-slate-400">
                  Try changing your search term or selecting another status
                  filter.
                </p>
              </div>
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[950px] text-left">
                    <thead className="bg-slate-50/80">
                      <tr className="text-[10px] font-bold uppercase tracking-[0.12em] text-slate-400">
                        <th className="px-6 py-4">Pharmacy</th>
                        <th className="px-6 py-4">Owner Information</th>
                        <th className="px-6 py-4">Contact</th>
                        <th className="px-6 py-4">Registration Date</th>
                        <th className="px-6 py-4">Status</th>
                        <th className="px-6 py-4 text-right">Actions</th>
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-slate-100">
                      {paginatedPharmacies.map((pharmacy) => (
                        <tr
                          key={pharmacy.id}
                          className="group transition hover:bg-blue-50/30"
                        >
                          <td className="px-6 py-4">
                            <div className="flex items-center gap-3">
                              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-blue-50 text-xs font-bold text-blue-700">
                                {getInitials(pharmacy.name)}
                              </div>

                              <div>
                                <p className="text-sm font-semibold text-slate-800">
                                  {pharmacy.name}
                                </p>
                                <p className="mt-1 text-xs text-slate-400">
                                  ID #{pharmacy.id}
                                </p>
                              </div>
                            </div>
                          </td>

                          <td className="px-6 py-4">
                            <p className="text-sm font-medium text-slate-700">
                              {pharmacy.owner_name || "Not available"}
                            </p>
                            <p className="mt-1 text-xs text-slate-400">
                              {pharmacy.email || "No email available"}
                            </p>
                          </td>

                          <td className="px-6 py-4 text-sm text-slate-600">
                            {pharmacy.phone || "Not available"}
                          </td>

                          <td className="px-6 py-4 text-sm text-slate-500">
                            {formatDate(pharmacy.registration_date)}
                          </td>

                          <td className="px-6 py-4">
                            <StatusBadge status={pharmacy.status} />
                          </td>

                          <td className="px-6 py-4">
                            <div className="flex items-center justify-end gap-2">
                              <button
                                onClick={() =>
                                  setSelectedPharmacy(pharmacy)
                                }
                                title="View pharmacy details"
                                className="rounded-lg border border-slate-200 p-2 text-slate-500 transition hover:border-blue-200 hover:bg-blue-50 hover:text-blue-600"
                              >
                                <Eye size={16} />
                              </button>

                              {pharmacy.status === "pending" && (
                                <>
                                  <button
                                    onClick={() =>
                                      updateStatus(pharmacy.id, "approve")
                                    }
                                    disabled={actionLoading !== null}
                                    className="rounded-lg bg-emerald-600 px-3 py-2 text-xs font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50"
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
                                    className="rounded-lg border border-rose-200 px-3 py-2 text-xs font-semibold text-rose-600 transition hover:bg-rose-50 disabled:opacity-50"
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
                                  className="rounded-lg border border-amber-200 px-3 py-2 text-xs font-semibold text-amber-700 transition hover:bg-amber-50 disabled:opacity-50"
                                >
                                  {actionLoading ===
                                  `${pharmacy.id}-suspend`
                                    ? "Suspending..."
                                    : "Suspend"}
                                </button>
                              )}

                              {pharmacy.status === "suspended" && (
  <button
    onClick={() => updateStatus(pharmacy.id, "reactivate")}
    disabled={actionLoading !== null}
    className="rounded-lg border border-emerald-200 px-3 py-2 text-xs font-semibold text-emerald-700 transition hover:bg-emerald-50 disabled:opacity-50"
  >
    {actionLoading === `${pharmacy.id}-reactivate`
      ? "Reactivating..."
      : "Reactivate"}
  </button>
)}

{pharmacy.status === "rejected" && (
  <span className="px-2 text-xs text-slate-400">
    No action
  </span>
)}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex flex-col justify-between gap-3 border-t border-slate-100 px-5 py-4 sm:flex-row sm:items-center sm:px-6">
                  <p className="text-xs text-slate-500">
                    Showing{" "}
                    <strong className="text-slate-800">
                      {(currentPage - 1) * PAGE_SIZE + 1}
                    </strong>{" "}
                    to{" "}
                    <strong className="text-slate-800">
                      {Math.min(
                        currentPage * PAGE_SIZE,
                        filteredPharmacies.length
                      )}
                    </strong>{" "}
                    of{" "}
                    <strong className="text-slate-800">
                      {filteredPharmacies.length}
                    </strong>{" "}
                    records
                  </p>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() =>
                        setPage((previous) => Math.max(1, previous - 1))
                      }
                      disabled={currentPage === 1}
                      className="rounded-lg border border-slate-200 p-2 text-slate-500 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-30"
                    >
                      <ChevronLeft size={16} />
                    </button>

                    <span className="min-w-16 text-center text-xs font-semibold text-slate-600">
                      Page {currentPage} / {totalPages}
                    </span>

                    <button
                      onClick={() =>
                        setPage((previous) =>
                          Math.min(totalPages, previous + 1)
                        )
                      }
                      disabled={currentPage === totalPages}
                      className="rounded-lg border border-slate-200 p-2 text-slate-500 transition hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-30"
                    >
                      <ChevronRight size={16} />
                    </button>
                  </div>
                </div>
              </>
            )}
          </section>
          {/* Platform Audit Logs */}
          <section
            id="audit-logs"
            className="scroll-mt-24 overflow-hidden rounded-2xl border border-slate-200/80 bg-white shadow-sm"
          >
            <div className="border-b border-slate-100 p-5 sm:p-6">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div>
                  <div className="flex items-center gap-2">
                    <div className="rounded-lg bg-blue-50 p-2 text-blue-600">
                      <Activity size={18} />
                    </div>
                    <h3 className="text-lg font-bold text-slate-900">
                      Platform Audit Logs
                    </h3>
                  </div>

                  <p className="mt-2 text-sm text-slate-500">
                    Monitor pharmacy approval, rejection and suspension
                    activities performed by platform administrators.
                  </p>
                </div>

                <button
                  onClick={loadAuditLogs}
                  disabled={auditLoading}
                  className="inline-flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-sm font-semibold text-slate-700 shadow-sm transition hover:bg-blue-50 disabled:opacity-50"
                >
                  <RefreshCw
                    size={16}
                    className={auditLoading ? "animate-spin" : ""}
                  />
                  Refresh Logs
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3 p-5 sm:grid-cols-5 sm:p-6">
              {[
                {
                  label: "Total Activities",
                  value: auditLogs.length,
                  icon: Activity,
                  color: "blue",
                },
                {
                  label: "Approved",
                  value: auditLogs.filter(
                    (log) => log.action === "approve"
                  ).length,
                  icon: CheckCircle2,
                  color: "emerald",
                },
                {
                  label: "Rejected",
                  value: auditLogs.filter(
                    (log) => log.action === "reject"
                  ).length,
                  icon: XCircle,
                  color: "rose",
                },
                {
                  label: "Suspended",
                  value: auditLogs.filter(
                    (log) => log.action === "suspend"
                  ).length,
                  icon: Ban,
                  color: "amber",
                },
                {
  label: "Reactivated",
  value: auditLogs.filter(
    (log) => log.action === "reactivate"
  ).length,
  icon: CheckCircle2,
  color: "blue",
},
              ].map((item) => {
                const Icon = item.icon;

                const colorStyles = {
                  blue: "bg-blue-50 text-blue-600",
                  emerald: "bg-emerald-50 text-emerald-600",
                  rose: "bg-rose-50 text-rose-600",
                  amber: "bg-amber-50 text-amber-600",
                };

                return (
                  <div
                    key={item.label}
                    className="rounded-xl border border-slate-200 p-4"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-medium text-slate-500">
                        {item.label}
                      </span>
                      <span
                        className={`rounded-lg p-2 ${colorStyles[item.color]}`}
                      >
                        <Icon size={16} />
                      </span>
                    </div>

                    <p className="mt-3 text-2xl font-bold text-slate-900">
                      {item.value}
                    </p>
                  </div>
                );
              })}
            </div>

            <div className="flex flex-col gap-3 border-y border-slate-100 bg-slate-50/70 p-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
              <div className="relative w-full sm:max-w-sm">
                <Search
                  size={16}
                  className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400"
                />
                <input
                  type="search"
                  value={auditSearch}
                  onChange={(event) => setAuditSearch(event.target.value)}
                  placeholder="Search pharmacy or administrator..."
                  className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-3 text-sm outline-none transition placeholder:text-slate-400 focus:border-blue-400 focus:ring-4 focus:ring-blue-50"
                />
              </div>

              <select
                value={auditActionFilter}
                onChange={(event) =>
                  setAuditActionFilter(event.target.value)
                }
                className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm font-medium text-slate-600 outline-none focus:border-blue-400 sm:w-48"
              >
                <option value="all">All Activities</option>
                <option value="approve">Approved</option>
                <option value="reactivate">Reactivated</option>
                <option value="reject">Rejected</option>
                <option value="suspend">Suspended</option>
              </select>
            </div>

            <div className="grid grid-cols-1 gap-3 border-b border-slate-100 bg-white p-5 sm:grid-cols-2 sm:px-6">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-500">
                  Date From
                </label>
                <input
                  type="date"
                  value={auditDateFrom}
                  max={auditDateTo || undefined}
                  onChange={(event) => setAuditDateFrom(event.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-600 outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-50"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-500">
                  Date To
                </label>
                <input
                  type="date"
                  value={auditDateTo}
                  min={auditDateFrom || undefined}
                  onChange={(event) => setAuditDateTo(event.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-600 outline-none focus:border-blue-400 focus:ring-4 focus:ring-blue-50"
                />
              </div>
            </div>
            {auditError && (
              <div className="m-5 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
                <AlertCircle size={18} className="shrink-0" />
                <p>{auditError}</p>
              </div>
            )}

            {auditLoading ? (
              <div className="flex flex-col items-center justify-center gap-3 py-16">
                <RefreshCw size={25} className="animate-spin text-blue-500" />
                <p className="text-sm text-slate-500">
                  Loading audit activities...
                </p>
              </div>
            ) : (
              <>
                {(() => {
                  const normalizedSearch = auditSearch.trim().toLowerCase();

                  const filteredLogs = auditLogs.filter((log) => {
                    const matchesAction =
                      auditActionFilter === "all" ||
                      log.action === auditActionFilter;

                    const matchesSearch = [
                      log.pharmacy_name,
                      log.actor_username,
                      log.action,
                      log.old_status,
                      log.new_status,
                    ]
                      .filter(Boolean)
                      .join(" ")
                      .toLowerCase()
                      .includes(normalizedSearch);

                    const logDate = log.created_at
                      ? (() => {
                          const date = new Date(log.created_at);
                          return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
                        })()
                      : "";

                    const matchesDateFrom =
                      !auditDateFrom || logDate >= auditDateFrom;

                    const matchesDateTo =
                      !auditDateTo || logDate <= auditDateTo;

                    return (
                      matchesAction &&
                      matchesSearch &&
                      matchesDateFrom &&
                      matchesDateTo
                    );
                  });

                  const totalPages = Math.max(
                    1,
                    Math.ceil(filteredLogs.length / auditPageSize)
                  );

                  const currentPage = Math.min(auditPage, totalPages);

                  const startIndex = (currentPage - 1) * auditPageSize;

                  const paginatedLogs = filteredLogs.slice(
                    startIndex,
                    startIndex + auditPageSize
                  );

                  return filteredLogs.length === 0 ? (
                    <div className="flex flex-col items-center justify-center px-5 py-16 text-center">
                      <div className="rounded-2xl bg-slate-100 p-4 text-slate-400">
                        <Activity size={25} />
                      </div>

                      <h4 className="mt-4 font-semibold text-slate-800">
                        {auditLogs.length === 0
                          ? "No audit activities yet"
                          : "No matching activities"}
                      </h4>

                      <p className="mt-1 max-w-sm text-sm text-slate-400">
                        {auditLogs.length === 0
                          ? "Pharmacy status changes will appear here when administrators perform actions."
                          : "Try changing your search term or activity filter."}
                      </p>
                    </div>
                  ) : (
                    <div className="overflow-x-auto">
                      <table className="w-full min-w-[900px] text-left">
                        <thead className="bg-slate-50/80">
                          <tr className="text-[10px] font-bold uppercase tracking-[0.12em] text-slate-400">
                            <th className="px-5 py-4">Pharmacy</th>
                            <th className="px-5 py-4">Administrator</th>
                            <th className="px-5 py-4">Action</th>
                            <th className="px-5 py-4">Status Change</th>
                            <th className="px-5 py-4">Date & Time</th>
                          </tr>
                        </thead>

                        <tbody className="divide-y divide-slate-100">
                          {paginatedLogs.map((log) => {
                            const actionStyles = {
                              approve:
                                "bg-emerald-50 text-emerald-700",
                              reject: "bg-rose-50 text-rose-700",
                              suspend: "bg-amber-50 text-amber-700",
                              reactivate: "bg-blue-50 text-blue-700",
                            };

                            const actionLabels = {
                              approve: "Approved",
                              reject: "Rejected",
                              suspend: "Suspended",
                              reactivate: "Reactivated",
                            };

                            return (
                              <tr
                                key={log.id}
                                className="transition hover:bg-blue-50/30"
                              >
                                <td className="px-5 py-4">
                                  <p className="text-sm font-semibold text-slate-800">
                                    {log.pharmacy_name || "Unknown Pharmacy"}
                                  </p>
                                  <p className="mt-1 text-xs text-slate-400">
                                    Pharmacy ID #{log.pharmacy}
                                  </p>
                                </td>

                                <td className="px-5 py-4">
                                  <div className="flex items-center gap-2">
                                    <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 text-xs font-bold text-slate-600">
                                      {getInitials(log.actor_username || "Admin")}
                                    </div>
                                    <span className="text-sm font-medium text-slate-700">
                                      {log.actor_username || "System / Unknown"}
                                    </span>
                                  </div>
                                </td>

                                <td className="px-5 py-4">
                                  <span
                                    className={`inline-flex rounded-lg px-2.5 py-1 text-xs font-semibold ${
                                      actionStyles[log.action] ||
                                      "bg-slate-100 text-slate-600"
                                    }`}
                                  >
                                    {actionLabels[log.action] || log.action}
                                  </span>
                                </td>

                                <td className="px-5 py-4">
                                  <div className="flex items-center gap-2 text-xs font-medium">
                                    <span className="rounded-md bg-slate-100 px-2 py-1 text-slate-600">
                                      {log.old_status}
                                    </span>
                                    <ArrowDown
                                      size={13}
                                      className="rotate-[-90deg] text-slate-400"
                                    />
                                    <span className="rounded-md bg-blue-50 px-2 py-1 text-blue-700">
                                      {log.new_status}
                                    </span>
                                  </div>
                                </td>

                                <td className="px-5 py-4">
                                  <p className="text-sm font-medium text-slate-700">
                                    {log.created_at
                                      ? new Intl.DateTimeFormat("en-GB", {
                                          day: "2-digit",
                                          month: "short",
                                          year: "numeric",
                                        }).format(new Date(log.created_at))
                                      : "Not available"}
                                  </p>
                                  <p className="mt-1 text-xs text-slate-400">
                                    {log.created_at
                                      ? new Intl.DateTimeFormat("en-GB", {
                                          hour: "2-digit",
                                          minute: "2-digit",
                                          second: "2-digit",
                                        }).format(new Date(log.created_at))
                                      : ""}
                                  </p>
                                </td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>

                      <div className="flex flex-col gap-3 border-t border-slate-100 px-5 py-4 sm:flex-row sm:items-center sm:justify-between">
                        <p className="text-xs text-slate-500">
                          Showing {startIndex + 1} to {Math.min(startIndex + auditPageSize, filteredLogs.length)} of {filteredLogs.length} activities
                        </p>

                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => setAuditPage((page) => Math.max(1, page - 1))}
                            disabled={currentPage === 1}
                            className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 disabled:opacity-40"
                          >
                            Previous
                          </button>

                          <span className="px-2 text-xs font-semibold text-slate-600">
                            Page {currentPage} of {totalPages}
                          </span>

                          <button
                            type="button"
                            onClick={() => setAuditPage((page) => Math.min(totalPages, page + 1))}
                            disabled={currentPage >= totalPages}
                            className="rounded-lg border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-600 disabled:opacity-40"
                          >
                            Next
                          </button>
                        </div>
                      </div>
                    </div>
                  );
                })()}
              </>
            )}
          </section>
          <footer className="flex flex-col justify-between gap-2 pb-3 text-xs text-slate-400 sm:flex-row sm:items-center">
            <p>
              {"\u00A9"} {new Date().getFullYear()} MediCare AI. All rights reserved.
            </p>
            <p className="flex items-center gap-1.5">
              <ShieldCheck size={13} />
              Secure Platform Administration
            </p>
          </footer>
        </main>
      </div>

      {confirmation && (
        <div
          className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/60 p-4 backdrop-blur-sm"
          onMouseDown={(event) => {
            if (
              event.target === event.currentTarget &&
              !actionLoading
            ) {
              setConfirmation(null);
            }
          }}
        >
          <div className="w-full max-w-md overflow-hidden rounded-2xl bg-white shadow-2xl">
            <div className="border-b border-slate-100 p-6">
              <div className={`mb-4 flex h-12 w-12 items-center justify-center rounded-xl ${
                confirmation.action === "reject"
                  ? "bg-rose-50 text-rose-600"
                  : confirmation.action === "suspend"
                    ? "bg-amber-50 text-amber-600"
                    : "bg-blue-50 text-blue-600"
              }`}>
                <ShieldAlert size={24} />
              </div>

              <h3 className="text-lg font-bold text-slate-900">
                Confirm {
                  confirmation.action.charAt(0).toUpperCase() +
                  confirmation.action.slice(1)
                } Pharmacy
              </h3>

              <p className="mt-2 text-sm leading-6 text-slate-500">
                Are you sure you want to {
                  confirmation.action
                } this pharmacy?
              </p>
            </div>

            <div className="bg-slate-50 px-6 py-4">
              <p className="text-xs font-medium text-slate-400">
                PHARMACY
              </p>
              <p className="mt-1 font-semibold text-slate-800">
                {confirmation.pharmacyName}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Pharmacy ID #{confirmation.pharmacyId}
              </p>

              <p className="mt-4 text-xs leading-5 text-slate-500">
                {confirmation.action === "approve" &&
                  "This pharmacy will receive approval and access to operational features."}
                {confirmation.action === "reject" &&
                  "This application will be marked as rejected. Please verify your decision before continuing."}
                {confirmation.action === "suspend" &&
                  "This pharmacy will lose access to operational features until it is reactivated."}
                {confirmation.action === "reactivate" &&
                  "This pharmacy will regain approved status and access to operational features."}
              </p>
            </div>

            <div className="flex justify-end gap-3 p-6">
              <button
                type="button"
                onClick={() => setConfirmation(null)}
                disabled={actionLoading !== null}
                className="rounded-xl border border-slate-200 px-4 py-2.5 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
              >
                Cancel
              </button>

              <button
                type="button"
                onClick={confirmStatusUpdate}
                disabled={actionLoading !== null}
                className={`rounded-xl px-5 py-2.5 text-sm font-semibold text-white transition disabled:cursor-not-allowed disabled:opacity-60 ${
                  confirmation.action === "reject"
                    ? "bg-rose-600 hover:bg-rose-700"
                    : confirmation.action === "suspend"
                      ? "bg-amber-600 hover:bg-amber-700"
                      : "bg-blue-600 hover:bg-blue-700"
                }`}
              >
                {actionLoading
                  ? "Processing..."
                  : "Confirm Action"}
              </button>
            </div>
          </div>
        </div>
      )}
     <PharmacyDetailsModal
  pharmacy={selectedPharmacy}
  auditLogs={auditLogs}
  onClose={() => setSelectedPharmacy(null)}
/>
    </div>
  );
}
