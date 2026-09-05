import { useEffect, useState } from "react";

import apiClient from "../api/client";


function Metrics({ refreshKey = 0, onMetricsLoaded }) {
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);


  useEffect(() => {
    async function loadMetrics() {
      try {
        setError(null);

        const response = await apiClient.get(
          "/metrics"
        );

        setMetrics(response.data);
        if (onMetricsLoaded) {
          onMetricsLoaded(response.data);
        }
      } catch {
        setError(
          "Unable to load recovery metrics."
        );
      } finally {
        setLoading(false);
      }
    }

    loadMetrics();

    // Payment recovery can happen from the conversation view while this
    // dashboard remains mounted. Poll for fresh server-side metrics so the
    // financial cards update without a manual page refresh.
    const intervalId = window.setInterval(
      loadMetrics,
      5000
    );

    return () => {
      window.clearInterval(intervalId);
    };
  }, [refreshKey]);


  if (loading && !metrics) {
    return (
      <section className="mb-8">
        <div className="mb-5 h-7 w-48 animate-pulse rounded bg-gray-200" />

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          {[1, 2, 3, 4, 5].map((item) => (
            <div
              key={item}
              className="h-32 animate-pulse rounded-2xl border border-gray-200 bg-white"
            />
          ))}
        </div>
      </section>
    );
  }


  if (error && !metrics) {
    return (
      <section className="mb-8 rounded-2xl border border-red-200 bg-red-50 p-5">
        <p className="text-sm font-medium text-red-700">
          {error}
        </p>
      </section>
    );
  }


  if (!metrics) {
    return null;
  }


  const cards = [
    {
      label: "Total Cases",
      value: Number(
        metrics.total_cases ?? 0
      ).toLocaleString("en-IN"),
      description: "Recovery cases detected",
    },
    {
      label: "Amount at Risk",
      value: `₹${Number(
        metrics.total_amount_at_risk ?? 0
      ).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
      })}`,
      description: "Total outstanding value",
    },
    {
      label: "Amount Recovered",
      value: `₹${Number(
        metrics.total_amount_recovered ?? 0
      ).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
      })}`,
      description: "Successfully recovered",
    },
    {
      label: "Revenue Restrained",
      value: `₹${Number(
        metrics.total_amount_restrained ?? 0
      ).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
      })}`,
      description: (metrics.total_amount_at_risk ?? 0) > 0 
        ? `${((Number(metrics.total_amount_restrained ?? 0) / Number(metrics.total_amount_at_risk)) * 100).toFixed(1)}% of total risk deliberately blocked` 
        : "Deliberately blocked by guardrails",
    },
    {
      label: "Recovery Rate",
      value: `${Number(
        metrics.recovery_rate ?? 0
      ).toFixed(2)}%`,
      description: "Overall recovery performance",
    },
  ];


  return (
    <section className="mb-10">
      <div className="mb-5">
        <h1 className="text-2xl font-semibold tracking-tight text-gray-950 sm:text-3xl">
          Recovery Overview
        </h1>

        <p className="mt-1 text-sm text-gray-500">
          Monitor payment recovery performance across your cases.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
        {cards.map((card) => (
          <div
            key={card.label}
            className="rounded-2xl border border-gray-200 bg-white p-5 shadow-[0_1px_2px_rgba(0,0,0,0.03)] transition-shadow hover:shadow-[0_4px_16px_rgba(0,0,0,0.06)]"
          >
            <p className="text-sm font-medium text-gray-500">
              {card.label}
            </p>

            <p className="mt-3 text-2xl font-semibold tracking-tight text-gray-950">
              {card.value}
            </p>

            <p className="mt-2 text-xs text-gray-400">
              {card.description}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}


export default Metrics;