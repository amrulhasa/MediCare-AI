
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Bell,
  RefreshCw,
  Check,
  AlertTriangle,
  CalendarClock,
  ShoppingBag,
  Info,
  Mail,
  MailOpen,
  Clock,
  Package,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const ALLOWED_ROLES = [
  "pharmacy_owner",
  "manager",
  "pharmacist",
  "cashier",
  "inventory_manager",
  "accountant",
];

const FILTERS = [
  { id: "all", label: "All" },
  { id: "unread", label: "Unread" },
  { id: "read", label: "Read" },
];

const NOTIFICATION_TYPES = {
  low_stock: {
    label: "Low Stock",
    icon: Package,
    color: "text-orange-600",
    background: "bg-orange-50",
  },
  expiry: {
    label: "Expired Medicine",
    icon: AlertTriangle,
    color: "text-red-600",
    background: "bg-red-50",
  },
  expiring_soon: {
    label: "Expiring Soon",
    icon: CalendarClock,
    color: "text-amber-600",
    background: "bg-amber-50",
  },
  purchase: {
    label: "Purchase",
    icon: ShoppingBag,
    color: "text-blue-600",
    background: "bg-blue-50",
  },
  system: {
    label: "System",
    icon: Info,
    color: "text-purple-600",
    background: "bg-purple-50",
  },
};

const getList = (response) =>
  Array.isArray(response) ? response : response?.results ?? [];

const formatDate = (value) => {
  if (!value) return "Date unavailable";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Date unavailable";
  }

  return date.toLocaleString("en-BD", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
};

export default function NotificationManagement() {
  const { user, accessToken } = useAuth();

  const canView = ALLOWED_ROLES.includes(user?.role);

  const [notifications, setNotifications] = useState([]);
  const [activeFilter, setActiveFilter] = useState("all");

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [updatingId, setUpdatingId] = useState(null);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadNotifications = useCallback(
    async (isRefresh = false) => {
      if (!accessToken) return;

      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");
      setSuccess("");

      try {
        const response = await apiRequest("/api/notifications/", {
          token: accessToken,
        });

        setNotifications(getList(response));
      } catch (err) {
        setError(err.message || "Failed to load notifications.");
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [accessToken]
  );

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  const unreadCount = useMemo(
    () => notifications.filter((item) => !item.is_read).length,
    [notifications]
  );

  const readCount = notifications.length - unreadCount;

  const filteredNotifications = useMemo(() => {
    if (activeFilter === "unread") {
      return notifications.filter((item) => !item.is_read);
    }

    if (activeFilter === "read") {
      return notifications.filter((item) => item.is_read);
    }

    return notifications;
  }, [notifications, activeFilter]);

  const handleReadToggle = async (notification) => {
    if (!accessToken || updatingId !== null) return;

    const nextReadStatus = !notification.is_read;

    setUpdatingId(notification.id);
    setError("");
    setSuccess("");

    try {
      await apiRequest(`/api/notifications/${notification.id}/`, {
        method: "PATCH",
        body: {
          is_read: nextReadStatus,
        },
        token: accessToken,
      });

      setNotifications((previous) =>
        previous.map((item) =>
          item.id === notification.id
            ? { ...item, is_read: nextReadStatus }
            : item
        )
      );

      setSuccess(
        nextReadStatus
          ? "Notification marked as read."
          : "Notification marked as unread."
      );
    } catch (err) {
      setError(err.message || "Failed to update notification.");
    } finally {
      setUpdatingId(null);
    }
  };

  if (!canView) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-red-700">
        You do not have permission to view notifications.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <section className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-50 p-3 text-blue-600">
              <Bell size={25} />
            </div>

            <div>
              <h2 className="text-2xl font-bold text-gray-800">
                Notifications
              </h2>

              <p className="mt-1 text-sm text-gray-500">
                Stay updated about your pharmacy activities and alerts.
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => loadNotifications(true)}
            disabled={refreshing || loading}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={refreshing ? "animate-spin" : ""}
            />
            Refresh
          </button>
        </div>
      </section>

      {/* Summary */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-gray-500">
              Total Notifications
            </p>
            <Bell size={20} className="text-blue-500" />
          </div>

          <p className="mt-3 text-3xl font-bold text-gray-800">
            {notifications.length}
          </p>
        </div>

        <div className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-gray-500">
              Unread
            </p>
            <Mail size={20} className="text-orange-500" />
          </div>

          <p className="mt-3 text-3xl font-bold text-orange-600">
            {unreadCount}
          </p>
        </div>

        <div className="rounded-xl border border-gray-100 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <p className="text-sm font-medium text-gray-500">
              Read
            </p>
            <MailOpen size={20} className="text-green-500" />
          </div>

          <p className="mt-3 text-3xl font-bold text-green-600">
            {readCount}
          </p>
        </div>
      </section>

      {/* Messages */}
      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-lg border border-green-200 bg-green-50 p-4 text-sm text-green-700">
          {success}
        </div>
      )}

      {/* Notification List */}
      <section className="overflow-hidden rounded-xl border border-gray-100 bg-white shadow-sm">
        <div className="flex flex-col gap-4 border-b border-gray-100 p-5 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              Your Notifications
            </h3>

            <p className="mt-1 text-sm text-gray-500">
              {unreadCount} unread notification{unreadCount !== 1 ? "s" : ""}
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {FILTERS.map((filter) => (
              <button
                key={filter.id}
                type="button"
                onClick={() => setActiveFilter(filter.id)}
                className={`rounded-lg px-4 py-2 text-sm font-medium transition ${
                  activeFilter === filter.id
                    ? "bg-blue-600 text-white"
                    : "border border-gray-200 text-gray-600 hover:bg-gray-50"
                }`}
              >
                {filter.label}
                {filter.id === "unread" && (
                  <span className="ml-2">
                    ({unreadCount})
                  </span>
                )}
              </button>
            ))}
          </div>
        </div>

        <div className="divide-y divide-gray-100">
          {loading ? (
            <div className="p-10 text-center text-sm text-gray-500">
              <RefreshCw
                size={22}
                className="mx-auto mb-3 animate-spin text-blue-500"
              />
              Loading notifications...
            </div>
          ) : filteredNotifications.length === 0 ? (
            <div className="p-12 text-center">
              <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-gray-100 text-gray-400">
                <Bell size={26} />
              </div>

              <h4 className="font-semibold text-gray-700">
                {activeFilter === "unread"
                  ? "No Unread Notifications"
                  : activeFilter === "read"
                    ? "No Read Notifications"
                    : "No Notifications Yet"}
              </h4>

              <p className="mt-2 text-sm text-gray-500">
                {activeFilter === "all"
                  ? "Your pharmacy notifications will appear here."
                  : "There are no notifications in this category."}
              </p>
            </div>
          ) : (
            filteredNotifications.map((notification) => {
              const config =
                NOTIFICATION_TYPES[notification.notification_type] ||
                NOTIFICATION_TYPES.system;

              const Icon = config.icon;
              const isUpdating = updatingId === notification.id;

              return (
                <article
                  key={notification.id}
                  className={`p-5 transition hover:bg-gray-50 ${
                    !notification.is_read ? "bg-blue-50/30" : ""
                  }`}
                >
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
                    <div
                      className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${config.background} ${config.color}`}
                    >
                      <Icon size={22} />
                    </div>

                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <h4 className="font-semibold text-gray-800">
                          {notification.title}
                        </h4>

                        {!notification.is_read && (
                          <span className="rounded-full bg-blue-100 px-2.5 py-1 text-xs font-semibold text-blue-700">
                            New
                          </span>
                        )}
                      </div>

                      <p className="mt-2 whitespace-pre-wrap break-words text-sm leading-6 text-gray-600">
                        {notification.message}
                      </p>

                      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-gray-500">
                        <span className="inline-flex items-center gap-1.5">
                          <span
                            className={`h-2 w-2 rounded-full ${config.background}`}
                          />
                          {config.label}
                        </span>

                        <span className="inline-flex items-center gap-1.5">
                          <Clock size={13} />
                          {formatDate(notification.created_at)}
                        </span>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => handleReadToggle(notification)}
                      disabled={isUpdating || updatingId !== null}
                      className={`inline-flex shrink-0 items-center justify-center gap-2 rounded-lg border px-3 py-2 text-xs font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${
                        notification.is_read
                          ? "border-gray-200 text-gray-600 hover:bg-gray-100"
                          : "border-blue-200 text-blue-700 hover:bg-blue-50"
                      }`}
                    >
                      {isUpdating ? (
                        <RefreshCw size={14} className="animate-spin" />
                      ) : notification.is_read ? (
                        <Mail size={14} />
                      ) : (
                        <Check size={14} />
                      )}

                      {notification.is_read
                        ? "Mark as unread"
                        : "Mark as read"}
                    </button>
                  </div>
                </article>
              );
            })
          )}
        </div>

        {!loading && filteredNotifications.length > 0 && (
          <div className="border-t border-gray-100 bg-gray-50 px-5 py-3 text-xs text-gray-500">
            Showing {filteredNotifications.length} of {notifications.length} notifications
          </div>
        )}
      </section>
    </div>
  );
}
