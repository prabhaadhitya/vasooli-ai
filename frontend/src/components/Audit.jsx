import { useEffect, useState } from "react";

import apiClient from "../api/client";


function formatLabel(value) {
  if (!value) {
    return "";
  }

  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    );
}


function Audit({ caseId }) {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function loadAudit() {
      try {
        const response = await apiClient.get(
          `/cases/${caseId}/audit`
        );

        setLogs(response.data);
      } catch {
        setError(
          "Unable to load audit information."
        );
      } finally {
        setLoading(false);
      }
    }

    loadAudit();
  }, [caseId]);

  if (loading) {
    return (
      <div>
        <div className="h-5 w-24 animate-pulse rounded bg-gray-200" />
        <div className="mt-5 h-32 animate-pulse rounded-xl bg-gray-100" />
      </div>
    );
  }

  if (error) {
    return (
      <p className="text-sm text-red-600">
        {error}
      </p>
    );
  }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-base font-semibold text-gray-950">
          Audit
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Recorded decisions and recovery actions.
        </p>
      </div>

      {logs.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-200 bg-gray-50 p-6 text-center">
          <p className="text-sm font-medium text-gray-600">
            No audit records recorded for this case.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {logs.map((log, index) => (
            <article
              key={log.id ?? index}
              className="rounded-xl border border-gray-100 bg-gray-50/70 p-5"
            >
              <div className="grid gap-x-8 gap-y-4 sm:grid-cols-2">
                {log.diagnosis_result && (
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                      Diagnosis
                    </p>

                    <p className="mt-1 text-sm font-semibold text-gray-900">
                      {formatLabel(
                        log.diagnosis_result
                      )}
                    </p>
                  </div>
                )}

                {log.customer_intent && (
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                      Customer Intent
                    </p>

                    <p className="mt-1 text-sm font-semibold text-gray-900">
                      {formatLabel(
                        log.customer_intent
                      )}
                    </p>
                  </div>
                )}

                {log.intent_confidence !== null &&
                  log.intent_confidence !== undefined && (
                    <div>
                      <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                        Intent Confidence
                      </p>

                      <p className="mt-1 text-sm font-semibold text-gray-900">
                        {(
                          Number(
                            log.intent_confidence
                          ) * 100
                        ).toFixed(1)}
                        %
                      </p>
                    </div>
                  )}

                {log.routing_decision && (
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                      Routing Decision
                    </p>

                    <p className="mt-1 text-sm font-semibold text-gray-900">
                      {formatLabel(
                        log.routing_decision
                      )}
                    </p>
                  </div>
                )}

                {log.routing_rule_triggered && (
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                      Routing Rule
                    </p>

                    <p className="mt-1 text-sm font-semibold text-gray-900">
                      {formatLabel(
                        log.routing_rule_triggered
                      )}
                    </p>
                  </div>
                )}

                {log.action_taken && (
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                      Action
                    </p>

                    <p className="mt-1 text-sm font-semibold text-gray-900">
                      {formatLabel(
                        log.action_taken
                      )}
                    </p>
                  </div>
                )}

                {log.action_outcome && (
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                      Action Outcome
                    </p>

                    <p className="mt-1 text-sm font-semibold text-gray-900">
                      {formatLabel(
                        log.action_outcome
                      )}
                    </p>
                  </div>
                )}
              </div>

              {log.diagnosis_reasoning && (
                <div className="mt-5 border-t border-gray-200 pt-4">
                  <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
                    Diagnosis Reasoning
                  </p>

                  <p className="mt-1 text-sm leading-6 text-gray-600">
                    {log.diagnosis_reasoning}
                  </p>
                </div>
              )}
            </article>
          ))}
        </div>
      )}
    </div>
  );
}

export default Audit;