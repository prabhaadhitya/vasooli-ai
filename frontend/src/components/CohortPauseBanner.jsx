function CohortPauseBanner({ metrics }) {
  const systemicHalt = metrics?.restraint_breakdown?.systemic_circuit_breaker_halt;

  if (!systemicHalt || systemicHalt.count <= 0) {
    return null;
  }

  const formatCurrency = (amount) => {
    return new Intl.NumberFormat("en-IN", {
      style: "currency",
      currency: "INR",
      minimumFractionDigits: 2,
    }).format(amount);
  };

  return (
    <div className="mb-8 rounded-2xl border-2 border-red-300 bg-red-50 p-6 shadow-sm">
      <div className="flex items-start sm:items-center">
        <div className="flex-shrink-0">
          <svg className="h-8 w-8 text-red-600" fill="none" viewBox="0 0 24 24" strokeWidth="1.5" stroke="currentColor" aria-hidden="true">
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <div className="ml-4 flex-1">
          <h3 className="text-lg font-bold text-red-900">
            Systemic Failure / Cohort Pause Detected
          </h3>
          <div className="mt-2 text-sm text-red-800">
            <p className="font-medium">
              A probable systemic issue is affecting multiple customers and automated recovery has been paused for those cases.
            </p>
            <ul className="mt-3 flex flex-col space-y-2 sm:flex-row sm:space-y-0 sm:space-x-6">
              <li className="flex items-center">
                <span className="font-semibold text-red-900 mr-2">Affected Cases:</span>
                <span className="rounded bg-red-100 px-2 py-0.5 font-bold text-red-900">{systemicHalt.count}</span>
              </li>
              <li className="flex items-center">
                <span className="font-semibold text-red-900 mr-2">Restrained Amount:</span>
                <span className="rounded bg-red-100 px-2 py-0.5 font-bold text-red-900">{formatCurrency(systemicHalt.amount)}</span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}

export default CohortPauseBanner;
