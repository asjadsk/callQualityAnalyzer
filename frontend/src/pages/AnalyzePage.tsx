import { useState } from "react";
import AnalysisDetail from "../components/AnalysisDetail";
import { analyzeCall, analyzeTranscript, exportAnalysis, reprocessAnalysis } from "../services/api";
import type { AnalysisDetail as AnalysisDetailType } from "../types";

const AnalyzePage = () => {
  const [activeTab, setActiveTab] = useState<"audio" | "text">("audio");
  const [textInput, setTextInput] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisDetailType | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

  const handleAnalyze = async () => {
    setLoading(true);
    setError(null);
    try {
      if (activeTab === "text") {
        if (!textInput.trim()) {
          setError("Please paste a transcript.");
          return;
        }
        const res = await analyzeTranscript(textInput.trim());
        setResult(res);
      } else {
        if (!file) {
          setError("Please upload an audio file.");
          return;
        }
        const res = await analyzeCall(file);
        setResult(res);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Analysis failed");
    } finally {
      setLoading(false);
    }
  };

  const handleReprocess = async (analysisId: string) => {
    setActionLoading(true);
    try {
      const res = await reprocessAnalysis(analysisId);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reprocess");
    } finally {
      setActionLoading(false);
    }
  };

  const handleExport = async (analysisId: string) => {
    setActionLoading(true);
    try {
      const res = await exportAnalysis(analysisId);
      const blob = new Blob([JSON.stringify(res, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `analysis-${analysisId}.json`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export");
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="dashboard">
      <div className="card">
        <div className="tab-bar">
          <button
            className={activeTab === "audio" ? "tab active" : "tab"}
            onClick={() => setActiveTab("audio")}
          >
            Upload Audio
          </button>
          <button
            className={activeTab === "text" ? "tab active" : "tab"}
            onClick={() => setActiveTab("text")}
          >
            Paste Transcript
          </button>
        </div>

        {activeTab === "audio" ? (
          <div style={{ marginTop: 12 }}>
            <input
              type="file"
              accept="audio/*"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
          </div>
        ) : (
          <div style={{ marginTop: 12 }}>
            <textarea
              value={textInput}
              onChange={(event) => setTextInput(event.target.value)}
              rows={6}
              placeholder="Paste transcript here"
              style={{ width: "100%", padding: "10px", borderRadius: 6, border: "1px solid #d1d5db" }}
            />
          </div>
        )}

        <div style={{ marginTop: 12 }}>
          <button onClick={handleAnalyze} disabled={loading}>
            {loading ? "Analyzing..." : "Analyze"}
          </button>
        </div>

        {error && <div className="error" style={{ marginTop: 12 }}>{error}</div>}
      </div>

      <AnalysisDetail
        analysis={result}
        loading={loading}
        error={null}
        onReprocess={handleReprocess}
        onExport={handleExport}
        actionLoading={actionLoading}
      />
    </div>
  );
};

export default AnalyzePage;
