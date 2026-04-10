import type { AnalysisDetail } from "../types";

type Props = {
  analysis?: AnalysisDetail | null;
  loading: boolean;
  error?: string | null;
  onReprocess?: (analysisId: string) => void;
  onExport?: (analysisId: string) => void;
  actionLoading?: boolean;
};

const formatBoolean = (value?: boolean | null) => {
  if (value === true) return "Yes";
  if (value === false) return "No";
  return "-";
};

const AnalysisDetail = ({ analysis, loading, error, onReprocess, onExport, actionLoading }: Props) => {
  if (loading) {
    return <div className="card">Loading analysis details...</div>;
  }

  if (error) {
    return <div className="card error">{error}</div>;
  }

  if (!analysis) {
    return <div className="card muted">Select a record to see details.</div>;
  }

  const analysisIssueType = analysis.analysis?.issue_type ?? analysis.issue_type ?? "-";
  const analysisSentiment =
    analysis.analysis?.customer_sentiment ?? analysis.customer_sentiment ?? "-";
  const analysisContext =
    analysis.analysis?.call_context_detected ?? analysis.call_context_detected ?? null;

  return (
    <div className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h2>Analysis Detail</h2>
        {analysis ? (
          <div style={{ display: "flex", gap: 8 }}>
            {onReprocess && (
              <button onClick={() => onReprocess(analysis.analysis_id)} disabled={actionLoading}>
                {actionLoading ? "Working..." : "Reprocess"}
              </button>
            )}
            {onExport && (
              <button onClick={() => onExport(analysis.analysis_id)} disabled={actionLoading}>
                Export JSON
              </button>
            )}
          </div>
        ) : null}
      </div>
      <div className="detail-grid">
        <div className="detail-block">
          <h3>Overview</h3>
          <p><strong>Score:</strong> {analysis.score}</p>
          <p><strong>Score Note:</strong> {analysis.score_note ?? "-"}</p>
          <p><strong>Issue Type:</strong> {analysisIssueType}</p>
          <p><strong>Sentiment:</strong> {analysisSentiment}</p>
          <p><strong>Call Context:</strong> {formatBoolean(analysisContext)}</p>
        </div>
        <div className="detail-block">
          <h3>Storage</h3>
          <p><strong>Input Type:</strong> {analysis.input_type}</p>
          <p><strong>Raw Transcript:</strong> {analysis.raw_transcript_path ?? "-"}</p>
          <p><strong>Clean Transcript:</strong> {analysis.clean_transcript_path ?? "-"}</p>
          {analysis.raw_audio_path ? (
            <p><strong>Audio Path:</strong> {analysis.raw_audio_path}</p>
          ) : null}
        </div>
      </div>

      <div className="detail-grid" style={{ marginTop: 16 }}>
        <div className="detail-block">
          <h3>Transcript (Raw)</h3>
          {analysis.transcript ? (
            <div className="transcript-box">{analysis.transcript}</div>
          ) : (
            <p className="muted">Raw transcript not returned by API.</p>
          )}
        </div>
        <div className="detail-block">
          <h3>Transcript (Clean)</h3>
          {analysis.transcript_clean ? (
            <div className="transcript-box">{analysis.transcript_clean}</div>
          ) : (
            <p className="muted">Clean transcript not returned by API.</p>
          )}
        </div>
      </div>

      <div style={{ marginTop: 16 }}>
        <h3>Score Breakdown</h3>
        {analysis.score_breakdown?.items?.length ? (
          <ul className="score-list">
            {analysis.score_breakdown.items.map((item) => (
              <li key={item.rule} className="score-item">
                <strong>{item.rule}</strong>: {item.points} — {item.reason}
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted">Score breakdown not returned by API.</p>
        )}
      </div>

      {analysis.insights && (
        <div style={{ marginTop: 16 }}>
          <h3>Insights</h3>
          <div className="detail-grid">
            <div className="detail-block">
              <h3>Summary</h3>
              <p>{analysis.insights.summary ?? "-"}</p>
            </div>
            <div className="detail-block">
              <h3>Risk Flag</h3>
              <p>
                <strong>{analysis.insights.risk_flag?.level ?? "-"}</strong> —{" "}
                {analysis.insights.risk_flag?.reason ?? "-"}
              </p>
            </div>
          </div>
          <div style={{ marginTop: 8 }}>
            <h3>Coaching Feedback</h3>
            {analysis.insights.coaching_feedback?.length ? (
              <ul className="score-list">
                {analysis.insights.coaching_feedback.map((item, index) => (
                  <li key={`${item}-${index}`} className="score-item">
                    {item}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted">No coaching feedback.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

export default AnalysisDetail;
