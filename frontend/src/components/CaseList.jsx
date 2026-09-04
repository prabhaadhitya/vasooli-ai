import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import apiClient from "../api/client";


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


function FailureBadge({ type }) {
  return (
    <span className="inline-flex rounded-full bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-600">
      {formatFailureType(type)}
    </span>
  );
}


function CaseList({ refreshKey = 0 }) {
  const [cases, setCases] =
    useState([]);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState(null);


  useEffect(() => {
    async function loadCases() {
      try {
        setError(null);

        const response =
          await apiClient.get(
            "/cases"
          );

        setCases(response.data);
      } catch {
        setError(
          "Unable to load recovery cases."
        );
      } finally {
        setLoading(false);
      }
    }

    loadCases();
  }, [refreshKey]);


  if (loading && cases.length === 0) {
    return (
      <section>
        <div className="mb-5 h-7 w-52 animate-pulse rounded bg-gray-200" />

        <div className="overflow-hidden rounded-2xl border border-gray-200 bg-white">
          <div className="space-y-4 p-5">
            {[1, 2, 3, 4, 5].map(
              (item) => (
                <div
                  key={item}
                  className="h-12 animate-pulse rounded bg-gray-100"
                />
              )
            )}
          </div>
        </div>
      </section>
    );
  }


  if (error && cases.length === 0) {
    return (
      <section className="rounded-2xl border border-red-200 bg-red-50 p-5">
        <p className="text-sm font-medium text-red-700">
          {error}
        </p>
      </section>
    );
  }


  return (
    <section>
      <div className="mb-5">
        <h2 className="text-xl font-semibold tracking-[-0.02em] text-gray-950">
          Recovery Cases
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Review detected payment recovery opportunities.
        </p>
      </div>

      {cases.length === 0 ? (
        <div className="rounded-2xl border border-gray-200 bg-white p-10 text-center">
          <p className="text-sm font-medium text-gray-700">
            No recovery cases available.
          </p>

          <p className="mt-1 text-sm text-gray-400">
            Create a recovery case or run a recovery batch to populate this view.
          </p>
        </div>
      ) : (
        <div className="overflow-hidden rounded-2xl border border-gray-200 bg-white shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="overflow-x-auto">
            <table className="min-w-full text-left">
              <thead className="border-b border-gray-200 bg-gray-50/70">
                <tr>
                  <th className="px-5 py-3.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Case
                  </th>

                  <th className="px-5 py-3.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Customer
                  </th>

                  <th className="px-5 py-3.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Amount
                  </th>

                  <th className="px-5 py-3.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Failure
                  </th>

                  <th className="px-5 py-3.5 text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Retries
                  </th>

                  <th className="px-5 py-3.5 text-right text-xs font-semibold uppercase tracking-wide text-gray-500">
                    Action
                  </th>
                </tr>
              </thead>

              <tbody className="divide-y divide-gray-100">
                {cases.map(
                  (caseItem) => (
                    <tr
                      key={
                        caseItem.case_id
                      }
                      className="transition-colors hover:bg-gray-50/70"
                    >
                      <td className="whitespace-nowrap px-5 py-4">
                        <Link
                          to={`/cases/${caseItem.case_id}`}
                          className="text-sm font-semibold text-gray-900 hover:text-[#3395ff]"
                        >
                          {
                            caseItem.case_id
                          }
                        </Link>
                      </td>

                      <td className="whitespace-nowrap px-5 py-4 text-sm text-gray-600">
                        {
                          caseItem.customer_reference
                        }
                      </td>

                      <td className="whitespace-nowrap px-5 py-4 text-sm font-medium text-gray-900">
                        {formatAmount(
                          caseItem.amount
                        )}
                      </td>

                      <td className="whitespace-nowrap px-5 py-4">
                        <div className="flex flex-col items-start gap-1.5">
                          <FailureBadge
                            type={
                              caseItem.failure_type
                            }
                          />
                          {caseItem.lifecycle_state === "ESCALATED" && caseItem.reason === "systemic_circuit_breaker_halt" && (
                            <span className="inline-flex items-center rounded-md bg-red-50 px-2 py-1 text-xs font-medium text-red-700 ring-1 ring-inset ring-red-600/10">
                              SYSTEMIC HALT
                            </span>
                          )}
                        </div>
                      </td>

                      <td className="whitespace-nowrap px-5 py-4 text-sm text-gray-600">
                        {
                          caseItem
                            .retry_history
                            ?.count ?? 0
                        }
                      </td>

                      <td className="whitespace-nowrap px-5 py-4 text-right">
                        <Link
                          to={`/cases/${caseItem.case_id}`}
                          className="text-sm font-medium text-[#3395ff] hover:text-[#1476d4]"
                        >
                          View case →
                        </Link>
                      </td>
                    </tr>
                  )
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}


export default CaseList;