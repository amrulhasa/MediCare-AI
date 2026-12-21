
import { useCallback, useEffect, useState, useRef } from "react";
import {
  ShoppingCart,
  Plus,
  RefreshCw,
  X,
  Trash2,
  Receipt,
} from "lucide-react";

import { apiRequest } from "../api";
import { useAuth } from "../context/useAuth";
import { canPerform } from "../config/dashboardConfig";

const INITIAL_ITEM = {
  medicine: "",
  batch: "",
  quantity: "1",
};

const INITIAL_FORM = {
  customer_name: "",
  customer_phone: "",
  payment_method: "cash",
  items: [{ ...INITIAL_ITEM }],
};

function getList(response) {
  return Array.isArray(response)
    ? response
    : response?.results ?? [];
}

function getMedicineId(value) {
  return typeof value === "object" ? value?.id : value;
}

function formatMoney(value) {
  return `৳${Number(value || 0).toFixed(2)}`;
}

function formatDate(value) {
  if (!value) return "N/A";

  return new Date(value).toLocaleString("en-BD", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function getLocalDate() {
  const date = new Date();
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");

  return `${year}-${month}-${day}`;
}

export default function SalesManagement() {
  const { user, accessToken } = useAuth();

  const canCreateSale = canPerform(user?.role, "sales", "create");

  const [sales, setSales] = useState([]);
  const [medicines, setMedicines] = useState([]);
  const [batches, setBatches] = useState([]);

  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [modalOpen, setModalOpen] = useState(false);
  const [selectedSale, setSelectedSale] = useState(null);
  const receiptRef = useRef(null);
  const [formData, setFormData] = useState(INITIAL_FORM);

  // LOAD SALES, MEDICINES AND BATCHES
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
      const [salesResponse, medicineResponse, batchResponse] =
        await Promise.all([
          apiRequest("/api/sales/", { token: accessToken }),
          apiRequest("/api/medicines/", { token: accessToken }),
          apiRequest("/api/medicine-batches/", { token: accessToken }),
        ]);

      const salesList = getList(salesResponse);

salesList.sort(
  (a, b) => new Date(b.created_at) - new Date(a.created_at)
);

setSales(salesList);
      setMedicines(getList(medicineResponse));
      setBatches(getList(batchResponse));
    } catch (err) {
      setError(err.message || "Failed to load sales information.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, [accessToken]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // AVAILABLE BATCHES FOR A MEDICINE
  function getAvailableBatches(medicineId, selectedBatchIds = []) {
    if (!medicineId) return [];

    const today = getLocalDate();

    return batches.filter((batch) => {
      const belongsToMedicine =
        String(getMedicineId(batch.medicine)) === String(medicineId);

      const available =
        Number(batch.quantity) > 0 &&
        batch.expiry_date >= today &&
        batch.is_active !== false;

      const notAlreadySelected = !selectedBatchIds.some(
        (id) => String(id) === String(batch.id)
      );

      return belongsToMedicine && available && notAlreadySelected;
    });
  }

  function getSelectedBatch(batchId) {
    return batches.find(
      (batch) => String(batch.id) === String(batchId)
    );
  }

  // FORM HANDLERS
  function handleCustomerChange(event) {
    const { name, value } = event.target;

    setFormData((previous) => ({
      ...previous,
      [name]: value,
    }));
  }

  function handleItemChange(index, field, value) {
    setFormData((previous) => ({
      ...previous,
      items: previous.items.map((item, itemIndex) => {
        if (itemIndex !== index) return item;

        if (field === "medicine") {
          return {
            ...item,
            medicine: value,
            batch: "",
          };
        }

        return {
          ...item,
          [field]: value,
        };
      }),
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

  function openModal() {
    setError("");
    setSuccess("");
    setFormData({
      ...INITIAL_FORM,
      items: [{ ...INITIAL_ITEM }],
    });
    setModalOpen(true);
  }

  function closeModal() {
    if (submitting) return;

    setModalOpen(false);
    setFormData({
      ...INITIAL_FORM,
      items: [{ ...INITIAL_ITEM }],
    });
  }

  // ESTIMATED TOTAL — BACKEND CALCULATES THE ACTUAL SALE TOTAL
  const estimatedTotal = formData.items.reduce((total, item) => {
    const batch = getSelectedBatch(item.batch);

    return (
      total +
      Number(batch?.selling_price || 0) *
        Number(item.quantity || 0)
    );
  }, 0);

  // CREATE SALE
  async function handleSubmit(event) {
    event.preventDefault();

    if (!accessToken || !canCreateSale) {
      setError("You do not have permission to create sales.");
      return;
    }

    if (formData.items.length === 0) {
      setError("Add at least one medicine to the sale.");
      return;
    }

    const selectedBatchIds = [];

    for (const item of formData.items) {
      if (!item.medicine || !item.batch) {
        setError("Select a medicine and batch for every item.");
        return;
      }

      const batch = getSelectedBatch(item.batch);
      const quantity = Number(item.quantity);

      if (!batch) {
        setError("A selected batch is no longer available.");
        return;
      }

      if (!Number.isInteger(quantity) || quantity <= 0) {
        setError("Quantity must be a positive whole number.");
        return;
      }

      if (quantity > Number(batch.quantity)) {
        setError(
          `Insufficient stock for batch ${batch.batch_number}. Available: ${batch.quantity}.`
        );
        return;
      }

      if (selectedBatchIds.includes(String(batch.id))) {
        setError("The same batch cannot be selected more than once.");
        return;
      }

      selectedBatchIds.push(String(batch.id));
    }

    setSubmitting(true);
    setError("");
    setSuccess("");

    const payload = {
      invoice_number: `INV-${Date.now()}`,
      customer_name:
        formData.customer_name.trim() || "Walk-in Customer",
      customer_phone: formData.customer_phone.trim(),
      payment_method: formData.payment_method,
      items: formData.items.map((item) => ({
        medicine: Number(item.medicine),
        batch: Number(item.batch),
        quantity: Number(item.quantity),
      })),
    };

    try {
      const response = await apiRequest("/api/sales/", {
        method: "POST",
        body: payload,
        token: accessToken,
      });

      setSuccess(
        `Sale created successfully. Invoice: ${
          response.invoice_number || payload.invoice_number
        }`
      );

      setModalOpen(false);
      setFormData({
        ...INITIAL_FORM,
        items: [{ ...INITIAL_ITEM }],
      });

      // Reload sales and updated stock.
      await loadData(true);
    } catch (err) {
      setError(err.message || "Unable to complete the sale.");
    } finally {
      setSubmitting(false);
    }
  }

  function getSaleItemName(item) {
    if (typeof item.medicine === "object") {
      return item.medicine?.name || "Unknown Medicine";
    }

    const medicine = medicines.find(
      (entry) => String(entry.id) === String(item.medicine)
    );

    return medicine?.name || "Unknown Medicine";
  }

  function getSaleBatchNumber(item) {
    if (typeof item.batch === "object") {
      return item.batch?.batch_number || "N/A";
    }

    const batch = batches.find(
      (entry) => String(entry.id) === String(item.batch)
    );

    return batch?.batch_number || "N/A";
  }

  return (
    <section className="overflow-hidden rounded-xl bg-white shadow-sm">
      {/* HEADER */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-200 p-5">
        <div className="flex items-center gap-3">
          <div className="rounded-xl bg-blue-50 p-3">
            <ShoppingCart size={23} className="text-blue-600" />
          </div>

          <div>
            <h3 className="text-lg font-semibold text-gray-800">
              Sales Management
            </h3>
            <p className="mt-1 text-sm text-gray-500">
              Create sales and view pharmacy transaction history.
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

          {canCreateSale && (
            <button
              type="button"
              onClick={openModal}
              disabled={loading || batches.length === 0}
              className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
            >
              <Plus size={16} />
              Create Sale
            </button>
          )}
        </div>
      </div>

      <div className="p-5">
        {/* SUCCESS MESSAGE */}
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

        {/* ERROR MESSAGE */}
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

        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <p className="text-sm text-gray-500">
            Total transactions:{" "}
            <span className="font-semibold text-gray-800">
              {sales.length}
            </span>
          </p>

          {!canCreateSale && (
            <span className="rounded-full bg-gray-100 px-3 py-1 text-xs font-medium text-gray-600">
              Read-only access
            </span>
          )}
        </div>

        {/* SALES TABLE */}
        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((item) => (
              <div
                key={item}
                className="h-14 animate-pulse rounded-lg bg-gray-100"
              />
            ))}
          </div>
        ) : sales.length === 0 ? (
          <div className="py-10 text-center">
            <Receipt size={35} className="mx-auto text-gray-400" />

            <h4 className="mt-3 font-semibold text-gray-800">
              No Sales Found
            </h4>

            <p className="mt-1 text-sm text-gray-500">
              Completed pharmacy transactions will appear here.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                <tr>
                  <th className="whitespace-nowrap px-4 py-3">
                    Invoice
                  </th>
                  <th className="px-4 py-3">Customer</th>
                  <th className="px-4 py-3">Payment</th>
                  <th className="px-4 py-3">Items</th>
                  <th className="px-4 py-3">Total</th>
                  <th className="whitespace-nowrap px-4 py-3">
                    Date
                  </th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {sales.map((sale) => (
                 <tr key={sale.id} className="hover:bg-gray-50">
  <td className="whitespace-nowrap px-4 py-4 font-semibold">
    <button
      type="button"
      onClick={() => setSelectedSale(sale)}
      className="text-blue-600 hover:text-blue-800 hover:underline"
    >
      {sale.invoice_number || "N/A"}
    </button>
  </td>

                    <td className="px-4 py-4 text-gray-700">
                      {sale.customer_name || "Walk-in Customer"}
                      {sale.customer_phone && (
                        <p className="mt-1 text-xs text-gray-500">
                          {sale.customer_phone}
                        </p>
                      )}
                    </td>

                    <td className="px-4 py-4 capitalize text-gray-600">
                      {String(sale.payment_method || "").replace(
                        "_",
                        " "
                      )}
                    </td>

                    <td className="px-4 py-4 text-gray-600">
                      {sale.items?.length ?? 0}
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 font-semibold text-gray-800">
                      {formatMoney(sale.total_amount)}
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 text-gray-600">
                      {formatDate(sale.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* CREATE SALE MODAL */}
      {modalOpen && canCreateSale && (
        <div className="fixed inset-0 z-50 flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-3xl rounded-2xl bg-white shadow-xl">
            <div className="flex items-center justify-between border-b border-gray-200 p-5">
              <div>
                <h3 className="text-lg font-semibold text-gray-800">
                  Create New Sale
                </h3>
                <p className="mt-1 text-sm text-gray-500">
                  Select medicines and enter the quantities.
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
              <div className="space-y-5 p-5">
                {/* CUSTOMER INFORMATION */}
                <div>
                  <h4 className="mb-3 font-semibold text-gray-800">
                    Customer Information
                  </h4>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Customer Name
                      </label>

                      <input
                        type="text"
                        name="customer_name"
                        value={formData.customer_name}
                        onChange={handleCustomerChange}
                        maxLength={150}
                        placeholder="Walk-in Customer"
                        className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                      />
                    </div>

                    <div>
                      <label className="mb-1.5 block text-sm font-medium text-gray-700">
                        Customer Phone
                      </label>

                      <input
                        type="tel"
                        name="customer_phone"
                        value={formData.customer_phone}
                        onChange={handleCustomerChange}
                        maxLength={20}
                        placeholder="01XXXXXXXXX"
                        className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                      />
                    </div>
                  </div>
                </div>

                {/* SALE ITEMS */}
                <div>
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <h4 className="font-semibold text-gray-800">
                      Sale Items
                    </h4>

                    <button
                      type="button"
                      onClick={addItem}
                      className="inline-flex items-center gap-1 rounded-lg border border-blue-200 px-3 py-2 text-sm font-medium text-blue-700 hover:bg-blue-50"
                    >
                      <Plus size={15} />
                      Add Item
                    </button>
                  </div>

                  <div className="space-y-4">
                    {formData.items.map((item, index) => {
                      const selectedBatch = getSelectedBatch(
                        item.batch
                      );

                      const otherSelectedBatchIds =
                        formData.items
                          .filter((_, itemIndex) => itemIndex !== index)
                          .map((entry) => entry.batch)
                          .filter(Boolean);

                      const availableBatches = getAvailableBatches(
                        item.medicine,
                        otherSelectedBatchIds
                      );

                      const itemTotal =
                        Number(selectedBatch?.selling_price || 0) *
                        Number(item.quantity || 0);

                      return (
                        <div
                          key={index}
                          className="rounded-xl border border-gray-200 p-4"
                        >
                          <div className="mb-3 flex items-center justify-between">
                            <span className="text-sm font-semibold text-gray-700">
                              Item {index + 1}
                            </span>

                            {formData.items.length > 1 && (
                              <button
                                type="button"
                                onClick={() => removeItem(index)}
                                className="rounded-lg p-2 text-red-500 hover:bg-red-50"
                                aria-label={`Remove item ${index + 1}`}
                              >
                                <Trash2 size={16} />
                              </button>
                            )}
                          </div>

                          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                            <div className="sm:col-span-2">
                              <label className="mb-1.5 block text-sm font-medium text-gray-700">
                                Select Medicine *
                              </label>

                              <select
                                value={item.medicine}
                                onChange={(event) =>
                                  handleItemChange(
                                    index,
                                    "medicine",
                                    event.target.value
                                  )
                                }
                                required
                                className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                              >
                                <option value="">
                                  Choose a medicine
                                </option>

                                {medicines
                                  .filter(
                                    (medicine) =>
                                      medicine.is_active !== false
                                  )
                                  .map((medicine) => (
                                    <option
                                      key={medicine.id}
                                      value={medicine.id}
                                    >
                                      {medicine.name}
                                      {medicine.brand_name
                                        ? ` - ${medicine.brand_name}`
                                        : ""}
                                    </option>
                                  ))}
                              </select>
                            </div>

                            <div>
                              <label className="mb-1.5 block text-sm font-medium text-gray-700">
                                Select Batch *
                              </label>

                              <select
                                value={item.batch}
                                onChange={(event) =>
                                  handleItemChange(
                                    index,
                                    "batch",
                                    event.target.value
                                  )
                                }
                                required
                                disabled={!item.medicine}
                                className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500 disabled:bg-gray-100"
                              >
                                <option value="">
                                  Choose a batch
                                </option>

                                {availableBatches.map((batch) => (
                                  <option
                                    key={batch.id}
                                    value={batch.id}
                                  >
                                    {batch.batch_number} — Stock:{" "}
                                    {batch.quantity}
                                  </option>
                                ))}
                              </select>
                            </div>

                            <div>
                              <label className="mb-1.5 block text-sm font-medium text-gray-700">
                                Quantity *
                              </label>

                              <input
                                type="number"
                                min="1"
                                max={selectedBatch?.quantity || undefined}
                                step="1"
                                value={item.quantity}
                                onChange={(event) =>
                                  handleItemChange(
                                    index,
                                    "quantity",
                                    event.target.value
                                  )
                                }
                                required
                                className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                              />
                            </div>
                          </div>

                          {selectedBatch && (
                            <div className="mt-4 grid grid-cols-1 gap-3 rounded-lg bg-gray-50 p-3 text-sm sm:grid-cols-3">
                              <div>
                                <p className="text-gray-500">
                                  Available Stock
                                </p>
                                <p className="mt-1 font-semibold text-gray-800">
                                  {selectedBatch.quantity}
                                </p>
                              </div>

                              <div>
                                <p className="text-gray-500">
                                  Selling Price
                                </p>
                                <p className="mt-1 font-semibold text-gray-800">
                                  {formatMoney(
                                    selectedBatch.selling_price
                                  )}
                                </p>
                              </div>

                              <div>
                                <p className="text-gray-500">
                                  Item Total (Estimate)
                                </p>
                                <p className="mt-1 font-semibold text-blue-700">
                                  {formatMoney(itemTotal)}
                                </p>
                              </div>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </div>

                {/* PAYMENT */}
                <div>
                  <label className="mb-1.5 block text-sm font-medium text-gray-700">
                    Payment Method *
                  </label>

                  <select
                    name="payment_method"
                    value={formData.payment_method}
                    onChange={handleCustomerChange}
                    required
                    className="w-full rounded-lg border border-gray-300 px-3 py-2.5 text-sm outline-none focus:border-blue-500"
                  >
                    <option value="cash">Cash</option>
                    <option value="card">Card</option>
                    <option value="mobile_banking">
                      Mobile Banking
                    </option>
                  </select>
                </div>

                {/* ESTIMATED TOTAL */}
                <div className="flex items-center justify-between rounded-xl bg-blue-50 p-4">
                  <span className="font-semibold text-gray-700">
                    Estimated Total
                  </span>

                  <span className="text-xl font-bold text-blue-700">
                    {formatMoney(estimatedTotal)}
                  </span>
                </div>

                <p className="text-xs text-gray-500">
                  Final prices and total are calculated by the backend.
                  Stock is deducted only after the sale is successfully
                  created.
                </p>
              </div>

              {/* FORM ACTIONS */}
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
                  className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700 disabled:opacity-60"
                >
                  {submitting && (
                    <RefreshCw size={15} className="animate-spin" />
                  )}

                  {submitting ? "Processing..." : "Complete Sale"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

            {/* INVOICE DETAILS MODAL */}
<style>
  {`
    @media print {
      @page {
        size: A4;
        margin: 12mm;
      }

      html,
      body {
        height: 100% !important;
        min-height: 0 !important;
        overflow: hidden !important;
      }

      body * {
        visibility: hidden !important;
      }

      .receipt-print-area,
      .receipt-print-area * {
        visibility: visible !important;
      }

      .receipt-print-area {
        display: block !important;
        position: fixed !important;
        top: 0 !important;
        left: 0 !important;
        width: 100% !important;
        height: auto !important;
        margin: 0 !important;
        padding: 0 !important;
        background: white !important;
        color: black !important;
        break-inside: avoid !important;
        page-break-inside: avoid !important;
      }

      .receipt-print-area > div {
        max-width: 80mm !important;
        margin: 0 auto !important;
        padding: 8mm !important;
      }

      .no-print {
        display: none !important;
      }
    }
  `}
</style>

      {selectedSale && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center overflow-y-auto bg-black/50 p-4">
          <div className="my-auto w-full max-w-3xl rounded-2xl bg-white shadow-xl">
            {/* HEADER */}
            <div className="flex items-center justify-between border-b border-gray-200 p-5">
              <div>
                <h3 className="text-lg font-semibold text-gray-800">
                  Invoice Details
                </h3>
                <p className="mt-1 text-sm text-gray-500">
                  {selectedSale.invoice_number}
                </p>
              </div>

              <button
                type="button"
                onClick={() => setSelectedSale(null)}
                className="rounded-lg p-2 text-gray-500 hover:bg-gray-100"
                aria-label="Close invoice details"
              >
                <X size={20} />
              </button>
            </div>

            {/* INVOICE INFORMATION */}
            <div className="space-y-5 p-5">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <p className="text-xs text-gray-500">Customer</p>
                  <p className="mt-1 font-semibold text-gray-800">
                    {selectedSale.customer_name || "Walk-in Customer"}
                  </p>
                  {selectedSale.customer_phone && (
                    <p className="mt-1 text-sm text-gray-500">
                      {selectedSale.customer_phone}
                    </p>
                  )}
                </div>

                <div>
                  <p className="text-xs text-gray-500">Invoice Date</p>
                  <p className="mt-1 font-medium text-gray-800">
                    {formatDate(selectedSale.created_at)}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Payment Method</p>
                  <p className="mt-1 font-medium capitalize text-gray-800">
                    {String(selectedSale.payment_method || "").replace(
                      "_",
                      " "
                    )}
                  </p>
                </div>

                <div>
                  <p className="text-xs text-gray-500">Invoice Number</p>
                  <p className="mt-1 font-medium text-gray-800">
                    {selectedSale.invoice_number || "N/A"}
                  </p>
                </div>
              </div>

              {/* SALE ITEMS */}
              <div>
                <h4 className="mb-3 font-semibold text-gray-800">
                  Sold Items
                </h4>

                <div className="overflow-x-auto rounded-lg border border-gray-200">
                  <table className="w-full text-left text-sm">
                    <thead className="bg-gray-50 text-xs uppercase text-gray-500">
                      <tr>
                        <th className="px-3 py-3">Medicine</th>
                        <th className="px-3 py-3">Batch</th>
                        <th className="px-3 py-3">Qty</th>
                        <th className="px-3 py-3">Unit Price</th>
                        <th className="px-3 py-3">Subtotal</th>
                      </tr>
                    </thead>

                    <tbody className="divide-y divide-gray-100">
                      {(selectedSale.items || []).map((item) => (
                        <tr key={item.id}>
                          <td className="px-3 py-3 font-medium text-gray-800">
                            {getSaleItemName(item)}
                          </td>

                          <td className="px-3 py-3 text-gray-600">
                            {getSaleBatchNumber(item)}
                          </td>

                          <td className="px-3 py-3 text-gray-600">
                            {item.quantity}
                          </td>

                          <td className="whitespace-nowrap px-3 py-3 text-gray-600">
                            {formatMoney(item.unit_price)}
                          </td>

                          <td className="whitespace-nowrap px-3 py-3 font-medium text-gray-800">
                            {formatMoney(item.subtotal)}
                          </td>
                        </tr>
                      ))}

                      {(!selectedSale.items ||
                        selectedSale.items.length === 0) && (
                        <tr>
                          <td
                            colSpan={5}
                            className="px-3 py-5 text-center text-gray-500"
                          >
                            No item details available.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* TOTAL */}
              <div className="flex items-center justify-between rounded-lg bg-blue-50 p-4">
                <span className="font-semibold text-gray-700">
                  Grand Total
                </span>

                <span className="text-xl font-bold text-blue-700">
                  {formatMoney(selectedSale.total_amount)}
                </span>
              </div>
            </div>


{/* PRINTABLE RECEIPT */}
<div
  ref={receiptRef}
  className="receipt-print-area hidden"
>
  <div className="mx-auto max-w-sm bg-white p-6 text-black">
    <header className="mb-5 text-center">
      <h1 className="text-2xl font-bold">MediCare AI</h1>
      <p className="mt-1 text-sm">Smart Pharmacy Management System</p>
      <h2 className="mt-3 text-lg font-bold">SALES RECEIPT</h2>
    </header>

    <div className="space-y-2 border-y border-gray-300 py-4 text-sm">
      <p>
        <strong>Invoice:</strong> {selectedSale.invoice_number}
      </p>
      <p>
        <strong>Date:</strong> {formatDate(selectedSale.created_at)}
      </p>
      <p>
        <strong>Customer:</strong>{" "}
        {selectedSale.customer_name || "Walk-in Customer"}
      </p>
      {selectedSale.customer_phone && (
        <p>
          <strong>Phone:</strong> {selectedSale.customer_phone}
        </p>
      )}
      <p>
        <strong>Payment:</strong>{" "}
        {String(selectedSale.payment_method || "").replace("_", " ")}
      </p>
    </div>

    <table className="mt-4 w-full text-left text-xs">
      <thead>
        <tr className="border-b border-gray-400">
          <th className="py-2">Medicine</th>
          <th className="py-2 text-center">Qty</th>
          <th className="py-2 text-right">Price</th>
          <th className="py-2 text-right">Total</th>
        </tr>
      </thead>
      <tbody>
        {(selectedSale.items || []).map((item) => (
          <tr key={item.id} className="border-b border-gray-200">
            <td className="py-2 pr-2">
              {getSaleItemName(item)}
              <p className="text-gray-600">
                Batch: {getSaleBatchNumber(item)}
              </p>
            </td>
            <td className="py-2 text-center">{item.quantity}</td>
            <td className="whitespace-nowrap py-2 text-right">
              {formatMoney(item.unit_price)}
            </td>
            <td className="whitespace-nowrap py-2 text-right">
              {formatMoney(item.subtotal)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>

    <div className="mt-5 flex justify-between border-t-2 border-black pt-3">
      <strong>Grand Total</strong>
      <strong>{formatMoney(selectedSale.total_amount)}</strong>
    </div>

    <footer className="mt-8 text-center text-sm">
      <p className="font-semibold">Thank you for your purchase!</p>
      <p className="mt-1">Please visit us again.</p>
    </footer>
  </div>
</div>


           {/* FOOTER */}
<div className="flex justify-end gap-3 border-t border-gray-200 p-5 no-print">
  <button
    type="button"
    onClick={() => window.print()}
    className="rounded-lg bg-blue-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-blue-700"
  >
    Print Receipt
  </button>

  <button
    type="button"
    onClick={() => setSelectedSale(null)}
    className="rounded-lg bg-gray-800 px-5 py-2.5 text-sm font-semibold text-white hover:bg-gray-900"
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
