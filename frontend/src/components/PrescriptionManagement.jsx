
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Plus,
  RefreshCw,
  Search,
  X,
  Pencil,
  FileText,
  Eye,
  Trash2,
  Image as ImageIcon,
  Pill,
  CalendarDays,
} from "lucide-react";

import { apiRequest, API_BASE_URL } from "../api";
import { useAuth } from "../context/useAuth";

const ALLOWED_ROLES = [
  "pharmacy_owner",
  "manager",
  "pharmacist",
];

const INITIAL_ITEM = {
  medicine_name: "",
  dosage: "",
  duration: "",
  quantity: 1,
  instructions: "",
};

const INITIAL_FORM = {
  customer: "",
  doctor_name: "",
  prescription_date: "",
  notes: "",
  items: [{ ...INITIAL_ITEM }],
  prescription_image: null,
  change_reason: "",
};

const getList = (response) =>
  Array.isArray(response) ? response : response?.results ?? [];

const getImageUrl = (image) => {
  if (!image) return "";

  if (image.startsWith("http://") || image.startsWith("https://")) {
    return image;
  }

  return `${API_BASE_URL}${image.startsWith("/") ? "" : "/"}${image}`;
};

const getLocalDate = () => {
  const now = new Date();
  const offset = now.getTimezoneOffset();
  return new Date(now.getTime() - offset * 60000)
    .toISOString()
    .slice(0, 10);
};

export default function PrescriptionManagement() {
  const { user, accessToken } = useAuth();

  const canAccess = ALLOWED_ROLES.includes(user?.role);

  const [prescriptions, setPrescriptions] = useState([]);
  const [customers, setCustomers] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [detailsOpen, setDetailsOpen] = useState(false);

  const [editingPrescription, setEditingPrescription] = useState(null);
  const [selectedPrescription, setSelectedPrescription] = useState(null);

  const [form, setForm] = useState({ ...INITIAL_FORM });

  const loadData = useCallback(async (isRefresh = false) => {
    if (!accessToken || !canAccess) return;

    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }

    setError("");

    try {
      const [prescriptionResponse, customerResponse] = await Promise.all([
        apiRequest("/api/prescriptions/", {
          token: accessToken,
        }),
        apiRequest("/api/customers/", {
          token: accessToken,
        }),
      ]);

      setPrescriptions(getList(prescriptionResponse));
      setCustomers(getList(customerResponse));
    } catch (err) {
      setError(err.message || "Failed to load prescription data.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [accessToken, canAccess]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const customerMap = useMemo(
    () => new Map(customers.map((customer) => [
      String(customer.id),
      customer,
    ])),
    [customers]
  );

  const filteredPrescriptions = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) return prescriptions;

    return prescriptions.filter((prescription) => {
      const customer = customerMap.get(String(prescription.customer));

      const searchableValues = [
        customer?.name,
        customer?.phone,
        prescription.doctor_name,
        prescription.prescription_date,
        prescription.notes,
        ...(prescription.items || []).map((item) => item.medicine_name),
      ];

      return searchableValues
        .filter(Boolean)
        .some((value) =>
          String(value).toLowerCase().includes(query)
        );
    });
  }, [prescriptions, customerMap, search]);

  const openAddModal = () => {
    setEditingPrescription(null);
    setForm({
      ...INITIAL_FORM,
      prescription_date: getLocalDate(),
      items: [{ ...INITIAL_ITEM }],
    });
    setError("");
    setSuccess("");
    setModalOpen(true);
  };

  const openEditModal = (prescription) => {
    setEditingPrescription(prescription);

    setForm({
      customer: String(prescription.customer),
      doctor_name: prescription.doctor_name || "",
      prescription_date: prescription.prescription_date || "",
      notes: prescription.notes || "",
      items: (prescription.items || []).map((item) => ({
        medicine_name: item.medicine_name || "",
        dosage: item.dosage || "",
        duration: item.duration || "",
        quantity: item.quantity || 1,
        instructions: item.instructions || "",
      })),
      prescription_image: null,
      change_reason: "",
    });

    setError("");
    setSuccess("");
    setModalOpen(true);
  };

  const closeModal = () => {
    if (submitting) return;

    setModalOpen(false);
    setEditingPrescription(null);
    setForm({ ...INITIAL_FORM });
    setError("");
  };

  const handleFieldChange = (event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value,
    }));
  };

  const handleItemChange = (index, event) => {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      items: previous.items.map((item, itemIndex) =>
        itemIndex === index
          ? { ...item, [name]: value }
          : item
      ),
    }));
  };

  const addItem = () => {
    setForm((previous) => ({
      ...previous,
      items: [...previous.items, { ...INITIAL_ITEM }],
    }));
  };

  const removeItem = (index) => {
    setForm((previous) => {
      if (previous.items.length <= 1) return previous;

      return {
        ...previous,
        items: previous.items.filter((_, itemIndex) =>
          itemIndex !== index
        ),
      };
    });
  };

  const handleImageChange = (event) => {
    const file = event.target.files?.[0] || null;

    if (!file) return;

    const allowedTypes = [
      "image/jpeg",
      "image/png",
      "image/webp",
    ];

    if (!allowedTypes.includes(file.type)) {
      setError("Only JPEG, PNG and WEBP images are allowed.");
      event.target.value = "";
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Prescription image cannot exceed 5 MB.");
      event.target.value = "";
      return;
    }

    setError("");

    setForm((previous) => ({
      ...previous,
      prescription_image: file,
    }));
  };

  const validateForm = () => {
    if (!form.customer) {
      return "Please select a customer.";
    }

    if (!form.doctor_name.trim()) {
      return "Doctor name is required.";
    }

    if (!form.prescription_date) {
      return "Prescription date is required.";
    }

    if (form.prescription_date > getLocalDate()) {
      return "Prescription date cannot be in the future.";
    }

    if (!form.items.length) {
      return "At least one medicine item is required.";
    }

    for (let index = 0; index < form.items.length; index += 1) {
      const item = form.items[index];

      if (!item.medicine_name.trim()) {
        return `Medicine name is required for item ${index + 1}.`;
      }

      if (!item.dosage.trim()) {
        return `Dosage is required for item ${index + 1}.`;
      }

      if (
        !Number.isInteger(Number(item.quantity)) ||
        Number(item.quantity) <= 0
      ) {
        return `Quantity must be a positive whole number for item ${index + 1}.`;
      }
    }

    if (editingPrescription && !form.change_reason.trim()) {
      return "Please provide a reason for this prescription update.";
    }

    return "";
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    if (!canAccess || submitting) return;

    const validationError = validateForm();

    if (validationError) {
      setError(validationError);
      return;
    }

    setSubmitting(true);
    setError("");
    setSuccess("");

    const items = form.items.map((item) => ({
      medicine_name: item.medicine_name.trim(),
      dosage: item.dosage.trim(),
      duration: item.duration.trim(),
      quantity: Number(item.quantity),
      instructions: item.instructions.trim(),
    }));

    try {
      if (editingPrescription) {
        const payload = {
          customer: Number(form.customer),
          doctor_name: form.doctor_name.trim(),
          prescription_date: form.prescription_date,
          notes: form.notes.trim(),
          items,
          change_reason: form.change_reason.trim(),
        };

        await apiRequest(
          `/api/prescriptions/${editingPrescription.id}/`,
          {
            method: "PATCH",
            body: payload,
            token: accessToken,
          }
        );

        setSuccess("Prescription updated successfully. Revision history saved.");
      } else {
        const payload = new FormData();

        payload.append("customer", form.customer);
        payload.append("doctor_name", form.doctor_name.trim());
        payload.append("prescription_date", form.prescription_date);
        payload.append("notes", form.notes.trim());
        payload.append("items", JSON.stringify(items));

        if (form.prescription_image) {
          payload.append(
            "prescription_image",
            form.prescription_image
          );
        }

        await apiRequest("/api/prescriptions/", {
          method: "POST",
          body: payload,
          token: accessToken,
        });

        setSuccess("Prescription created successfully.");
      }

      setModalOpen(false);
      setEditingPrescription(null);
      setForm({ ...INITIAL_FORM });

      await loadData(true);
    } catch (err) {
      setError(err.message || "Failed to save prescription.");
    } finally {
      setSubmitting(false);
    }
  };

  const openDetails = (prescription) => {
    setSelectedPrescription(prescription);
    setDetailsOpen(true);
  };

  if (!canAccess) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-5 text-sm text-red-700">
        You do not have permission to access Prescription Management.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <FileText className="text-blue-600" size={25} />
            <h2 className="text-xl font-bold text-gray-800">
              Prescription Management
            </h2>
          </div>
          <p className="mt-1 text-sm text-gray-500">
            Manage customer prescriptions and medicine instructions.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => loadData(true)}
            disabled={refreshing}
            className="inline-flex items-center gap-2 rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={refreshing ? "animate-spin" : ""}
            />
            Refresh
          </button>

          <button
            type="button"
            onClick={openAddModal}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-blue-700"
          >
            <Plus size={17} />
            Add Prescription
          </button>
        </div>
      </div>

      {/* Messages */}
      {error && !modalOpen && (
        <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          {error}
        </div>
      )}

      {success && (
        <div className="rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-700">
          {success}
        </div>
      )}

      {/* Summary */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
          <p className="text-sm text-gray-500">Total Prescriptions</p>
          <p className="mt-2 text-2xl font-bold text-gray-800">
            {prescriptions.length}
          </p>
        </div>

        <div className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
          <p className="text-sm text-gray-500">Total Medicine Entries</p>
          <p className="mt-2 text-2xl font-bold text-gray-800">
            {prescriptions.reduce(
              (total, prescription) =>
                total + (prescription.items?.length || 0),
              0
            )}
          </p>
        </div>

        <div className="rounded-xl border border-gray-200 bg-white p-4 shadow-sm">
          <p className="text-sm text-gray-500">Customers</p>
          <p className="mt-2 text-2xl font-bold text-gray-800">
            {customers.length}
          </p>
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
          placeholder="Search customer, doctor or medicine..."
          className="w-full rounded-lg border border-gray-300 py-3 pl-10 pr-4 text-sm outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-100"
        />
      </div>

      {/* Prescription List */}
      <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
        {loading ? (
          <div className="p-10 text-center text-sm text-gray-500">
            Loading prescriptions...
          </div>
        ) : filteredPrescriptions.length === 0 ? (
          <div className="p-10 text-center">
            <FileText className="mx-auto text-gray-300" size={38} />
            <p className="mt-3 font-medium text-gray-700">
              No prescriptions found.
            </p>
            <p className="mt-1 text-sm text-gray-500">
              Add a prescription or try another search.
            </p>
          </div>
        ) : (
          <>
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full text-left text-sm">
                <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                  <tr>
                    <th className="px-5 py-4">Customer</th>
                    <th className="px-5 py-4">Doctor</th>
                    <th className="px-5 py-4">Prescription Date</th>
                    <th className="px-5 py-4">Medicines</th>
                    <th className="px-5 py-4 text-right">Actions</th>
                  </tr>
                </thead>

                <tbody className="divide-y divide-gray-100">
                  {filteredPrescriptions.map((prescription) => {
                    const customer = customerMap.get(
                      String(prescription.customer)
                    );

                    return (
                      <tr key={prescription.id} className="hover:bg-gray-50">
                        <td className="px-5 py-4">
                          <p className="font-semibold text-gray-800">
                            {customer?.name || "Unknown customer"}
                          </p>
                          <p className="mt-1 text-xs text-gray-500">
                            {customer?.phone || ""}
                          </p>
                        </td>

                        <td className="px-5 py-4 text-gray-700">
                          {prescription.doctor_name}
                        </td>

                        <td className="px-5 py-4 text-gray-600">
                          {prescription.prescription_date}
                        </td>

                        <td className="px-5 py-4">
                          <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
                            {prescription.items?.length || 0} items
                          </span>
                        </td>

                        <td className="px-5 py-4">
                          <div className="flex justify-end gap-2">
                            <button
                              type="button"
                              onClick={() => openDetails(prescription)}
                              title="View details"
                              className="rounded-lg border border-gray-200 p-2 text-gray-600 hover:bg-gray-100"
                            >
                              <Eye size={16} />
                            </button>

                            <button
                              type="button"
                              onClick={() => openEditModal(prescription)}
                              title="Edit prescription"
                              className="rounded-lg border border-blue-200 p-2 text-blue-600 hover:bg-blue-50"
                            >
                              <Pencil size={16} />
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {/* Mobile Cards */}
            <div className="divide-y divide-gray-100 md:hidden">
              {filteredPrescriptions.map((prescription) => {
                const customer = customerMap.get(
                  String(prescription.customer)
                );

                return (
                  <div key={prescription.id} className="space-y-3 p-4">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <h4 className="font-semibold text-gray-800">
                          {customer?.name || "Unknown customer"}
                        </h4>
                        <p className="mt-1 text-sm text-gray-500">
                          {customer?.phone || ""}
                        </p>
                      </div>

                      <span className="rounded-full bg-blue-50 px-3 py-1 text-xs text-blue-700">
                        {prescription.items?.length || 0} items
                      </span>
                    </div>

                    <div className="space-y-1 text-sm text-gray-600">
                      <p>Doctor: {prescription.doctor_name}</p>
                      <p>Date: {prescription.prescription_date}</p>
                    </div>

                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => openDetails(prescription)}
                        className="inline-flex items-center gap-2 rounded-lg border border-gray-300 px-3 py-2 text-sm text-gray-700"
                      >
                        <Eye size={15} />
                        View
                      </button>

                      <button
                        type="button"
                        onClick={() => openEditModal(prescription)}
                        className="inline-flex items-center gap-2 rounded-lg border border-blue-200 px-3 py-2 text-sm text-blue-600"
                      >
                        <Pencil size={15} />
                        Edit
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </>
        )}
      </div>

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-3xl rounded-xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-gray-200 px-5 py-4">
              <div>
                <h3 className="text-lg font-bold text-gray-800">
                  {editingPrescription
                    ? "Edit Prescription"
                    : "Add Prescription"}
                </h3>
                <p className="mt-1 text-xs text-gray-500">
                  Enter prescription details and medicine instructions.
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
              <div className="max-h-[70vh] space-y-5 overflow-y-auto p-5">
                {error && (
                  <div className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                    {error}
                  </div>
                )}

                {/* Basic Information */}
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Customer *
                    </label>
                    <select
                      name="customer"
                      value={form.customer}
                      onChange={handleFieldChange}
                      required
                      className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                    >
                      <option value="">Select customer</option>
                      {customers.map((customer) => (
                        <option
                          key={customer.id}
                          value={customer.id}
                        >
                          {customer.name} ({customer.phone})
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Doctor Name *
                    </label>
                    <input
                      type="text"
                      name="doctor_name"
                      value={form.doctor_name}
                      onChange={handleFieldChange}
                      maxLength={150}
                      required
                      placeholder="Enter doctor name"
                      className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                    />
                  </div>

                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Prescription Date *
                    </label>
                    <input
                      type="date"
                      name="prescription_date"
                      value={form.prescription_date}
                      onChange={handleFieldChange}
                      max={getLocalDate()}
                      required
                      className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                    />
                  </div>

                  {!editingPrescription && (
                    <div>
                      <label className="mb-1 block text-sm font-medium text-gray-700">
                        Prescription Image
                      </label>
                      <input
                        type="file"
                        accept="image/jpeg,image/png,image/webp"
                        onChange={handleImageChange}
                        className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm"
                      />
                      <p className="mt-1 text-xs text-gray-500">
                        JPEG, PNG or WEBP. Maximum 5 MB.
                      </p>
                      {form.prescription_image && (
                        <p className="mt-1 text-xs text-green-700">
                          {form.prescription_image.name}
                        </p>
                      )}
                    </div>
                  )}
                </div>

                {/* Medicine Items */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h4 className="flex items-center gap-2 font-semibold text-gray-800">
                      <Pill size={18} />
                      Medicine Items
                    </h4>

                    <button
                      type="button"
                      onClick={addItem}
                      className="inline-flex items-center gap-1 rounded-lg border border-blue-200 px-3 py-2 text-sm font-medium text-blue-600 hover:bg-blue-50"
                    >
                      <Plus size={15} />
                      Add Medicine
                    </button>
                  </div>

                  {form.items.map((item, index) => (
                    <div
                      key={index}
                      className="space-y-3 rounded-lg border border-gray-200 bg-gray-50 p-4"
                    >
                      <div className="flex items-center justify-between">
                        <p className="text-sm font-semibold text-gray-700">
                          Medicine {index + 1}
                        </p>

                        <button
                          type="button"
                          onClick={() => removeItem(index)}
                          disabled={form.items.length <= 1}
                          title="Remove medicine"
                          className="rounded-lg p-2 text-red-500 hover:bg-red-50 disabled:cursor-not-allowed disabled:opacity-30"
                        >
                          <X size={17} />
                        </button>
                      </div>

                      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                        <div>
                          <label className="mb-1 block text-xs font-medium text-gray-600">
                            Medicine Name *
                          </label>
                          <input
                            type="text"
                            name="medicine_name"
                            value={item.medicine_name}
                            onChange={(event) =>
                              handleItemChange(index, event)
                            }
                            maxLength={200}
                            required
                            placeholder="e.g. Napa 500mg"
                            className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm"
                          />
                        </div>

                        <div>
                          <label className="mb-1 block text-xs font-medium text-gray-600">
                            Dosage *
                          </label>
                          <input
                            type="text"
                            name="dosage"
                            value={item.dosage}
                            onChange={(event) =>
                              handleItemChange(index, event)
                            }
                            maxLength={100}
                            required
                            placeholder="e.g. 1+0+1"
                            className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm"
                          />
                        </div>

                        <div>
                          <label className="mb-1 block text-xs font-medium text-gray-600">
                            Duration
                          </label>
                          <input
                            type="text"
                            name="duration"
                            value={item.duration}
                            onChange={(event) =>
                              handleItemChange(index, event)
                            }
                            placeholder="e.g. 7 days"
                            className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm"
                          />
                        </div>

                        <div>
                          <label className="mb-1 block text-xs font-medium text-gray-600">
                            Quantity *
                          </label>
                          <input
                            type="number"
                            name="quantity"
                            min="1"
                            step="1"
                            value={item.quantity}
                            onChange={(event) =>
                              handleItemChange(index, event)
                            }
                            required
                            className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm"
                          />
                        </div>
                      </div>

                      <div>
                        <label className="mb-1 block text-xs font-medium text-gray-600">
                          Instructions
                        </label>
                        <textarea
                          name="instructions"
                          value={item.instructions}
                          onChange={(event) =>
                            handleItemChange(index, event)
                          }
                          rows={2}
                          placeholder="e.g. Take after meals"
                          className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm"
                        />
                      </div>
                    </div>
                  ))}
                </div>

                {/* Notes */}
                <div>
                  <label className="mb-1 block text-sm font-medium text-gray-700">
                    Prescription Notes
                  </label>
                  <textarea
                    name="notes"
                    value={form.notes}
                    onChange={handleFieldChange}
                    rows={3}
                    placeholder="Additional notes..."
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  />
                </div>

                {editingPrescription && (
                  <div>
                    <label className="mb-1 block text-sm font-medium text-gray-700">
                      Reason for Update *
                    </label>
                    <textarea
                      name="change_reason"
                      value={form.change_reason}
                      onChange={handleFieldChange}
                      rows={2}
                      required
                      placeholder="Explain why this prescription is being updated..."
                      className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                    />
                    <p className="mt-1 text-xs text-gray-500">
                      This reason will be saved with the prescription revision.
                    </p>
                  </div>
                )}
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
                    : editingPrescription
                      ? "Update Prescription"
                      : "Save Prescription"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Details Modal */}
      {detailsOpen && selectedPrescription && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-2xl rounded-xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-gray-200 px-5 py-4">
              <div>
                <h3 className="text-lg font-bold text-gray-800">
                  Prescription Details
                </h3>
                <p className="mt-1 text-xs text-gray-500">
                  Prescription #{selectedPrescription.id}
                </p>
              </div>

              <button
                type="button"
                onClick={() => setDetailsOpen(false)}
                className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
                aria-label="Close details"
              >
                <X size={20} />
              </button>
            </div>

            <div className="max-h-[70vh] space-y-5 overflow-y-auto p-5">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <p className="text-xs text-gray-500">Customer</p>
                  <p className="mt-1 font-semibold text-gray-800">
                    {customerMap.get(
                      String(selectedPrescription.customer)
                    )?.name || "Unknown customer"}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Doctor</p>
                  <p className="mt-1 font-semibold text-gray-800">
                    {selectedPrescription.doctor_name}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Prescription Date</p>
                  <p className="mt-1 flex items-center gap-2 text-gray-800">
                    <CalendarDays size={15} />
                    {selectedPrescription.prescription_date}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Created At</p>
                  <p className="mt-1 text-gray-800">
                    {selectedPrescription.created_at
                      ? new Date(selectedPrescription.created_at).toLocaleString()
                      : "—"}
                  </p>
                </div>
              </div>

              <div>
                <h4 className="mb-3 font-semibold text-gray-800">
                  Prescribed Medicines
                </h4>

                <div className="space-y-3">
                  {(selectedPrescription.items || []).map((item) => (
                    <div
                      key={item.id}
                      className="rounded-lg border border-gray-200 p-4"
                    >
                      <p className="font-semibold text-gray-800">
                        {item.medicine_name}
                      </p>

                      <div className="mt-2 grid grid-cols-2 gap-2 text-sm text-gray-600">
                        <p>Dosage: {item.dosage}</p>
                        <p>Duration: {item.duration || "—"}</p>
                        <p>Quantity: {item.quantity}</p>
                      </div>

                      {item.instructions && (
                        <p className="mt-2 text-sm text-gray-600">
                          Instructions: {item.instructions}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {selectedPrescription.notes && (
                <div>
                  <h4 className="mb-1 font-semibold text-gray-800">Notes</h4>
                  <p className="whitespace-pre-wrap text-sm text-gray-600">
                    {selectedPrescription.notes}
                  </p>
                </div>
              )}

              {selectedPrescription.prescription_image && (
                <div>
                  <h4 className="mb-2 flex items-center gap-2 font-semibold text-gray-800">
                    <ImageIcon size={17} />
                    Original Prescription Image
                  </h4>

                  <a
                    href={getImageUrl(selectedPrescription.prescription_image)}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-2 text-sm text-blue-600 underline"
                  >
                    View uploaded image
                  </a>

                  <img
                    src={getImageUrl(selectedPrescription.prescription_image)}
                    alt="Uploaded prescription"
                    className="mt-3 max-h-80 max-w-full rounded-lg border border-gray-200 object-contain"
                  />
                </div>
              )}
            </div>

            <div className="flex justify-end border-t border-gray-200 px-5 py-4">
              <button
                type="button"
                onClick={() => setDetailsOpen(false)}
                className="rounded-lg border border-gray-300 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
