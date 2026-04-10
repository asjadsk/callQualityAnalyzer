import { useState } from "react";
import { batchAnalyze, batchAnalyzeFiles } from "../services/api";
import type { BatchReport } from "../types";

type Props = {
  onSelectAnalysis: (analysisId: string) => void;
};

const BatchAnalysisSection = ({ onSelectAnalysis }: Props) => {
  const [mode, setMode] = useState<"text" | "audio">("text");
  const [input, setInput] = useState("");
  const [files, setFiles] = useState<File[]>([]);
  const [report, setReport] = useState<BatchReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async () => {
    setLoading(true);
    setError(null);
    try {
      if (mode === "text") {
        const lines = input
          .split("\n")
          .map((line) => line.trim())
          .filter((line) => line.length > 0);

        if (lines.length === 0) {
          setError("Please enter at least one transcript.");
          return;
        }
        const result = await batchAnalyze(lines);
        setReport(result);
      } else {
        if (files.length === 0) {
          setError("Please upload at least one audio file.");
          return;
        }
        const result = await batchAnalyzeFiles(files);
        setReport(result);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Batch analysis failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="card">
      <h2>Batch Analysis</h2>
      <div className="tab-bar">
        <button
          className={mode === "text" ? "tab active" : "tab"}
          onClick={() => setMode("text")}
        >
          Paste Transcripts
        </button>
        <button
          className={mode === "audio" ? "tab active" : "tab"}
          onClick={() => setMode("audio")}
        >
          Upload Audio
        </button>
      </div>

      {mode === "text" ? (
        <>
          <p className="muted">Enter one transcript per line and submit for batch analysis.</p>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            rows={6}
            placeholder="Transcript 1\nTranscript 2\nTranscript 3"
            style={{ width: "100%", padding: "10px", borderRadius: 6, border: "1px solid #d1d5db" }}
          />
        </>
      ) : (
        <>
          <p className="muted">Upload multiple audio files for batch analysis.</p>
          <input
            type="file"
            multiple
            accept="audio/*"
            onChange={(event) => setFiles(Array.from(event.target.files ?? []))}
          />
        </>
      )}

      <div style={{ marginTop: 12, display: "flex", gap: 8 }}>
        <button onClick={handleSubmit} disabled={loading}>
          {loading ? "Processing..." : "Run Batch"}
        </button>
      </div>

      {error && <div className="error" style={{ marginTop: 12 }}>{error}</div>}

      {report && (
        <div style={{ marginTop: 16 }}>
          <div className="detail-grid">
            <div className="detail-block">
              <h3>Total Calls</h3>
              <p>{report.total_calls}</p>
            </div>
            <div className="detail-block">
              <h3>Avg Score</h3>
              <p>{report.avg_score}</p>
            </div>
            <div className="detail-block">
              <h3>High Risk Calls</h3>
              <p>{report.high_risk_calls}</p>
            </div>
          </div>

          <div className="detail-grid" style={{ marginTop: 16 }}>
            <div className="detail-block">
              <h3>Issue Type Distribution</h3>
              <ul className="score-list">
                {Object.entries(report.issue_type_distribution).map(([key, value]) => (
                  <li key={key} className="score-item">
                    {key}: {value}
                  </li>
                ))}
              </ul>
            </div>
            <div className="detail-block">
              <h3>Sentiment Distribution</h3>
              <ul className="score-list">
                {Object.entries(report.sentiment_distribution).map(([key, value]) => (
                  <li key={key} className="score-item">
                    {key}: {value}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div style={{ marginTop: 16 }}>
            <h3>Batch Items</h3>
            <table className="table">
              <thead>
                <tr>
                  <th>Analysis ID</th>
                  <th>Score</th>
                  <th>Issue Type</th>
                  <th>Sentiment</th>
                  <th>Risk</th>
                </tr>
              </thead>
              <tbody>
                {report.items.map((item) => (
                  <tr
                    key={item.analysis_id}
                    onClick={() => onSelectAnalysis(item.analysis_id)}
                    style={{ cursor: "pointer" }}
                  >
                    <td>{item.analysis_id}</td>
                    <td>{item.score}</td>
                    <td>{item.issue_type ?? "-"}</td>
                    <td>{item.customer_sentiment ?? "-"}</td>
                    <td>{item.risk_level ?? "-"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};

export default BatchAnalysisSection;
