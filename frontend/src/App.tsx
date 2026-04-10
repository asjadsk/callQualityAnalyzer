import { useState } from "react";
import AnalyzePage from "./pages/AnalyzePage";
import BatchPage from "./pages/BatchPage";
import HistoryPage from "./pages/HistoryPage";

const App = () => {
  const [page, setPage] = useState<"analyze" | "batch" | "history">("history");

  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>BPO Call Review Dashboard</h1>
          <p>Internal tool to review analysis results</p>
        </div>
        <nav className="nav">
          <button
            className={page === "analyze" ? "nav-button active" : "nav-button"}
            onClick={() => setPage("analyze")}
          >
            Analyze
          </button>
          <button
            className={page === "batch" ? "nav-button active" : "nav-button"}
            onClick={() => setPage("batch")}
          >
            Batch Analyze
          </button>
          <button
            className={page === "history" ? "nav-button active" : "nav-button"}
            onClick={() => setPage("history")}
          >
            History
          </button>
        </nav>
      </header>
      <main className="app-main">
        {page === "analyze" && <AnalyzePage />}
        {page === "batch" && <BatchPage />}
        {page === "history" && <HistoryPage />}
      </main>
    </div>
  );
};

export default App;
