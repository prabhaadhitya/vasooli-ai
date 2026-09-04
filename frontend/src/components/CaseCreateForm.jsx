import { useState } from "react";

import apiClient from "../api/client";


const FAILURE_TYPES = [
  {
    value: "soft_decline",
    label: "Soft Decline",
  },
  {
    value: "hard_decline",
    label: "Hard Decline",
  },
  {
    value: "checkout_abandonment",
    label: "Checkout Abandonment",
  },
  {
    value: "mandate_failure",
    label: "Mandate Failure",
  },
  {
    value: "overdue_receivable",
    label: "Overdue Receivable",
  },
];


function CaseCreateForm({ onCreated }) {
  const [customerReference, setCustomerReference] =
    useState("");

  const [amount, setAmount] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");

  const [failureType, setFailureType] =
    useState("soft_decline");

  const [loading, setLoading] =
    useState(false);

  const [error, setError] =
    useState(null);

  const [success, setSuccess] =
    useState(null);


  async function handleSubmit(event) {
    event.preventDefault();

    setError(null);
    setSuccess(null);

    const numericAmount = Number(amount);

    if (!customerReference.trim()) {
      setError(
        "Customer reference is required."
      );
      return;
    }

    if (
      !Number.isFinite(numericAmount) ||
      numericAmount <= 0
    ) {
      setError(
        "Enter a valid amount greater than zero."
      );
      return;
    }

    setLoading(true);

    try {
      const response = await apiClient.post(
        "/cases",
        {
          customer_reference:
            customerReference.trim(),

          amount: numericAmount,
          customer_phone: customerPhone.trim() || null,

          failure_type: failureType,
        }
      );

      const createdCase =
        response.data.case;

      setCustomerReference("");
      setAmount("");
      setCustomerPhone("");
      setFailureType("soft_decline");

      setSuccess(
        `Case ${createdCase.case_id} created successfully.`
      );

      if (onCreated) {
        onCreated();
      }
    } catch (err) {
      const detail =
        err.response?.data?.detail;

      setError(
        typeof detail === "string"
          ? detail
          : "Unable to create recovery case."
      );
    } finally {
      setLoading(false);
    }
  }


  return (
    <section className="mb-8 rounded-2xl border border-gray-200 bg-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
      <div className="border-b border-gray-100 px-6 py-5">
        <h2 className="text-base font-semibold text-gray-950">
          Create Recovery Case
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Add a payment recovery case for immediate processing.
        </p>
      </div>

      <form
        onSubmit={handleSubmit}
        className="p-6"
      >
        <div className="grid gap-5 lg:grid-cols-4">
          <div>
            <label
              htmlFor="customer-reference"
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              Customer Reference
            </label>

            <input
              id="customer-reference"
              type="text"
              value={customerReference}
              onChange={(event) =>
                setCustomerReference(
                  event.target.value
                )
              }
              placeholder="CUSTOMER-001"
              disabled={loading}
              className="w-full rounded-xl border border-gray-300 bg-white px-3.5 py-2.5 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-[#3395ff] focus:ring-2 focus:ring-[#3395ff]/10 disabled:bg-gray-50"
            />
          </div>

          <div>
            <label
              htmlFor="case-amount"
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              Amount
            </label>

            <div className="relative">
              <span className="pointer-events-none absolute inset-y-0 left-3.5 flex items-center text-sm text-gray-400">
                ₹
              </span>

              <input
                id="case-amount"
                type="number"
                min="0.01"
                step="0.01"
                value={amount}
                onChange={(event) =>
                  setAmount(
                    event.target.value
                  )
                }
                placeholder="5000.00"
                disabled={loading}
                className="w-full rounded-xl border border-gray-300 bg-white py-2.5 pl-8 pr-3.5 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-[#3395ff] focus:ring-2 focus:ring-[#3395ff]/10 disabled:bg-gray-50"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="customer-phone"
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              Customer Phone
            </label>

            <input
              id="customer-phone"
              type="text"
              value={customerPhone}
              onChange={(event) =>
                setCustomerPhone(
                  event.target.value
                )
              }
              placeholder="+1234567890"
              disabled={loading}
              className="w-full rounded-xl border border-gray-300 bg-white px-3.5 py-2.5 text-sm text-gray-900 outline-none transition placeholder:text-gray-400 focus:border-[#3395ff] focus:ring-2 focus:ring-[#3395ff]/10 disabled:bg-gray-50"
            />
          </div>

          <div>
            <label
              htmlFor="failure-type"
              className="mb-2 block text-sm font-medium text-gray-700"
            >
              Failure Type
            </label>

            <select
              id="failure-type"
              value={failureType}
              onChange={(event) =>
                setFailureType(
                  event.target.value
                )
              }
              disabled={loading}
              className="w-full rounded-xl border border-gray-300 bg-white px-3.5 py-2.5 text-sm text-gray-900 outline-none transition focus:border-[#3395ff] focus:ring-2 focus:ring-[#3395ff]/10 disabled:bg-gray-50"
            >
              {FAILURE_TYPES.map((type) => (
                <option
                  key={type.value}
                  value={type.value}
                >
                  {type.label}
                </option>
              ))}
            </select>
          </div>
        </div>

        {error && (
          <div className="mt-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3">
            <p className="text-sm font-medium text-red-700">
              {error}
            </p>
          </div>
        )}

        {success && (
          <div className="mt-5 rounded-xl border border-green-200 bg-green-50 px-4 py-3">
            <p className="text-sm font-medium text-green-700">
              {success}
            </p>
          </div>
        )}

        <div className="mt-6 flex justify-end">
          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center justify-center rounded-xl bg-[#3395ff] px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-[#1476d4] focus:outline-none focus:ring-2 focus:ring-[#3395ff]/30 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading
              ? "Creating..."
              : "Create Case"}
          </button>
        </div>
      </form>
    </section>
  );
}


export default CaseCreateForm;