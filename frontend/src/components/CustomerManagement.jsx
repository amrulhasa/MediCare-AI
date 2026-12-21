
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Plus,
  RefreshCw,
  Search,
  X,
  Pencil,
  Users,
  Phone,
  Mail,
  MapPin,
  Archive,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const READ_ROLES = [
  "pharmacy_owner",
  "manager",
  "pharmacist",
  "cashier",
];

const WRITE_ROLES = [
  "pharmacy_owner",
  "manager",
  "cashier",
];

const ARCHIVE_ROLES = [
  "pharmacy_owner",
  "manager",
];

const INITIAL_FORM = {
  name: "",
  phone: "",
  email: "",
  address: "",
};

const getList = (response) =>
  Array.isArray(response) ? response : response?.results ?? [];

export default function CustomerManagement() {
  const { user, accessToken } = useAuth();

  const canRead = READ_ROLES.includes(user?.role);
  const canWrite = WRITE_ROLES.includes(user?.role);
  const canArchive = ARCHIVE_ROLES.includes(user?.role);

  const [customers, setCustomers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [search, setSearch] = useState("");
  const [showArchived, setShowArchived] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingCustomer, setEditingCustomer] = useState(null);
  const [form, setForm] = useState({ ...INITIAL_FORM });

  const loadCustomers = useCallback(async (isRefresh = false) => {
    if (!accessToken) return;

    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
            const endpoint = showArchived
        ? "/api/customers/?status=archived"
        : "/api/customers/";

      const response = await apiRequest(endpoint, {
        token: accessToken,
      });

      setCustomers(getList(response));
    } catch (err) {
      setError(err.message || "Failed to load customers.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [accessToken, showArchived]);

  useEffect(() => {
    loadCustomers();
  }, [loadCustomers]);

  const filteredCustomers = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) return customers;

    return customers.filter((customer) =>
      [
        customer.name,
        customer.phone,
        customer.email,
        customer.address,
      ]
        .filter(Boolean)
        .some((value) =>
          String(value).toLowerCase().includes(query)
        )
    );
  }, [customers, search]);

  const openAddModal = () => {
    setEditingCustomer(null);
    setForm({ ...INITIAL_FORM });
    setError("");
    setSuccess("");
    setModalOpen(true);
  };

  const openEditModal = (customer) => {
    setEditingCustomer(customer);

    setForm({
      name: customer.name || "",
      phone: customer.phone || "",
      email: customer.email || "",
      address: customer.address || "",
    });

    setError("");
    setSuccess("");
    setModalOpen(true);
  };

  const closeModal = () => {
    if (submitting) return;

    setModalOpen(false);
    setEditingCustomer(null);
    setForm({ ...INITIAL_FORM });
    setError("");
  };

  const handleChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!canWrite) return;

    if (!form.name.trim()) {
      setError("Customer name is required.");
      return;
    }

    if (!form.phone.trim()) {
      setError("Phone number is required.");
      return;
    }

    const payload = {
      name: form.name.trim(),
      phone: form.phone.trim(),
      email: form.email.trim(),
      address: form.address.trim(),
    };

    setSubmitting(true);
    setError("");
    setSuccess("");

    try {
      if (editingCustomer) {
        await apiRequest(
          `/api/customers/${editingCustomer.id}/`,
          {
            method: "PATCH",
            body: payload,
            token: accessToken,
          }
        );

        setSuccess("Customer updated successfully.");
      } else {
        await apiRequest("/api/customers/", {
          method: "POST",
          body: payload,
          token: accessToken,
        });

        setSuccess("Customer created successfully.");
      }

      setModalOpen(false);
      setEditingCustomer(null);
      setForm({ ...INITIAL_FORM });

      await loadCustomers();
    } catch (err) {
      setError(err.message || "Failed to save customer.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleArchive = async (customer) => {
    if (!canArchive) return;

    const confirmed = window.confirm(
      `Are you sure you want to archive ${customer.name}?`
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");

    try {
      await apiRequest(
        `/api/customers/${customer.id}/archive/`,
        {
          method: "POST",
          token: accessToken,
        }
      );

      setSuccess("Customer archived successfully.");
      await loadCustomers();
    } catch (err) {
      setError(err.message || "Failed to archive customer.");
    }
  };

      const handleRestore = async (customer) => {
    if (!canArchive) return;

    const confirmed = window.confirm(
      `Are you sure you want to restore ${customer.name}?`
    );

    if (!confirmed) return;

    setError("");
    setSuccess("");

    try {
      await apiRequest(
        `/api/customers/${customer.id}/restore/`,
        {
          method: "POST",
          token: accessToken,
        }
      );

      setSuccess("Customer restored successfully.");
      await loadCustomers();
    } catch (err) {
      setError(err.message || "Failed to restore customer.");
    }
  };

  if (!canRead) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-red-700">
        You do not have permission to view customers.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">
            Customer Management
          </h2>
          <p className="mt-1 text-sm text-gray-500">
            Manage your pharmacy customers and contact information.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => loadCustomers(true)}
            disabled={refreshing}
            className="inline-flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={refreshing ? "animate-spin" : ""}
            />
            Refresh
          </button>

          {canWrite && (
            <button
              type="button"
              onClick={openAddModal}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
            >
              <Plus size={17} />
              Add Customer
            </button>
          )}
        </div>
      </div>

            {/* Active / Archived Customer Toggle */}
      {canArchive && (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setShowArchived(false);
              setSearch("");
              setError("");
              setSuccess("");
            }}
            className={`rounded-lg px-4 py-2 text-sm font-medium ${
              !showArchived
                ? "bg-blue-600 text-white"
                : "border border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
            }`}
          >
            Active Customers
          </button>

          <button
            type="button"
            onClick={() => {
              setShowArchived(true);
              setSearch("");
              setError("");
              setSuccess("");
            }}
            className={`rounded-lg px-4 py-2 text-sm font-medium ${
              showArchived
                ? "bg-blue-600 text-white"
                : "border border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
            }`}
          >
            Archived Customers
          </button>
        </div>
      )}

      {/* Messages */}
      {error && !modalOpen && (
        <div className="flex items-start justify-between gap-3 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <span>{error}</span>
          <button
            type="button"
            onClick={() => setError("")}
            aria-label="Dismiss error"
          >
            <X size={17} />
          </button>
        </div>
      )}

      {success && (
        <div className="flex items-start justify-between gap-3 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-700">
          <span>{success}</span>
          <button
            type="button"
            onClick={() => setSuccess("")}
            aria-label="Dismiss success"
          >
            <X size={17} />
          </button>
        </div>
      )}

      {/* Summary */}
      <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
        <div className="flex items-center gap-3">
          <div className="rounded-lg bg-blue-50 p-3 text-blue-600">
            <Users size={24} />
          </div>
          <div>
            <p className="text-sm text-gray-500">
              {showArchived ? "Total Archived Customers" : "Total Active Customers"}
            </p>
            <p className="text-2xl font-bold text-gray-800">
              {customers.length}
            </p>
          </div>
        </div>
      </div>

      {/* Search */}
      <div className="relative">
        <Search
          size={18}
          className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
        />
        <input
          type="text"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search by customer name, phone or email..."
          className="w-full rounded-lg border border-gray-300 py-3 pl-10 pr-4 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
        />
      </div>

      {/* Customer List */}
      <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
        <div className="border-b border-gray-200 px-5 py-4">
          <h3 className="font-semibold text-gray-800">
            Customer List
          </h3>
          <p className="mt-1 text-xs text-gray-500">
            Showing {filteredCustomers.length} of {customers.length} {showArchived ? "archived" : "active"} customers
          </p>
        </div>

        {loading ? (
          <div className="p-10 text-center text-sm text-gray-500">
            Loading customers...
          </div>
        ) : filteredCustomers.length === 0 ? (
          <div className="p-10 text-center">
            <Users
              size={35}
              className="mx-auto mb-3 text-gray-300"
            />
            <p className="font-medium text-gray-700">
              {search ? "No matching customers found." : "No customers yet."}
            </p>
            <p className="mt-1 text-sm text-gray-500">
              {search
                ? "Try another search term."
                : "Add your first customer to get started."}
            </p>
          </div>
        ) : (
          <>
            {/* Desktop Table */}
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                  <tr>
                    <th className="px-5 py-3">Customer</th>
                    <th className="px-5 py-3">Phone</th>
                    <th className="px-5 py-3">Email</th>
                    <th className="px-5 py-3">Address</th>
                    <th className="px-5 py-3 text-right">Action</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-gray-100">
                  {filteredCustomers.map((customer) => (
                    <tr key={customer.id} className="hover:bg-gray-50">
                      <td className="px-5 py-4 font-semibold text-gray-800">
                        {customer.name}
                      </td>

                      <td className="px-5 py-4 text-gray-600">
                        {customer.phone}
                      </td>

                      <td className="px-5 py-4 text-gray-600">
                        {customer.email || "—"}
                      </td>

                      <td className="max-w-xs truncate px-5 py-4 text-gray-600">
                        {customer.address || "—"}
                      </td>

                      <td className="px-5 py-4 text-right">
                        <div className="flex justify-end gap-2">
                          {canWrite && !showArchived && (
                            <button
                              type="button"
                              onClick={() => openEditModal(customer)}
                              className="inline-flex items-center gap-1 rounded-lg border border-blue-200 px-3 py-2 text-xs font-medium text-blue-600 hover:bg-blue-50"
                            >
                              <Pencil size={14} />
                              Edit
                            </button>
                          )}

                          {canArchive && !showArchived && (
                            <button
                              type="button"
                              onClick={() => handleArchive(customer)}
                              className="inline-flex items-center gap-1 rounded-lg border border-orange-200 px-3 py-2 text-xs font-medium text-orange-600 hover:bg-orange-50"
                            >
                              <Archive size={14} />
                              Archive
                            </button>
                          )}
                                                    {canArchive && showArchived && (
                            <button
                              type="button"
                              onClick={() => handleRestore(customer)}
                              className="inline-flex items-center gap-1 rounded-lg border border-green-200 px-3 py-2 text-xs font-medium text-green-600 hover:bg-green-50"
                            >
                              <RefreshCw size={14} />
                              Restore
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Mobile Cards */}
            <div className="divide-y divide-gray-100 md:hidden">
              {filteredCustomers.map((customer) => (
                <div key={customer.id} className="space-y-3 p-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h4 className="font-semibold text-gray-800">
                        {customer.name}
                      </h4>
                      <p className="mt-1 text-sm text-gray-500">
                        {customer.phone}
                      </p>
                    </div>

                    <div className="flex gap-2">
                      {canWrite && !showArchived && (
                        <button
                          type="button"
                          onClick={() => openEditModal(customer)}
                          className="rounded-lg border border-blue-200 p-2 text-blue-600"
                          aria-label={`Edit ${customer.name}`}
                        >
                          <Pencil size={16} />
                        </button>
                      )}
                      {canArchive && showArchived && (
                        <button
                          type="button"
                          onClick={() => handleRestore(customer)}
                          className="rounded-lg border border-green-200 p-2 text-green-600"
                          aria-label={`Restore ${customer.name}`}
                        >
                          <RefreshCw size={16} />
                        </button>
                      )}

                      {canArchive && !showArchived && (
                        <button
                          type="button"
                          onClick={() => handleArchive(customer)}
                          className="rounded-lg border border-orange-200 p-2 text-orange-600"
                          aria-label={`Archive ${customer.name}`}
                        >
                          <Archive size={16} />
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="space-y-2 text-sm text-gray-600">
                    {customer.email && (
                      <p className="flex items-center gap-2">
                        <Mail size={15} />
                        {customer.email}
                      </p>
                    )}

                    {customer.address && (
                      <p className="flex items-start gap-2">
                        <MapPin size={15} className="mt-0.5 shrink-0" />
                        {customer.address}
                      </p>
                    )}

                    <p className="flex items-center gap-2">
                      <Phone size={15} />
                      {customer.phone}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-xl rounded-xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-gray-200 px-5 py-4">
              <div>
                <h3 className="text-lg font-bold text-gray-800">
                  {editingCustomer ? "Edit Customer" : "Add Customer"}
                </h3>
                <p className="mt-1 text-xs text-gray-500">
                  Enter customer contact information.
                </p>
              </div>

              <button
                type="button"
                onClick={closeModal}
                disabled={submitting}
                className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
                aria-label="Close modal"
              >
                <X size={20} />
              </button>
            </div>

            <form onSubmit={handleSubmit}>
              <div className="space-y-4 p-5">
                {error && (
                  <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                    {error}
                  </div>
                )}

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Customer Name *
                  </label>
                  <input
                    type="text"
                    name="name"
                    value={form.name}
                    onChange={handleChange}
                    maxLength={150}
                    required
                    placeholder="Enter customer name"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Phone Number *
                  </label>
                  <input
                    type="tel"
                    name="phone"
                    value={form.phone}
                    onChange={handleChange}
                    maxLength={20}
                    required
                    placeholder="Enter phone number"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                  <p className="mt-1 text-xs text-gray-500">
                    Phone number must be unique within your pharmacy.
                  </p>
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Email
                  </label>
                  <input
                    type="email"
                    name="email"
                    value={form.email}
                    onChange={handleChange}
                    placeholder="customer@example.com"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Address
                  </label>
                  <textarea
                    name="address"
                    value={form.address}
                    onChange={handleChange}
                    rows={3}
                    placeholder="Enter customer address"
                    className="w-full resize-y rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 border-t border-gray-200 px-5 py-4">
                <button
                  type="button"
                  onClick={closeModal}
                  disabled={submitting}
                  className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={submitting}
                  className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
                >
                  {submitting
                    ? "Saving..."
                    : editingCustomer
                      ? "Update Customer"
                      : "Save Customer"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
