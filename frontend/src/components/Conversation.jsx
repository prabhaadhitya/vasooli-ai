import { useEffect, useState } from "react";

import apiClient from "../api/client";


function Conversation({ caseId }) {
  const [conversation, setConversation] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function loadConversation() {
      try {
        const response = await apiClient.get(
          `/cases/${caseId}/conversation`
        );

        setConversation(response.data);
      } catch {
        setError(
          "Unable to load conversation."
        );
      } finally {
        setLoading(false);
      }
    }

    loadConversation();
  }, [caseId]);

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
          Conversation Intelligence
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Customer and agent interaction history.
        </p>
      </div>

      {conversation.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-200 bg-gray-50 p-6 text-center">
          <p className="text-sm font-medium text-gray-600">
            No conversation recorded for this case.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {conversation.map((turn, index) => {
            const isCustomer =
              turn.role === "customer";

            return (
              <div
                key={index}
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
          })}
        </div>
      )}
    </div>
  );
}

export default Conversation;