import {
  BrowserRouter,
  Routes,
  Route,
  NavLink,
} from "react-router-dom";

import Dashboard from "./components/Dashboard";
import CaseDetail from "./components/CaseDetail";


function App() {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-[#f7f8fa] text-[#171717]">
        <header className="border-b border-[#e5e7eb] bg-white">
          <div className="mx-auto flex max-w-360 items-center justify-between px-6 py-4 lg:px-8">
            <NavLink
              to="/"
              className="flex items-center gap-3"
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#3395ff] text-sm font-bold text-white">
                V
              </div>

              <div>
                <div className="text-base font-semibold tracking-[-0.01em]">
                  Vasooli AI
                </div>

                <div className="text-xs text-[#6b7280]">
                  Revenue Recovery
                </div>
              </div>
            </NavLink>

            <div className="hidden text-sm text-[#6b7280] sm:block">
              Recovery Operations
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-360 px-6 py-8 lg:px-8 lg:py-10">
          <Routes>
            <Route
              path="/"
              element={<Dashboard />}
            />

            <Route
              path="/cases/:caseId"
              element={<CaseDetail />}
            />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;