
import { useCallback, useEffect, useState } from "react";
import {
  RefreshCw,
  Users,
  UserPlus,
  Pencil,
  UserCheck,
  UserX,
  X,
  Mail,
  Phone,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const ROLE_LABELS = {
  manager: "Manager",
  pharmacist: "Pharmacist",
  cashier: "Cashier",
  inventory_manager: "Inventory Manager",
  accountant: "Accountant",
};

const ROLE_OPTIONS = Object.entries(ROLE_LABELS).map(
  ([value, label]) => ({ value, label })
);

const INITIAL_FORM = {
  username: "",
  email: "",
  first_name: "",
  last_name: "",
  phone: "",
  role: "pharmacist",
};

function formatDate(value) {
  if (!value) return "Never";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "N/A";

  return date.toLocaleString("en-BD", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function getStaffName(member) {
  return (
    [member.first_name, member.last_name]
      .filter(Boolean)
      .join(" ") || member.username
  );
}

export default function StaffManagement() {
  const { accessToken } = useAuth();

  const [staff, setStaff] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingStaff, setEditingStaff] = useState(null);

  const [formData, setFormData] = useState(INITIAL_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [actionLoading, setActionLoading] = useState(null);

  // ---------------------------------
  // LOAD STAFF
  // ---------------------------------

  const loadStaff = useCallback(
    async (isRefresh = false) => {
      if (!accessToken) {
        setError("Authentication required. Please log in again.");
        setLoading(false);
        setRefreshing(false);
        return;
      }

      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      try {
        const response = await apiRequest("/api/accounts/staff/", {
          token: accessToken,
        });

        const staffList = Array.isArray(response)
          ? response
          : response?.results ?? [];

        setStaff(staffList);
      } catch (err) {
        setError(err.message || "Failed to load staff members.");
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [accessToken]
  );

  useEffect(() => {
    loadStaff();
  }, [loadStaff]);

  // ---------------------------------
  // OPEN ADD STAFF FORM
  // ---------------------------------

  function openAddModal() {
    setEditingStaff(null);
    setFormData(INITIAL_FORM);
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  // ---------------------------------
  // OPEN EDIT STAFF FORM
  // ---------------------------------

  function openEditModal(member) {
    setEditingStaff(member);

    setFormData({
      username: member.username || "",
      email: member.email || "",
      first_name: member.first_name || "",
      last_name: member.last_name || "",
      phone: member.phone || "",
      role: member.role || "pharmacist",
    });

    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function closeModal() {
    if (submitting) return;

    setModalOpen(false);
    setEditingStaff(null);
    setFormData(INITIAL_FORM);
  }

  // ---------------------------------
  // FORM INPUT HANDLER
  // ---------------------------------

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  // ---------------------------------
  // CREATE / UPDATE STAFF
  // ---------------------------------

  async function handleSubmit(event) {
    event.preventDefault();

    if (!accessToken) {
      setError("Authentication required. Please log in again.");
      return;
    }

    setSubmitting(true);
    setError("");
    setSuccess("");

    try {
      if (editingStaff) {
        const updateData = {
          first_name: formData.first_name.trim(),
          last_name: formData.last_name.trim(),
          phone: formData.phone.trim(),
          role: formData.role,
        };

        await apiRequest(
          `/api/accounts/staff/${editingStaff.id}/`,
          {
            method: "PATCH",
            body: updateData,
            token: accessToken,
          }
        );

        setSuccess("Staff information updated successfully.");
      } else {
        const createData = {
          username: formData.username.trim(),
          email: formData.email.trim(),
          first_name: formData.first_name.trim(),
          last_name: formData.last_name.trim(),
          phone: formData.phone.trim(),
          role: formData.role,
        };

        await apiRequest("/api/accounts/staff/", {
          method: "POST",
          body: createData,
          token: accessToken,
        });

        setSuccess(
          "Staff account created successfully. A verification email has been requested."
        );
      }

      setModalOpen(false);
      setEditingStaff(null);
      setFormData(INITIAL_FORM);

      await loadStaff();
    } catch (err) {
      setError(err.message || "Unable to save staff information.");
    } finally {
      setSubmitting(false);
    }
  }


  // ---------------------------------
  // RESEND STAFF VERIFICATION EMAIL
  // ---------------------------------

  async function handleResendVerification(member) {
    const confirmed = window.confirm(
      `Resend verification email to ${member.email}?`
    );

    if (!confirmed) return;

    setActionLoading(member.id);
    setError("");
    setSuccess("");

    try {
      const response = await apiRequest(
        `/api/accounts/staff/${member.id}/resend-verification/`,
        {
          method: "POST",
          token: accessToken,
        }
      );

      setSuccess(
        response.message || "Verification email sent successfully."
      );

      await loadStaff();
    } catch (err) {
      setError(
        err.message || "Unable to resend verification email."
      );
    } finally {
      setActionLoading(null);
    }
  }


  // ---------------------------------
  // ACTIVATE / DEACTIVATE STAFF
  // ---------------------------------

  async function handleStatusChange(member) {
    const nextStatus = !member.is_active;

    const action = nextStatus ? "reactivate" : "deactivate";

    const confirmed = window.confirm(
      `Are you sure you want to ${action} ${getStaffName(member)}?`
    );

    if (!confirmed) return;

    setActionLoading(member.id);
    setError("");
    setSuccess("");

    try {
      const response = await apiRequest(
        `/api/accounts/staff/${member.id}/status/`,
        {
          method: "PATCH",
          body: {
            is_active: nextStatus,
          },
          token: accessToken,
        }
      );

      setSuccess(
        response.detail ||
          `Staff account ${action}d successfully.`
      );

      await loadStaff();
    } catch (err) {
      setError(err.message || `Unable to ${action} staff account.`);
    } finally {
      setActionLoading(null);
    }
  }

  // ---------------------------------
  // RENDER
  // ---------------------------------

  return (
    <section className="overflow-hidden rounded-xl bg-white shadow-sm">

      {/* HEADER */}

      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 p-5">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-50 p-3">
            <Users size={23} className="text-blue-600" />
          </div>

          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              Staff Management
            </h3>

            <p className="mt-1 text-sm text-gray-500">
              Manage your pharmacy staff members.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">

          <button
            type="button"
            onClick={() => loadStaff(true)}
            disabled={loading || refreshing}
            className="inline-flex items-center gap-2 rounded-lg border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw
              size={15}
              className={refreshing ? "animate-spin" : ""}
            />

            {refreshing ? "Refreshing..." : "Refresh"}
          </button>

          <button
            type="button"
            onClick={openAddModal}
            className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-700"
          >
            <UserPlus size={16} />
            Add Staff
          </button>

        </div>
      </div>

      <div className="p-5">

        {/* SUCCESS MESSAGE */}

        {success && (
          <div className="mb-4 flex items-start justify-between gap-3 rounded-lg border border-green-200 bg-green-50 p-3">
            <p className="text-sm text-green-700">
              {success}
            </p>

            <button
              type="button"
              onClick={() => setSuccess("")}
              className="text-green-700"
              aria-label="Dismiss success message"
            >
              <X size={17} />
            </button>
          </div>
        )}

        {/* ERROR MESSAGE */}

        {error && (
          <div className="mb-4 flex items-start justify-between gap-3 rounded-lg border border-red-200 bg-red-50 p-3">
            <p className="text-sm text-red-700">
              {error}
            </p>

            <button
              type="button"
              onClick={() => setError("")}
              className="text-red-700"
              aria-label="Dismiss error message"
            >
              <X size={17} />
            </button>
          </div>
        )}

        {/* LOADING */}

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="h-14 animate-pulse rounded-lg bg-gray-100"
              />
            ))}
          </div>
        ) : error && staff.length === 0 ? (
          <div className="py-8 text-center">
            <p className="text-sm text-gray-600">
              Unable to load staff members.
            </p>

            <button
              type="button"
              onClick={() => loadStaff()}
              className="mt-3 text-sm font-semibold text-blue-600 underline"
            >
              Try again
            </button>
          </div>
        ) : staff.length === 0 ? (
          <div className="py-10 text-center">
            <Users size={34} className="mx-auto text-gray-400" />

            <h4 className="mt-3 font-semibold text-gray-800">
              No Staff Members Yet
            </h4>

            <p className="mt-1 text-sm text-gray-500">
              Add your first staff member to get started.
            </p>

            <button
              type="button"
              onClick={openAddModal}
              className="mt-4 inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
            >
              <UserPlus size={16} />
              Add Staff
            </button>
          </div>
        ) : (
          <>
            {/* STAFF COUNT */}

            <p className="mb-4 text-sm text-gray-500">
              Total staff members:{" "}
              <span className="font-semibold text-gray-800">
                {staff.length}
              </span>
            </p>

            {/* STAFF TABLE */}

            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">

                <thead className="bg-gray-50 text-xs uppercase tracking-wider text-gray-500">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Staff</th>
                    <th className="px-4 py-3 font-semibold">Phone</th>
                    <th className="px-4 py-3 font-semibold">Role</th>
                    <th className="px-4 py-3 font-semibold">Account</th>
                    <th className="px-4 py-3 font-semibold">Email</th>
                    <th className="px-4 py-3 font-semibold">Joined</th>
                    <th className="px-4 py-3 font-semibold">Last Login</th>
                    <th className="px-4 py-3 font-semibold">Actions</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-gray-100">

                  {staff.map((member) => (
                    <tr
                      key={member.id}
                      className="transition-colors hover:bg-gray-50"
                    >

                      <td className="px-4 py-4">
                        <p className="font-semibold text-gray-800">
                          {getStaffName(member)}
                        </p>

                        <p className="mt-1 text-xs text-gray-500">
                          @{member.username}
                        </p>
                      </td>

                      <td className="whitespace-nowrap px-4 py-4 text-gray-600">
                        {member.phone || "N/A"}
                      </td>

                      <td className="whitespace-nowrap px-4 py-4">
                        <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
                          {ROLE_LABELS[member.role] || member.role}
                        </span>
                      </td>

                      <td className="whitespace-nowrap px-4 py-4">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-semibold ${
                            member.is_active
                              ? "bg-green-100 text-green-700"
                              : "bg-red-100 text-red-700"
                          }`}
                        >
                          {member.is_active ? "Active" : "Inactive"}
                        </span>
                      </td>

                      <td className="whitespace-nowrap px-4 py-4">
                        <span
                          className={`rounded-full px-3 py-1 text-xs font-medium ${
                            member.is_email_verified
                              ? "bg-green-50 text-green-700"
                              : "bg-yellow-50 text-yellow-700"
                          }`}
                        >
                          {member.is_email_verified
                            ? "Verified"
                            : "Unverified"}
                        </span>
                      </td>

                      <td className="whitespace-nowrap px-4 py-4 text-gray-600">
                        {formatDate(member.date_joined)}
                      </td>

                      <td className="whitespace-nowrap px-4 py-4 text-gray-600">
                        {formatDate(member.last_login)}
                      </td>

                      {/* ACTIONS */}

                      <td className="whitespace-nowrap px-4 py-4">
                        <div className="flex items-center gap-2">

                          <button
                            type="button"
                            onClick={() => openEditModal(member)}
                            title="Edit staff"
                            className="rounded-lg border border-gray-200 p-2 text-blue-600 transition hover:bg-blue-50"
                          >
                            <Pencil size={15} />
                          </button>

                          <button
                            type="button"
                            onClick={() => handleStatusChange(member)}
                            disabled={actionLoading === member.id}
                            title={
                              member.is_active
                                ? "Deactivate staff"
                                : "Reactivate staff"
                            }
                            className={`rounded-lg border p-2 transition disabled:opacity-50 ${
                              member.is_active
                                ? "border-red-200 text-red-600 hover:bg-red-50"
                                : "border-green-200 text-green-600 hover:bg-green-50"
                            }`}
                          >
                            {actionLoading === member.id ? (
                              <RefreshCw
                                size={15}
                                className="animate-spin"
                              />
                            ) : member.is_active ? (
                              <UserX size={15} />
                            ) : (
                              <UserCheck size={15} />
                            )}
                          </button>

                                                    {!member.is_email_verified && member.is_active && (
                            <button
                              type="button"
                              onClick={() => handleResendVerification(member)}
                              disabled={actionLoading === member.id}
                              title="Resend verification email"
                              className="rounded-lg border border-gray-200 p-2 text-amber-600 transition hover:bg-amber-50 disabled:opacity-50"
                            >
                              {actionLoading === member.id ? (
                                <RefreshCw
                                  size={15}
                                  className="animate-spin"
                                />
                              ) : (
                                <Mail size={15} />
                              )}
                            </button>
                          )}

                        </div>
                      </td>

                    </tr>
                  ))}

                </tbody>
              </table>
            </div>
          </>
        )}

      </div>

      {/* ADD / EDIT MODAL */}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">

          <div className="my-auto w-full max-w-xl rounded-2xl bg-white shadow-xl">

            {/* MODAL HEADER */}

            <div className="flex items-center justify-between border-b border-gray-200 p-5">

              <div>
                <h3 className="text-lg font-semibold text-gray-800">
                  {editingStaff ? "Edit Staff Member" : "Add New Staff"}
                </h3>

                <p className="mt-1 text-sm text-gray-500">
                  {editingStaff
                    ? "Update staff information and role."
                    : "Create a staff account for your pharmacy."}
                </p>
              </div>

              <button
                type="button"
                onClick={closeModal}
                disabled={submitting}
                className="rounded-lg p-2 text-gray-500 transition hover:bg-gray-100"
                aria-label="Close modal"
              >
                <X size={20} />
              </button>

            </div>

            {/* MODAL FORM */}

            <form onSubmit={handleSubmit}>

              <div className="grid grid-cols-1 gap-4 p-5 sm:grid-cols-2">

                {!editingStaff && (
                  <>
                    {/* USERNAME */}

                    <div className="sm:col-span-2">
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Username <span className="text-red-500">*</span>
                      </label>

                      <input
                        type="text"
                        name="username"
                        value={formData.username}
                        onChange={handleChange}
                        required
                        maxLength={150}
                        autoComplete="username"
                        placeholder="Enter a unique username"
                        className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                      />
                    </div>

                    {/* EMAIL */}

                    <div className="sm:col-span-2">
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Email Address <span className="text-red-500">*</span>
                      </label>

                      <div className="relative">
                        <Mail
                          size={17}
                          className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
                        />

                        <input
                          type="email"
                          name="email"
                          value={formData.email}
                          onChange={handleChange}
                          required
                          placeholder="staff@example.com"
                          autoComplete="email"
                          className="w-full rounded-lg border border-gray-300 py-2.5 pl-10 pr-3 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                        />
                      </div>

                      <p className="mt-1 text-xs text-gray-500">
                        A verification email will be sent to this address.
                      </p>
                    </div>
                  </>
                )}

                {/* FIRST NAME */}

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    First Name
                  </label>

                  <input
                    type="text"
                    name="first_name"
                    value={formData.first_name}
                    onChange={handleChange}
                    maxLength={150}
                    placeholder="First name"
                    autoComplete="given-name"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                  />
                </div>

                {/* LAST NAME */}

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Last Name
                  </label>

                  <input
                    type="text"
                    name="last_name"
                    value={formData.last_name}
                    onChange={handleChange}
                    maxLength={150}
                    placeholder="Last name"
                    autoComplete="family-name"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                  />
                </div>

                {/* PHONE */}

                <div className="sm:col-span-2">
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Phone Number
                  </label>

                  <div className="relative">
                    <Phone
                      size={17}
                      className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
                    />

                    <input
                      type="tel"
                      name="phone"
                      value={formData.phone}
                      onChange={handleChange}
                      maxLength={20}
                      placeholder="017XXXXXXXX"
                      autoComplete="tel"
                      className="w-full rounded-lg border border-gray-300 py-2.5 pl-10 pr-3 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                    />
                  </div>
                </div>

                {/* ROLE */}

                <div className="sm:col-span-2">
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Staff Role <span className="text-red-500">*</span>
                  </label>

                  <select
                    name="role"
                    value={formData.role}
                    onChange={handleChange}
                    required
                    className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2.5 text-sm outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-100"
                  >
                    {ROLE_OPTIONS.map((role) => (
                      <option key={role.value} value={role.value}>
                        {role.label}
                      </option>
                    ))}
                  </select>
                </div>

              </div>

              {/* MODAL FOOTER */}

              <div className="flex flex-wrap justify-end gap-3 border-t border-gray-200 p-5">

                <button
                  type="button"
                  onClick={closeModal}
                  disabled={submitting}
                  className="rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-700 transition hover:bg-gray-50 disabled:opacity-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={submitting}
                  className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {submitting && (
                    <RefreshCw size={15} className="animate-spin" />
                  )}

                  {submitting
                    ? "Saving..."
                    : editingStaff
                      ? "Update Staff"
                      : "Create Staff"}
                </button>

              </div>

            </form>

          </div>
        </div>
      )}

    </section>
  );
}
