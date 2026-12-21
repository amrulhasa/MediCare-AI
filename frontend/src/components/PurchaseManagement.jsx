
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ClipboardList,
  Plus,
  RefreshCw,
  Search,
  X,
  CheckCircle,
  Ban,
  Eye,
  Trash2,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";

const ALLOWED_ROLES = [
  "pharmacy_owner",
  "manager",
  "inventory_manager",
];

const today = () => {
  const date = new Date();
  const offset = date.getTimezoneOffset();
  return new Date(date.getTime() - offset * 60000)
    .toISOString()
    .slice(0, 10);
};

const INITIAL_ITEM = {
  medicine: "",
  batch_number: "",
  manufacturing_date: "",
  expiry_date: "",
  quantity: "1",
  purchase_price: "",
  selling_price: "",
};

const INITIAL_FORM = {
  supplier: "",
  invoice_number: "",
  purchase_date: today(),
  items: [{ ...INITIAL_ITEM }],
};

const getList = (response) =>
  Array.isArray(response) ? response : response?.results ?? [];

const money = (value) => `৳${Number(value || 0).toFixed(2)}`;

export default function PurchaseManagement() {
  const { user, accessToken } = useAuth();

  const canManage = ALLOWED_ROLES.includes(user?.role);

  const [purchases, setPurchases] = useState([]);
  const [suppliers, setSuppliers] = useState([]);
  const [medicines, setMedicines] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [processingId, setProcessingId] = useState(null);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [searchTerm, setSearchTerm] = useState("");
  const [modalOpen, setModalOpen] = useState(false);
  const [detailsPurchase, setDetailsPurchase] = useState(null);

  const [formData, setFormData] = useState(INITIAL_FORM);

  // ---------------------------------
  // LOAD PURCHASES, SUPPLIERS, MEDICINES
  // ---------------------------------

  const loadData = useCallback(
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
        const [purchaseResponse, supplierResponse, medicineResponse] =
          await Promise.all([
            apiRequest("/api/purchases/", { token: accessToken }),
            apiRequest("/api/suppliers/", { token: accessToken }),
            apiRequest("/api/medicines/", { token: accessToken }),
          ]);

        setPurchases(getList(purchaseResponse));
        setSuppliers(getList(supplierResponse));
        setMedicines(getList(medicineResponse));
      } catch (err) {
        setError(err.message || "Failed to load purchase information.");
      } finally {
        setLoading(false);
        setRefreshing(false);
      }
    },
    [accessToken]
  );

  useEffect(() => {
    loadData();
  }, [loadData]);

  // ---------------------------------
  // FORM HANDLERS
  // ---------------------------------

  function handleHeaderChange(event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function handleItemChange(index, event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      items: previous.items.map((item, itemIndex) =>
        itemIndex === index
          ? { ...item, [name]: value }
          : item
      ),
    }));
  }

  function addItem() {
    setFormData((previous) => ({
      ...previous,
      items: [...previous.items, { ...INITIAL_ITEM }],
    }));
  }

  function removeItem(index) {
    setFormData((previous) => ({
      ...previous,
      items: previous.items.filter(
        (_, itemIndex) => itemIndex !== index
      ),
    }));
  }

  function openCreateModal() {
    setFormData({
      ...INITIAL_FORM,
      purchase_date: today(),
      items: [{ ...INITIAL_ITEM }],
    });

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
  // TOTAL PREVIEW
  // ---------------------------------

  const estimatedTotal = useMemo(
    () =>
      formData.items.reduce((total, item) => {
        return (
          total +
          Number(item.quantity || 0) *
            Number(item.purchase_price || 0)
        );
      }, 0),
    [formData.items]
  );

  // ---------------------------------
  // CREATE PURCHASE
  // ---------------------------------

  async function handleSubmit(event) {
    event.preventDefault();

    if (!accessToken || !canManage) {
      setError("You do not have permission to create purchases.");
      return;
    }

    if (suppliers.length === 0) {
      setError("Please add a supplier before creating a purchase.");
      return;
    }

    if (medicines.length === 0) {
      setError("Please add a medicine before creating a purchase.");
      return;
    }

    const invalidItem = formData.items.some((item) => {
      return (
        !item.medicine ||
        !item.batch_number.trim() ||
        !item.manufacturing_date ||
        !item.expiry_date ||
        Number(item.quantity) <= 0 ||
        item.purchase_price === "" ||
        item.selling_price === "" ||
        Number(item.purchase_price) < 0 ||
        Number(item.selling_price) < Number(item.purchase_price) ||
        item.expiry_date <= item.manufacturing_date
      );
    });

    if (invalidItem) {
      setError(
        "Please check all item fields. Expiry must be after manufacturing date, and selling price cannot be lower than purchase price."
      );
      return;
    }

    setSubmitting(true);
    setError("");
    setSuccess("");

    const payload = {
      supplier: Number(formData.supplier),
      invoice_number: formData.invoice_number.trim(),
      purchase_date: formData.purchase_date,
      items: formData.items.map((item) => ({
        medicine: Number(item.medicine),
        batch_number: item.batch_number.trim(),
        manufacturing_date: item.manufacturing_date,
        expiry_date: item.expiry_date,
        quantity: Number(item.quantity),
        purchase_price: item.purchase_price,
        selling_price: item.selling_price,
      })),
    };

    try {
      await apiRequest("/api/purchases/", {
        method: "POST",
        body: payload,
        token: accessToken,
      });

      setSuccess(
        "Purchase created successfully. Complete the purchase to update stock."
      );

      setModalOpen(false);
      setFormData(INITIAL_FORM);

      await loadData(true);
    } catch (err) {
      setError(err.message || "Unable to create purchase.");
    } finally {
      setSubmitting(false);
    }
  }

  // ---------------------------------
  // COMPLETE / CANCEL PURCHASE
  // ---------------------------------

  async function handlePurchaseAction(purchase, action) {
    if (!accessToken || !canManage) {
      setError("You do not have permission to perform this action.");
      return;
    }

    const isComplete = action === "complete";

    const confirmation = isComplete
      ? `Complete purchase ${purchase.invoice_number}? This will update medicine batch stock.`
      : `Cancel pending purchase ${purchase.invoice_number}?`;

    if (!window.confirm(confirmation)) return;

    setProcessingId(purchase.id);
    setError("");
    setSuccess("");

    try {
      await apiRequest(
        `/api/purchases/${purchase.id}/${action}/`,
        {
          method: "POST",
          token: accessToken,
        }
      );

      setSuccess(
        isComplete
          ? `Purchase ${purchase.invoice_number} completed. Stock has been updated.`
          : `Purchase ${purchase.invoice_number} cancelled.`
      );

      await loadData(true);
    } catch (err) {
      setError(err.message || `Unable to ${action} purchase.`);
    } finally {
      setProcessingId(null);
    }
  }

  // ---------------------------------
  // SEARCH AND LOOKUP
  // ---------------------------------

  const filteredPurchases = purchases.filter((purchase) => {
    const search = searchTerm.toLowerCase();

    const supplier = suppliers.find(
  (item) => String(item.id) === String(purchase.supplier)
);

    return (
      purchase.invoice_number?.toLowerCase().includes(search) ||
      supplier?.name?.toLowerCase().includes(search) ||
      purchase.status?.toLowerCase().includes(search)
    );
  });

 function getSupplierName(supplierId) {
  return (
    suppliers.find(
      (supplier) => String(supplier.id) === String(supplierId)
    )?.name || `Supplier #${supplierId}`
  );
}

  function getMedicineName(medicineId) {
    return (
      medicines.find((medicine) => medicine.id === medicineId)?.name ||
      `Medicine #${medicineId}`
    );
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
            <ClipboardList size={23} className="text-blue-600" />
          </div>

          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              Purchase Management
            </h3>

            <p className="mt-1 text-sm text-gray-500">
              Manage medicine purchases and incoming stock.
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

          {canManage && (
            <button
              type="button"
              onClick={openCreateModal}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
            >
              <Plus size={16} />
              New Purchase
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
            placeholder="Search by invoice number, supplier or status..."
            className="w-full rounded-lg border border-gray-300 py-2.5 pl-10 pr-3 text-sm outline-none focus:border-blue-500"
          />
        </div>

        {/* SUMMARY */}

        <div className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-gray-200 p-4">
            <p className="text-sm text-gray-500">Total Purchases</p>
            <p className="mt-1 text-xl font-semibold text-gray-800">
              {purchases.length}
            </p>
          </div>

          <div className="rounded-lg border border-yellow-200 bg-yellow-50 p-4">
            <p className="text-sm text-yellow-700">Pending</p>
            <p className="mt-1 text-xl font-semibold text-yellow-800">
              {purchases.filter((p) => p.status === "pending").length}
            </p>
          </div>

          <div className="rounded-lg border border-green-200 bg-green-50 p-4">
            <p className="text-sm text-green-700">Completed</p>
            <p className="mt-1 text-xl font-semibold text-green-800">
              {purchases.filter((p) => p.status === "completed").length}
            </p>
          </div>
        </div>

        <p className="mb-4 text-sm text-gray-500">
          Showing{" "}
          <span className="font-semibold text-gray-800">
            {filteredPurchases.length}
          </span>{" "}
          of{" "}
          <span className="font-semibold text-gray-800">
            {purchases.length}
          </span>{" "}
          purchases
        </p>

        {/* PURCHASE TABLE */}

        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="h-14 animate-pulse rounded-lg bg-gray-100"
              />
            ))}
          </div>
        ) : filteredPurchases.length === 0 ? (
          <div className="py-10 text-center">
            <ClipboardList
              size={35}
              className="mx-auto text-gray-400"
            />

            <h4 className="mt-3 font-semibold text-gray-800">
              No Purchases Found
            </h4>

            <p className="mt-1 text-sm text-gray-500">
              {searchTerm
                ? "Try another search term."
                : "Create your first purchase to get started."}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="px-4 py-3">Invoice</th>
                  <th className="px-4 py-3">Supplier</th>
                  <th className="px-4 py-3">Purchase Date</th>
                  <th className="px-4 py-3">Items</th>
                  <th className="px-4 py-3">Total Amount</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {filteredPurchases.map((purchase) => (
                  <tr key={purchase.id} className="hover:bg-gray-50">
                    <td className="whitespace-nowrap px-4 py-4 font-semibold text-gray-800">
                      {purchase.invoice_number}
                    </td>

                    <td className="px-4 py-4 text-gray-600">
                      {getSupplierName(purchase.supplier)}
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 text-gray-600">
                      {purchase.purchase_date}
                    </td>

                    <td className="px-4 py-4 text-gray-600">
                      {purchase.items?.length ?? 0}
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 font-medium text-gray-800">
                      {money(purchase.total_amount)}
                    </td>

                    <td className="px-4 py-4">
                      <span
                        className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
                          purchase.status === "completed"
                            ? "bg-green-100 text-green-700"
                            : purchase.status === "cancelled"
                              ? "bg-red-100 text-red-700"
                              : "bg-yellow-100 text-yellow-700"
                        }`}
                      >
                        {purchase.status}
                      </span>
                    </td>

                    <td className="px-4 py-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={() => setDetailsPurchase(purchase)}
                          title="View details"
                          className="rounded-lg border border-gray-200 p-2 text-gray-600 hover:bg-gray-100"
                        >
                          <Eye size={16} />
                        </button>

                        {canManage && purchase.status === "pending" && (
                          <>
                            <button
                              type="button"
                              onClick={() =>
                                handlePurchaseAction(purchase, "complete")
                              }
                              disabled={processingId === purchase.id}
                              title="Complete purchase"
                              className="rounded-lg border border-green-200 p-2 text-green-700 hover:bg-green-50 disabled:opacity-50"
                            >
                              {processingId === purchase.id ? (
                                <RefreshCw
                                  size={16}
                                  className="animate-spin"
                                />
                              ) : (
                                <CheckCircle size={16} />
                              )}
                            </button>

                            <button
                              type="button"
                              onClick={() =>
                                handlePurchaseAction(purchase, "cancel")
                              }
                              disabled={processingId === purchase.id}
                              title="Cancel purchase"
                              className="rounded-lg border border-red-200 p-2 text-red-700 hover:bg-red-50 disabled:opacity-50"
                            >
                              <Ban size={16} />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* CREATE PURCHASE MODAL */}

      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-5xl rounded-2xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-gray-200 p-5">
              <div>
                <h3 className="text-lg font-semibold text-gray-800">
                  Create New Purchase
                </h3>

                <p className="mt-1 text-sm text-gray-500">
                  Enter supplier, invoice and medicine batch information.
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
              <div className="space-y-6 p-5">
                {/* PURCHASE INFORMATION */}

                <div>
                  <h4 className="mb-3 font-semibold text-gray-800">
                    Purchase Information
                  </h4>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <div>
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Supplier <span className="text-red-500">*</span>
                      </label>

                      <select
                        name="supplier"
                        value={formData.supplier}
                        onChange={handleHeaderChange}
                        required
                        className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                      >
                        <option value="">Select supplier</option>

                        {suppliers.map((supplier) => (
                          <option key={supplier.id} value={supplier.id}>
                            {supplier.name} ({supplier.phone})
                          </option>
                        ))}
                      </select>

                      {suppliers.length === 0 && (
                        <p className="mt-1 text-xs text-red-600">
                          No suppliers available. Add a supplier first.
                        </p>
                      )}
                    </div>

                    <div>
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Invoice Number <span className="text-red-500">*</span>
                      </label>

                      <input
                        type="text"
                        name="invoice_number"
                        value={formData.invoice_number}
                        onChange={handleHeaderChange}
                        required
                        maxLength={100}
                        placeholder="e.g. PUR-2026-001"
                        className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                      />
                    </div>

                    <div>
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Purchase Date <span className="text-red-500">*</span>
                      </label>

                      <input
                        type="date"
                        name="purchase_date"
                        value={formData.purchase_date}
                        onChange={handleHeaderChange}
                        required
                        className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                      />
                    </div>
                  </div>
                </div>

                {/* PURCHASE ITEMS */}

                <div>
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <h4 className="font-semibold text-gray-800">
                      Purchase Items
                    </h4>

                    <button
                      type="button"
                      onClick={addItem}
                      className="inline-flex items-center gap-2 rounded-lg border border-blue-200 px-3 py-2 text-sm font-medium text-blue-700 hover:bg-blue-50"
                    >
                      <Plus size={15} />
                      Add Item
                    </button>
                  </div>

                  <div className="space-y-4">
                    {formData.items.map((item, index) => (
                      <div
                        key={index}
                        className="rounded-xl border border-gray-200 p-4"
                      >
                        <div className="mb-4 flex items-center justify-between">
                          <h5 className="font-semibold text-gray-700">
                            Item {index + 1}
                          </h5>

                          {formData.items.length > 1 && (
                            <button
                              type="button"
                              onClick={() => removeItem(index)}
                              className="inline-flex items-center gap-1 text-sm text-red-600 hover:text-red-700"
                            >
                              <Trash2 size={15} />
                              Remove
                            </button>
                          )}
                        </div>

                        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
                          {/* MEDICINE */}

                          <div className="sm:col-span-2 lg:col-span-1">
                            <label className="mb-1.5 block text-sm font-medium text-gray-700">
                              Medicine <span className="text-red-500">*</span>
                            </label>

                            <select
                              name="medicine"
                              value={item.medicine}
                              onChange={(event) =>
                                handleItemChange(index, event)
                              }
                              required
                              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                            >
                              <option value="">Select medicine</option>

                              {medicines
                                .filter((medicine) => medicine.is_active)
                                .map((medicine) => (
                                  <option
                                    key={medicine.id}
                                    value={medicine.id}
                                  >
                                    {medicine.name}
                                  </option>
                                ))}
                            </select>
                          </div>

                          {/* BATCH NUMBER */}

                          <div>
                            <label className="mb-1.5 block text-sm font-medium text-gray-700">
                              Batch Number <span className="text-red-500">*</span>
                            </label>

                            <input
                              type="text"
                              name="batch_number"
                              value={item.batch_number}
                              onChange={(event) =>
                                handleItemChange(index, event)
                              }
                              maxLength={100}
                              required
                              placeholder="e.g. BATCH-001"
                              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                            />
                          </div>

                          {/* QUANTITY */}

                          <div>
                            <label className="mb-1.5 block text-sm font-medium text-gray-700">
                              Quantity <span className="text-red-500">*</span>
                            </label>

                            <input
                              type="number"
                              name="quantity"
                              value={item.quantity}
                              onChange={(event) =>
                                handleItemChange(index, event)
                              }
                              min="1"
                              step="1"
                              required
                              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                            />
                          </div>

                          {/* MANUFACTURING DATE */}

                          <div>
                            <label className="mb-1.5 block text-sm font-medium text-gray-700">
                              Manufacturing Date <span className="text-red-500">*</span>
                            </label>

                            <input
                              type="date"
                              name="manufacturing_date"
                              value={item.manufacturing_date}
                              onChange={(event) =>
                                handleItemChange(index, event)
                              }
                              required
                              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                            />
                          </div>

                          {/* EXPIRY DATE */}

                          <div>
                            <label className="mb-1.5 block text-sm font-medium text-gray-700">
                              Expiry Date <span className="text-red-500">*</span>
                            </label>

                            <input
                              type="date"
                              name="expiry_date"
                              value={item.expiry_date}
                              onChange={(event) =>
                                handleItemChange(index, event)
                              }
                              min={item.manufacturing_date || undefined}
                              required
                              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                            />
                          </div>

                          {/* PURCHASE PRICE */}

                          <div>
                            <label className="mb-1.5 block text-sm font-medium text-gray-700">
                              Purchase Price (৳) <span className="text-red-500">*</span>
                            </label>

                            <input
                              type="number"
                              name="purchase_price"
                              value={item.purchase_price}
                              onChange={(event) =>
                                handleItemChange(index, event)
                              }
                              min="0"
                              step="0.01"
                              required
                              placeholder="0.00"
                              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                            />
                          </div>

                          {/* SELLING PRICE */}

                          <div>
                            <label className="mb-1.5 block text-sm font-medium text-gray-700">
                              Selling Price (৳) <span className="text-red-500">*</span>
                            </label>

                            <input
                              type="number"
                              name="selling_price"
                              value={item.selling_price}
                              onChange={(event) =>
                                handleItemChange(index, event)
                              }
                              min={item.purchase_price || "0"}
                              step="0.01"
                              required
                              placeholder="0.00"
                              className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                            />
                          </div>

                          {/* SUBTOTAL PREVIEW */}

                          <div className="flex items-end">
                            <div className="w-full rounded-lg bg-gray-50 px-3 py-2.5">
                              <p className="text-xs text-gray-500">
                                Item Subtotal
                              </p>

                              <p className="mt-1 font-semibold text-gray-800">
                                {money(
                                  Number(item.quantity || 0) *
                                    Number(item.purchase_price || 0)
                                )}
                              </p>
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* TOTAL PREVIEW */}

                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-blue-200 bg-blue-50 p-4">
                  <div>
                    <p className="text-sm text-blue-700">
                      Estimated Purchase Total
                    </p>

                    <p className="mt-1 text-xl font-bold text-blue-900">
                      {money(estimatedTotal)}
                    </p>
                  </div>

                  <p className="max-w-sm text-xs text-blue-700">
                    This is a preview. The backend calculates and saves the
                    final purchase amount.
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap justify-end gap-3 border-t border-gray-200 p-5">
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
                  disabled={
                    submitting ||
                    suppliers.length === 0 ||
                    medicines.length === 0
                  }
                  className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
                >
                  {submitting && (
                    <RefreshCw size={15} className="animate-spin" />
                  )}

                  {submitting ? "Saving..." : "Create Purchase"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* PURCHASE DETAILS MODAL */}

      {detailsPurchase && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-3xl rounded-2xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-gray-200 p-5">
              <div>
                <h3 className="text-lg font-semibold text-gray-800">
                  Purchase Details
                </h3>

                <p className="mt-1 text-sm text-gray-500">
                  Invoice: {detailsPurchase.invoice_number}
                </p>
              </div>

              <button
                type="button"
                onClick={() => setDetailsPurchase(null)}
                className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
                aria-label="Close details"
              >
                <X size={20} />
              </button>
            </div>

            <div className="space-y-4 p-5">
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <p className="text-xs text-gray-500">Supplier</p>
                  <p className="mt-1 font-medium text-gray-800">
                    {getSupplierName(detailsPurchase.supplier)}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Purchase Date</p>
                  <p className="mt-1 font-medium text-gray-800">
                    {detailsPurchase.purchase_date}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Status</p>
                  <p className="mt-1 font-medium capitalize text-gray-800">
                    {detailsPurchase.status}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Total Amount</p>
                  <p className="mt-1 font-semibold text-gray-900">
                    {money(detailsPurchase.total_amount)}
                  </p>
                </div>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                    <tr>
                      <th className="px-3 py-3">Medicine</th>
                      <th className="px-3 py-3">Batch</th>
                      <th className="px-3 py-3">Quantity</th>
                      <th className="px-3 py-3">Purchase Price</th>
                      <th className="px-3 py-3">Subtotal</th>
                    </tr>
                  </thead>

                  <tbody className="divide-y divide-gray-100">
                    {(detailsPurchase.items || []).map((item) => (
                      <tr key={item.id}>
                        <td className="px-3 py-3 font-medium text-gray-800">
                          {getMedicineName(item.medicine)}
                        </td>

                        <td className="px-3 py-3 text-gray-600">
                          {item.batch_number}
                        </td>

                        <td className="px-3 py-3 text-gray-600">
                          {item.quantity}
                        </td>

                        <td className="px-3 py-3 text-gray-600">
                          {money(item.purchase_price)}
                        </td>

                        <td className="px-3 py-3 font-medium text-gray-800">
                          {money(item.subtotal)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {detailsPurchase.status === "pending" && (
                <p className="rounded-lg bg-yellow-50 p-3 text-sm text-yellow-800">
                  This purchase is pending. Completing it will add the
                  purchased quantities to medicine batch stock.
                </p>
              )}
            </div>

            <div className="flex justify-end border-t border-gray-200 p-5">
              <button
                type="button"
                onClick={() => setDetailsPurchase(null)}
                className="rounded-lg border border-gray-300 px-4 py-2.5 text-sm font-medium text-gray-700 hover:bg-gray-50"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
