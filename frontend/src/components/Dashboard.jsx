import { useState } from "react";

import Metrics from "./Metrics";
import CaseList from "./CaseList";
import CaseCreateForm from "./CaseCreateForm";
import GuardrailBacktestConsole from "./GuardrailBacktestConsole";
import CohortPauseBanner from "./CohortPauseBanner";


function Dashboard() {
  const [refreshKey, setRefreshKey] =
    useState(0);
  const [metrics, setMetrics] = useState(null);


  function handleCaseCreated() {
    setRefreshKey((current) =>
      current + 1
    );
  }


  return (
    <div>
      <Metrics
        refreshKey={refreshKey}
        onMetricsLoaded={setMetrics}
      />

      <CaseCreateForm
        onCreated={handleCaseCreated}
      />

      <GuardrailBacktestConsole />

      <CohortPauseBanner metrics={metrics} />

      <CaseList
        refreshKey={refreshKey}
      />
    </div>
  );
}


export default Dashboard;