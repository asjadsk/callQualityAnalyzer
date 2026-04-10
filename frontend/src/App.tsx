import Dashboard from "./pages/Dashboard";

const App = () => {
  return (
    <div className="app-shell">
      <header className="app-header">
        <div>
          <h1>BPO Call Review Dashboard</h1>
          <p>Internal tool to review analysis results</p>
        </div>
      </header>
      <main className="app-main">
        <Dashboard />
      </main>
    </div>
  );
};

export default App;
