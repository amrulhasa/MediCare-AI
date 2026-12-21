
import { useCallback, useEffect, useState } from "react";
import {
  Pill,
  Plus,
  RefreshCw,
  Search,
  X,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";
import { canPerform } from "../config/dashboardConfig";

const INITIAL_FORM = {
  name: "",
  generic_name: "",
  brand_name: "",
  category: "",
  unit_price: "",
  reorder_level: "10",
  description: "",
};

export default function MedicineManagement() {
  const { user, accessToken } = useAuth();

  const canWrite = canPerform(user?.role, "medicines", "write");

  const [medicines, setMedicines] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [searchTerm, setSearchTerm] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [formData, setFormData] = useState(INITIAL_FORM);

  // ---------------------------------
  // LOAD MEDICINES
  // ---------------------------------

  const loadMedicines = useCallback(
    async (isRefresh = false) => {
      if (!accessToken) {
        setError("Authentication required. Please log in again.");
        setLoading(false);
        return;
      }

      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      setError("");

      try {
        const response = await apiRequest(
          "/api/medicines/",
          { token: accessToken }
        );

        const medicineList = Array.isArray(response)
          ? response
          : response?.results ?? [];

        setMedicines(medicineList);
      } catch (err) {
        setError(err.message || "Failed to load medicines.");
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [accessToken]
  );

  useEffect(() => {
    loadMedicines();
  }, [loadMedicines]);

  // ---------------------------------
  // FORM HANDLERS
  // ---------------------------------

  function handleChange(event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function openAddModal() {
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

  // ---------------------------------
  // CREATE MEDICINE
  // ---------------------------------

  async function handleSubmit(event) {
    event.preventDefault();

    if (!accessToken || !canWrite) {
      setError("You do not have permission to add medicines.");
      return;
    }

    setSubmitting(true);
    setError("");
    setSuccess("");

    const payload = {
      name: formData.name.trim(),
      generic_name: formData.generic_name.trim(),
      brand_name: formData.brand_name.trim(),
      category: formData.category.trim(),
      unit_price: formData.unit_price,
      reorder_level: Number(formData.reorder_level),
      description: formData.description.trim(),
    };

    try {
     await apiRequest("/api/medicines/", {
        method: "POST",
        body: payload,
        token: accessToken,
      });

      setSuccess("Medicine added successfully.");
      setModalOpen(false);
      setFormData(INITIAL_FORM);

      await loadMedicines();
    } catch (err) {
      setError(err.message || "Unable to add medicine.");
    } finally {
      setSubmitting(false);
    }
  }

  // ---------------------------------
  // SEARCH
  // ---------------------------------

  const filteredMedicines = medicines.filter((medicine) => {
    const search = searchTerm.toLowerCase();

    return (
      medicine.name?.toLowerCase().includes(search) ||
      medicine.generic_name?.toLowerCase().includes(search) ||
      medicine.brand_name?.toLowerCase().includes(search) ||
      medicine.category?.toLowerCase().includes(search)
    );
  });

  // ---------------------------------
  // RENDER
  // ---------------------------------

  return (
    <section className="overflow-hidden rounded-xl bg-white shadow-sm">

      {/* HEADER */}

      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 p-5">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-emerald-50 p-3">
            <Pill size={23} className="text-emerald-600" />
          </div>

          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              Medicine Management
            </h3>

            <p className="mt-1 text-sm text-gray-500">
              Manage your pharmacy medicine records.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => loadMedicines(true)}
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
              onClick={openAddModal}
              className="inline-flex items-center gap-2 rounded-lg bg-emerald-600 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-700"
            >
              <Plus size={16} />
              Add Medicine
            </button>
          )}
        </div>
      </div>

      <div className="p-5">

        {/* SUCCESS */}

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

        {/* ERROR */}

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

        {/* SEARCH */}

        <div className="relative mb-5">
          <Search
            size={17}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400"
          />

          <input
            type="search"
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
            placeholder="Search medicine by name, generic name or category..."
            className="w-full rounded-lg border border-gray-300 py-2.5 pl-10 pr-3 text-sm outline-none focus:border-emerald-500"
          />
        </div>

        {/* MEDICINE COUNT */}

        <p className="mb-4 text-sm text-gray-500">
          Total medicines:{" "}
          <span className="font-semibold text-gray-800">
            {medicines.length}
          </span>
        </p>

        {/* MEDICINE TABLE */}

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="h-14 animate-pulse rounded-lg bg-gray-100"
              />
            ))}
          </div>
        ) : error && medicines.length === 0 ? (
          <div className="py-8 text-center text-sm text-gray-500">
            Unable to load medicines. Please try again.
          </div>
        ) : filteredMedicines.length === 0 ? (
          <div className="py-10 text-center">
            <Pill size={35} className="mx-auto text-gray-400" />

            <h4 className="mt-3 font-semibold text-gray-800">
              No Medicines Found
            </h4>

            <p className="mt-1 text-sm text-gray-500">
              {searchTerm
                ? "Try another search term."
                : "Add your first medicine to get started."}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-4 py-3">Medicine</th>
                  <th className="px-4 py-3">Generic Name</th>
                  <th className="px-4 py-3">Brand</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Unit Price</th>
                  <th className="px-4 py-3">Reorder Level</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {filteredMedicines.map((medicine) => (
                  <tr
                    key={medicine.id}
                    className="transition hover:bg-gray-50"
                  >
                    <td className="px-4 py-4 font-semibold text-gray-800">
                      {medicine.name}
                    </td>

                    <td className="px-4 py-4 text-gray-600">
                      {medicine.generic_name}
                    </td>

                    <td className="px-4 py-4 text-gray-600">
                      {medicine.brand_name}
                    </td>

                    <td className="px-4 py-4 text-gray-600">
                      {medicine.category}
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 text-gray-700">
                      ৳{Number(medicine.unit_price).toFixed(2)}
                    </td>

                    <td className="px-4 py-4 text-gray-600">
                      {medicine.reorder_level}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ADD MEDICINE MODAL */}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-2xl rounded-2xl bg-white shadow-xl">

            <div className="flex items-center justify-between border-b border-gray-200 p-5">
              <div>
                <h3 className="text-lg font-semibold text-gray-800">
                  Add New Medicine
                </h3>

                <p className="mt-1 text-sm text-gray-500">
                  Enter the medicine information.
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

                {[
                  {
                    name: "name",
                    label: "Medicine Name",
                    placeholder: "e.g. Napa",
                  },
                  {
                    name: "generic_name",
                    label: "Generic Name",
                    placeholder: "e.g. Paracetamol",
                  },
                  {
                    name: "brand_name",
                    label: "Brand Name",
                    placeholder: "e.g. Beximco",
                  },
                  {
                    name: "category",
                    label: "Category",
                    placeholder: "e.g. Tablet",
                  },
                ].map((field) => (
                  <div key={field.name}>
                    <label className="mb-1.5 block text-sm font-medium text-gray-700">
                      {field.label} <span className="text-red-500">*</span>
                    </label>

                    <input
                      type="text"
                      name={field.name}
                      value={formData[field.name]}
                      onChange={handleChange}
                      required
                      maxLength={field.name === "brand_name" ? 150 : field.name === "category" ? 100 : 200}
                      placeholder={field.placeholder}
                      className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                    />
                  </div>
                ))}

                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Unit Price (৳) <span className="text-red-500">*</span>
                  </label>

                  <input
                    type="number"
                    name="unit_price"
                    value={formData.unit_price}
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
                    Reorder Level
                  </label>

                  <input
                    type="number"
                    name="reorder_level"
                    value={formData.reorder_level}
                    onChange={handleChange}
                    min="0"
                    step="1"
                    required
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-emerald-500"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Description
                  </label>

                  <textarea
                    name="description"
                    value={formData.description}
                    onChange={handleChange}
                    rows={3}
                    placeholder="Optional medicine description..."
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

                  {submitting ? "Saving..." : "Save Medicine"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </section>
  );
}
