import { useEffect, useState } from "react";

import apiClient from "../api/client";


function formatLabel(value) {
  if (
    value === null ||
    value === undefined
  ) {
    return "Unknown";
  }

  if (typeof value === "object") {
    if (
      typeof value.value === "string"
    ) {
      return formatLabel(value.value);
    }

    if (
      typeof value.name === "string"
    ) {
      return formatLabel(value.name);
    }

    return "Unknown";
  }

  return String(value)
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    );
}


function Conversation({ caseId }) {
  const [conversation, setConversation] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState("");
  const [lastResult, setLastResult] = useState(null);
  const [refreshKey, setRefreshKey] = useState(0);


  useEffect(() => {
    let cancelled = false;

    async function loadConversation() {
      try {
        const response = await apiClient.get(
          `/cases/${caseId}/conversation`
        );

        if (cancelled) {
          return;
        }

        setConversation(response.data);
        setError(null);

      } catch {
        if (cancelled) {
          return;
        }

        setError(
          "Unable to load conversation."
        );

      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    loadConversation();

    return () => {
      cancelled = true;
    };
  }, [caseId, refreshKey]);


  async function handleSubmit(event) {
    event.preventDefault();

    const trimmedMessage =
      message.trim();

    if (
      !trimmedMessage ||
      sending
    ) {
      return;
    }

    setSending(true);
    setError(null);

    try {
      const response =
        await apiClient.post(
          `/cases/${caseId}/conversation`,
          {
            message: trimmedMessage,
            customer_consented: false,
          }
        );

      setMessage("");

      setLastResult(
        response.data
      );

      /*
       * Trigger the effect to reload the
       * conversation from the backend.
       */
      setRefreshKey(
        (current) => current + 1
      );

    } catch (err) {
      const detail =
        err?.response?.data?.detail;

      setError(
        detail ||
        "Unable to send conversation message."
      );

    } finally {
      setSending(false);
    }
  }


  if (loading) {
    return (
      <div>
        <div className="h-5 w-56 animate-pulse rounded bg-gray-200" />

        <div className="mt-5 space-y-3">
          <div className="h-20 animate-pulse rounded-xl bg-gray-100" />
          <div className="h-20 animate-pulse rounded-xl bg-gray-100" />
        </div>
      </div>
    );
  }


  return (
    <div>
      <div className="mb-6">
        <h2 className="text-base font-semibold text-gray-950">
          Conversation Intelligence
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Customer and agent interaction history.
        </p>
      </div>


      {conversation.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-200 bg-gray-50 p-6 text-center">
          <p className="text-sm font-medium text-gray-600">
            No conversation recorded for this case yet.
          </p>

          <p className="mt-1 text-sm text-gray-400">
            Send a message below to start the recovery conversation.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {conversation.map(
            (turn, index) => {

              const isCustomer =
                turn.role === "customer";

              return (
                <div
                  key={`${turn.role}-${index}`}
                  className={`flex ${
                    isCustomer
                      ? "justify-start"
                      : "justify-end"
                  }`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 sm:max-w-[70%] ${
                      isCustomer
                        ? "bg-gray-100 text-gray-800"
                        : "bg-[#3395ff] text-white"
                    }`}
                  >
                    <p
                      className={`mb-1 text-xs font-semibold ${
                        isCustomer
                          ? "text-gray-500"
                          : "text-blue-100"
                      }`}
                    >
                      {isCustomer
                        ? "Customer"
                        : "Vasooli AI"}
                    </p>

                    <p className="text-sm leading-6">
                      {turn.content}
                    </p>
                  </div>
                </div>
              );
            }
          )}
        </div>
      )}


      {lastResult && (
        <div className="mt-6 rounded-xl border border-blue-100 bg-blue-50 p-4">
          <div className="flex flex-wrap gap-2">
            <span className="rounded-full bg-white px-2.5 py-1 text-xs font-medium text-gray-600">
              Intent:{" "}
              {formatLabel(
                lastResult.intent?.intent
              )}
            </span>

            <span className="rounded-full bg-white px-2.5 py-1 text-xs font-medium text-gray-600">
              Action:{" "}
              {formatLabel(
                lastResult.action
              )}
            </span>

            <span className="rounded-full bg-white px-2.5 py-1 text-xs font-medium text-gray-600">
              State:{" "}
              {formatLabel(
                lastResult.state
              )}
            </span>
          </div>

          {lastResult.execution_result && (
            <div className="mt-3 text-xs text-gray-600">
              <span className="font-semibold">
                Execution:
              </span>{" "}
              {formatLabel(
                lastResult
                  .execution_result
                  .status
              )}

              {lastResult
                .execution_result
                .payment_url && (
                <div className="mt-2">
                  <a
                    href={
                      lastResult
                        .execution_result
                        .payment_url
                    }
                    target="_blank"
                    rel="noreferrer"
                    className="font-medium text-[#3395ff] hover:text-[#1476d4]"
                  >
                    Open payment link →
                  </a>
                </div>
              )}
            </div>
          )}
        </div>
      )}


      {error && (
        <div className="mt-4 rounded-xl border border-red-200 bg-red-50 p-4">
          <p className="text-sm font-medium text-red-700">
            {error}
          </p>
        </div>
      )}


      <form
        onSubmit={handleSubmit}
        className="mt-6"
      >
        <label
          htmlFor="conversation-message"
          className="mb-2 block text-sm font-medium text-gray-700"
        >
          Send customer message
        </label>

        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            id="conversation-message"
            type="text"
            value={message}
            onChange={(event) =>
              setMessage(
                event.target.value
              )
            }
            placeholder="Example: I can pay now"
            disabled={sending}
            className="min-w-0 flex-1 rounded-xl border border-gray-200 bg-white px-4 py-3 text-sm text-gray-900 outline-none transition focus:border-[#3395ff] focus:ring-2 focus:ring-blue-100 disabled:bg-gray-50"
          />

          <button
            type="submit"
            disabled={
              sending ||
              !message.trim()
            }
            className="rounded-xl bg-[#3395ff] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#1476d4] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {sending
              ? "Sending..."
              : "Send message"}
          </button>
        </div>

        <p className="mt-2 text-xs text-gray-400">
          Customer-facing actions remain protected by the existing recovery guardrails.
        </p>
      </form>
    </div>
  );
}


export default Conversation;