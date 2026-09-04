import { useState } from "react";
import apiClient from "../api/client";

function GuardrailBacktestConsole() {
  const [threshold, setThreshold] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

  const handleSimulate = async () => {
    if (threshold === "" || isNaN(Number(threshold))) {
      setError("Please enter a valid numeric threshold.");
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const response = await apiClient.post("/guardrails/backtest", {
        high_value_threshold: Number(threshold),
      });
      setResult(response.data);
    } catch (err) {
      if (err.response?.status === 404) {
        setError("No completed batch available for backtesting.");
      } else if (err.response?.status === 422) {
        setError("Invalid threshold provided.");
      } else {
        setError("An unexpected error occurred during backtesting.");
      }
    } finally {
      setLoading(false);
    }
  };

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      maximumFractionDigits: 0,
    }).format(amount);
  };

  return (
    <section className="mb-8 rounded-2xl border border-gray-200 bg-white p-5 shadow-sm">
      <h2 className="mb-1 text-lg font-semibold text-gray-900">
        Guardrail Policy Preview
      </h2>
      <p className="mb-4 text-sm text-gray-500">
        This is a read-only policy simulation. It does not change live guardrails or contact customers.
      </p>

      <div className="mb-6 flex items-center space-x-4">
        <div>
          <label
            htmlFor="threshold"
            className="mb-1 block text-sm font-medium text-gray-700"
          >
            Proposed High-Value Threshold (₹)
          </label>
          <input
            type="number"
            id="threshold"
            value={threshold}
            onChange={(e) => setThreshold(e.target.value)}
            min="0"
            className="block w-48 rounded-lg border-gray-300 shadow-sm focus:border-indigo-500 focus:ring-indigo-500 sm:text-sm"
            placeholder="e.g. 10000"
          />
        </div>
        <div className="pt-6">
          <button
            onClick={handleSimulate}
            disabled={loading}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50"
          >
            {loading ? "Simulating..." : "Run Simulation"}
          </button>
        </div>
      </div>

      {error && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">
          {error}
        </div>
      )}

      {result && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-gray-100 bg-gray-50 p-4">
              <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
                Released Opportunity
              </div>
              <div className="text-2xl font-semibold text-gray-900">
                {formatCurrency(result.flipped_to_allowed_amount)}
              </div>
              <div className="mt-1 text-sm text-gray-600">
                {result.flipped_to_allowed.length} cases flipped to allowed
              </div>
            </div>

            <div className="rounded-xl border border-gray-100 bg-gray-50 p-4">
              <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
                Newly Restrained
              </div>
              <div className="text-2xl font-semibold text-gray-900">
                {formatCurrency(result.flipped_to_restrained_amount)}
              </div>
              <div className="mt-1 text-sm text-gray-600">
                {result.flipped_to_restrained.length} cases flipped to restrained
              </div>
            </div>

            <div className="rounded-xl border border-gray-100 bg-gray-50 p-4">
              <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
                Projected Restrained
              </div>
              <div className="text-2xl font-semibold text-gray-900">
                {formatCurrency(result.financial_impact.total_amount_restrained)}
              </div>
            </div>

            <div className="rounded-xl border border-gray-100 bg-gray-50 p-4">
              <div className="mb-1 text-xs font-medium uppercase tracking-wider text-gray-500">
                Projected Unresolved
              </div>
              <div className="text-2xl font-semibold text-gray-900">
                {formatCurrency(result.financial_impact.total_amount_unresolved)}
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between rounded-lg bg-gray-50 px-4 py-3 text-sm">
            <div className="flex items-center space-x-6">
              <div>
                <span className="font-medium text-gray-700">Recovered Amount: </span>
                <span className="text-gray-900">{formatCurrency(result.financial_impact.total_amount_recovered)} (Unchanged)</span>
              </div>
              <div>
                <span className="font-medium text-gray-700">Total at Risk: </span>
                <span className="text-gray-900">{formatCurrency(result.financial_impact.total_amount_at_risk)}</span>
              </div>
            </div>
            
            <div className="flex items-center">
              <span className="mr-2 font-medium text-gray-700">Reconciliation:</span>
              {result.reconciliation_valid ? (
                <span className="inline-flex items-center rounded-full bg-green-100 px-2.5 py-0.5 text-xs font-medium text-green-800">
                  Valid
                </span>
              ) : (
                <span className="inline-flex items-center rounded-full bg-red-100 px-2.5 py-0.5 text-xs font-medium text-red-800">
                  Mismatch
                </span>
              )}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

export default GuardrailBacktestConsole;
