
import { useCallback, useEffect, useState } from "react";
import {
  Package,
  Plus,
  RefreshCw,
  X,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";
import { canPerform } from "../config/dashboardConfig";

const INITIAL_FORM = {
  medicine: "",
  batch_number: "",
  manufacturing_date: "",
  expiry_date: "",
  quantity: "0",
  purchase_price: "",
  selling_price: "",
};

export default function MedicineBatchManagement() {
  const { user, accessToken } = useAuth();

  const canWrite = canPerform(user?.role, "medicines", "write");

  const [medicines, setMedicines] = useState([]);
  const [batches, setBatches] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [formData, setFormData] = useState(INITIAL_FORM);

  // LOAD MEDICINES AND BATCHES
  const loadData = useCallback(async (isRefresh = false) => {
    if (!accessToken) {
      setError("Authentication required. Please log in again.");
      setLoading(false);
      return;
    }

    if (isRefresh) setRefreshing(true);
    else setLoading(true);

    setError("");

    try {
      const [medicineResponse, batchResponse] = await Promise.all([
        apiRequest("/api/medicines/", { token: accessToken }),
        apiRequest("/api/medicine-batches/", { token: accessToken }),
      ]);

      const medicineList = Array.isArray(medicineResponse)
        ? medicineResponse
        : medicineResponse?.results ?? [];

      const batchList = Array.isArray(batchResponse)
        ? batchResponse
        : batchResponse?.results ?? [];

      setMedicines(medicineList);
      setBatches(batchList);
    } catch (err) {
      setError(err.message || "Failed to load medicine batches.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function openModal() {
    setFormData(INITIAL_FORM);
    setError("");
    setSuccess("");
    setModalOpen(true);
  }

  function closeModal() {
    if (submitting) return;
    setModalOpen(false);
    setFormData(INITIAL_FORM);
  }

  // CREATE BATCH
  async function handleSubmit(event) {
    event.preventDefault();

    if (!accessToken || !canWrite) {
      setError("You do not have permission to create batches.");
      return;
    }

    if (
      !formData.manufacturing_date ||
      !formData.expiry_date ||
      formData.expiry_date <= formData.manufacturing_date
    ) {
      setError("Expiry date must be later than manufacturing date.");
      return;
    }

    if (Number(formData.selling_price) < Number(formData.purchase_price)) {
      setError("Selling price cannot be lower than purchase price.");
      return;
    }

    setSubmitting(true);
    setError("");
    setSuccess("");

    const payload = {
      medicine: Number(formData.medicine),
      batch_number: formData.batch_number.trim(),
      manufacturing_date: formData.manufacturing_date,
      expiry_date: formData.expiry_date,
      quantity: Number(formData.quantity),
      purchase_price: formData.purchase_price,
      selling_price: formData.selling_price,
    };

    try {
      await apiRequest("/api/medicine-batches/", {
        method: "POST",
        body: payload,
        token: accessToken,
      });

      setSuccess("Medicine batch added successfully.");
      setModalOpen(false);
      setFormData(INITIAL_FORM);

      await loadData();
    } catch (err) {
      setError(err.message || "Unable to create medicine batch.");
    } finally {
      setSubmitting(false);
    }
  }

  function getMedicineName(batch) {
    const medicineId =
      typeof batch.medicine === "object"
        ? batch.medicine?.id
        : batch.medicine;

    const medicine = medicines.find(
      (item) => item.id === medicineId
    );

    return medicine?.name || "Unknown Medicine";
  }

  return (
    <section className="overflow-hidden rounded-xl bg-white shadow-sm">
      {/* HEADER */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 p-5">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-emerald-50 p-3">
            <Package size={23} className="text-emerald-600" />
          </div>

          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              Medicine Batch Management
            </h3>
            <p className="mt-1 text-sm text-gray-500">
              Manage batch details, stock quantities and expiry dates.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => loadData(true)}
            disabled={loading || refreshing}
            className="inline-flex items-center gap-2 rounded-lg border border-gray-200 px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 disabled:opacity-50"
          >
            <RefreshCw
              size={15}
              className={refreshing ? "animate-spin" : ""}
            />
            Refresh
          </button>

          {canWrite && (
            <button
              type="button"
              onClick={openModal}
              disabled={medicines.length === 0}
              className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
            >
              <Plus size={16} />
              Add Batch
            </button>
          )}
        </div>
      </div>

      <div className="p-5">
        {success && (
          <div className="mb-4 flex items-center justify-between rounded-lg border border-green-200 bg-green-50 p-3">
            <p className="text-sm text-green-700">{success}</p>
            <button
              type="button"
              onClick={() => setSuccess("")}
              aria-label="Dismiss success message"
              className="text-green-700"
            >
              <X size={17} />
            </button>
          </div>
        )}

        {error && (
          <div className="mb-4 flex items-center justify-between rounded-lg border border-red-200 bg-red-50 p-3">
            <p className="text-sm text-red-700">{error}</p>
            <button
              type="button"
              onClick={() => setError("")}
              aria-label="Dismiss error message"
              className="text-red-700"
            >
              <X size={17} />
            </button>
          </div>
        )}

        <p className="mb-4 text-sm text-gray-500">
          Total batches:{" "}
          <span className="font-semibold text-gray-800">
            {batches.length}
          </span>
        </p>

        {canWrite && medicines.length === 0 && !loading && (
          <p className="mb-4 rounded-lg bg-amber-50 p-3 text-sm text-amber-700">
            Add a medicine record before creating a batch.
          </p>
        )}

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="h-14 animate-pulse rounded-lg bg-gray-100"
              />
            ))}
          </div>
        ) : batches.length === 0 ? (
          <div className="py-10 text-center">
            <Package size={35} className="mx-auto text-gray-400" />
            <h4 className="mt-3 font-semibold text-gray-800">
              No Batches Found
            </h4>
            <p className="mt-1 text-sm text-gray-500">
              Create your first medicine batch to add stock.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-4 py-3">Medicine</th>
                  <th className="px-4 py-3">Batch Number</th>
                  <th className="px-4 py-3">MFG Date</th>
                  <th className="px-4 py-3">Expiry Date</th>
                  <th className="px-4 py-3">Quantity</th>
                  <th className="px-4 py-3">Purchase Price</th>
                  <th className="px-4 py-3">Selling Price</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {batches.map((batch) => (
                  <tr key={batch.id} className="hover:bg-gray-50">
                    <td className="px-4 py-4 font-semibold text-gray-800">
                      {getMedicineName(batch)}
                    </td>
                    <td className="px-4 py-4 text-gray-600">
                      {batch.batch_number}
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 text-gray-600">
                      {batch.manufacturing_date}
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 text-gray-600">
                      {batch.expiry_date}
                    </td>
                    <td className="px-4 py-4 text-gray-700">
                      {batch.quantity}
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 text-gray-700">
                      ৳{Number(batch.purchase_price).toFixed(2)}
                    </td>
                    <td className="whitespace-nowrap px-4 py-4 text-gray-700">
                      ৳{Number(batch.selling_price).toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ADD BATCH MODAL */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-2xl rounded-2xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-gray-200 p-5">
              <div>
                <h3 className="text-lg font-semibold text-gray-800">
                  Add New Medicine Batch
                </h3>
                <p className="mt-1 text-sm text-gray-500">
                  Enter batch and stock information.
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
              <div className="grid grid-cols-1 gap-4 p-5 sm:grid-cols-2">
                <div className="sm:col-span-2">
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Select Medicine *
                  </label>
                  <select
                    name="medicine"
                    value={formData.medicine}
                    onChange={handleChange}
                    required
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  >
                    <option value="">Choose a medicine</option>
                    {medicines.map((medicine) => (
                      <option key={medicine.id} value={medicine.id}>
                        {medicine.name} - {medicine.brand_name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Batch Number *
                  </label>
                  <input
                    type="text"
                    name="batch_number"
                    value={formData.batch_number}
                    onChange={handleChange}
                    maxLength={100}
                    required
                    placeholder="e.g. NAPA-2026-001"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Quantity *
                  </label>
                  <input
                    type="number"
                    name="quantity"
                    value={formData.quantity}
                    onChange={handleChange}
                    min="0"
                    step="1"
                    required
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Manufacturing Date *
                  </label>
                  <input
                    type="date"
                    name="manufacturing_date"
                    value={formData.manufacturing_date}
                    onChange={handleChange}
                    required
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Expiry Date *
                  </label>
                  <input
                    type="date"
                    name="expiry_date"
                    value={formData.expiry_date}
                    onChange={handleChange}
                    min={
                      formData.manufacturing_date
                        ? formData.manufacturing_date
                        : undefined
                    }
                    required
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Purchase Price (৳) *
                  </label>
                  <input
                    type="number"
                    name="purchase_price"
                    value={formData.purchase_price}
                    onChange={handleChange}
                    min="0"
                    step="0.01"
                    required
                    placeholder="0.00"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  />
                </div>

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Selling Price (৳) *
                  </label>
                  <input
                    type="number"
                    name="selling_price"
                    value={formData.selling_price}
                    onChange={handleChange}
                    min="0"
                    step="0.01"
                    required
                    placeholder="0.00"
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  />
                </div>
              </div>

              <div className="flex justify-end gap-3 border-t border-gray-200 p-5">
                <button
                  type="button"
                  onClick={closeModal}
                  disabled={submitting}
                  className="rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  disabled={submitting}
                  className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-700 disabled:opacity-60"
                >
                  {submitting && (
                    <RefreshCw size={15} className="animate-spin" />
                  )}
                  {submitting ? "Saving..." : "Save Batch"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
