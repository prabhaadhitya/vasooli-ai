import { useEffect, useState } from "react";

import apiClient from "../api/client";


function formatEventName(value) {
  if (!value) {
    return "Recovery event";
  }

  return value
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    );
}


function Timeline({ caseId }) {
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    async function loadTimeline() {
      try {
        const response = await apiClient.get(
          `/cases/${caseId}/timeline`
        );

        setEvents(response.data);
      } catch {
        setError(
          "Unable to load recovery timeline."
        );
      } finally {
        setLoading(false);
      }
    }

    loadTimeline();
  }, [caseId]);

  if (loading) {
    return (
      <div>
        <div className="h-5 w-48 animate-pulse rounded bg-gray-200" />
        <div className="mt-6 space-y-6">
          <div className="h-16 animate-pulse rounded bg-gray-100" />
          <div className="h-16 animate-pulse rounded bg-gray-100" />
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
          Agent Decision Timeline
        </h2>

        <p className="mt-1 text-sm text-gray-500">
          Recovery lifecycle events for this case.
        </p>
      </div>

      {events.length === 0 ? (
        <div className="rounded-xl border border-dashed border-gray-200 bg-gray-50 p-6 text-center">
          <p className="text-sm font-medium text-gray-600">
            No recovery events recorded for this case.
          </p>
        </div>
      ) : (
        <div className="relative ml-2">
          <div className="absolute bottom-2 left-1.75 top-2 w-px bg-gray-200" />

          <div className="space-y-7">
            {events.map((event, index) => (
              <div
                key={event.id ?? index}
                className="relative flex gap-4"
              >
                <div className="relative z-10 mt-1 h-4 w-4 shrink-0 rounded-full border-4 border-white bg-[#3395ff] shadow-sm" />

                <div className="min-w-0 flex-1">
                  <div className="flex flex-col justify-between gap-1 sm:flex-row sm:items-start">
                    <h3 className="text-sm font-semibold text-gray-900">
                      {formatEventName(
                        event.event
                      )}
                    </h3>

                    {event.created_at && (
                      <time className="text-xs text-gray-400">
                        {new Date(
                          event.created_at
                        ).toLocaleString("en-IN")}
                      </time>
                    )}
                  </div>

                  <p className="mt-1 text-xs font-medium text-gray-500">
                    {event.from_state}
                    {" → "}
                    {event.to_state}
                  </p>

                  <p className="mt-2 text-sm leading-6 text-gray-600">
                    {event.reason}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export default Timeline;