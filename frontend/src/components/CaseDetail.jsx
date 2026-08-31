import { Link, useParams } from "react-router-dom";
import { useEffect, useState } from "react";

import apiClient from "../api/client";
import Conversation from "./Conversation";
import Timeline from "./Timeline";
import Audit from "./Audit";


function formatAmount(amount) {
  return `₹${Number(amount).toLocaleString("en-IN", {
    minimumFractionDigits: 2,
  })}`;
}


function formatFailureType(value) {
  if (!value) {
    return "Unknown";
  }

  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    );
}


function CaseDetail() {
  const { caseId } = useParams();

  const [caseData, setCaseData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function loadCase() {
      try {
        const response = await apiClient.get(
          `/cases/${caseId}`
        );

        setCaseData(response.data);
      } catch {
        setError(
          "Unable to load this recovery case."
        );
      } finally {
        setLoading(false);
      }
    }

    loadCase();
  }, [caseId]);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-5 w-32 animate-pulse rounded bg-gray-200" />

        <div className="h-10 w-72 animate-pulse rounded bg-gray-200" />

        <div className="h-48 animate-pulse rounded-2xl border border-gray-200 bg-white" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-2xl border border-red-200 bg-red-50 p-6">
        <Link
          to="/"
          className="text-sm font-medium text-[#3395ff]"
        >
          ← Back to Cases
        </Link>

        <h1 className="mt-6 text-2xl font-semibold text-gray-950">
          Case unavailable
        </h1>

        <p className="mt-2 text-sm text-red-700">
          {error}
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}

      <div>
        <Link
          to="/"
          className="text-sm font-medium text-gray-500 transition-colors hover:text-[#3395ff]"
        >
          ← Back to Cases
        </Link>

        <div className="mt-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="text-sm font-medium text-gray-500">
              Recovery Case
            </p>

            <h1 className="mt-1 text-3xl font-semibold tracking-[-0.03em] text-gray-950">
              {caseData.case_id}
            </h1>
          </div>

          <span className="inline-flex w-fit rounded-full bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-700">
            {formatFailureType(
              caseData.failure_type
            )}
          </span>
        </div>
      </div>

      {/* Case summary */}

      <section className="rounded-2xl border border-gray-200 bg-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <div className="border-b border-gray-100 px-6 py-5">
          <h2 className="text-base font-semibold text-gray-950">
            Case Information
          </h2>

          <p className="mt-1 text-sm text-gray-500">
            Payment and recovery details for this case.
          </p>
        </div>

        <div className="grid gap-px bg-gray-100 sm:grid-cols-2 lg:grid-cols-4">
          <div className="bg-white p-6">
            <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
              Customer
            </p>

            <p className="mt-2 text-sm font-semibold text-gray-900">
              {caseData.customer_reference}
            </p>
          </div>

          <div className="bg-white p-6">
            <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
              Amount
            </p>

            <p className="mt-2 text-xl font-semibold tracking-[-0.02em] text-gray-950">
              {formatAmount(caseData.amount)}
            </p>
          </div>

          <div className="bg-white p-6">
            <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
              Retry Count
            </p>

            <p className="mt-2 text-xl font-semibold text-gray-950">
              {caseData.retry_history?.count ?? 0}
            </p>
          </div>

          <div className="bg-white p-6">
            <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
              Created
            </p>

            <p className="mt-2 text-sm font-medium text-gray-900">
              {new Date(
                caseData.timestamp
              ).toLocaleString("en-IN")}
            </p>
          </div>
        </div>
      </section>

      {/* Conversation */}

      <section className="rounded-2xl border border-gray-200 bg-white p-6 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <Conversation caseId={caseId} />
      </section>

      {/* Timeline */}

      <section className="rounded-2xl border border-gray-200 bg-white p-6 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <Timeline caseId={caseId} />
      </section>

      {/* Audit */}

      <section className="rounded-2xl border border-gray-200 bg-white p-6 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <Audit caseId={caseId} />
      </section>
    </div>
  );
}

export default CaseDetail;