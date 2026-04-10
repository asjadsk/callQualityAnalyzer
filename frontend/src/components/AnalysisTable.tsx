import type { AnalysisSummary } from "../types";

type Props = {
  items: AnalysisSummary[];
  selectedId?: string | null;
  onSelect: (analysisId: string) => void;
};

const formatBoolean = (value?: boolean | null) => {
  if (value === true) return "Yes";
  if (value === false) return "No";
  return "-";
};

const AnalysisTable = ({ items, selectedId, onSelect }: Props) => {
  return (
    <table className="table">
      <thead>
        <tr>
          <th>Analysis ID</th>
          <th>Timestamp</th>
          <th>Score</th>
          <th>Issue Type</th>
          <th>Sentiment</th>
          <th>Call Context</th>
        </tr>
      </thead>
      <tbody>
        {items.map((item) => (
          <tr
            key={item.analysis_id}
            className={selectedId === item.analysis_id ? "selected" : ""}
            onClick={() => onSelect(item.analysis_id)}
            style={{ cursor: "pointer" }}
          >
            <td>{item.analysis_id}</td>
            <td>{new Date(item.timestamp).toLocaleString()}</td>
            <td>{item.score}</td>
            <td>{item.issue_type ?? "-"}</td>
            <td>{item.customer_sentiment ?? "-"}</td>
            <td>{formatBoolean(item.call_context_detected)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
};

export default AnalysisTable;
