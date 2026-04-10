type Filters = {
  issueType: string;
  sentiment: string;
  minScore: string;
};

type Props = {
  filters: Filters;
  onChange: (next: Filters) => void;
};

const issueOptions = ["", "billing", "technical", "account", "order_delivery", "cancellation", "general"];
const sentimentOptions = ["", "positive", "neutral", "negative"];

const FiltersBar = ({ filters, onChange }: Props) => {
  return (
    <div className="filters-grid">
      <div>
        <label htmlFor="issueType">Issue Type</label>
        <select
          id="issueType"
          value={filters.issueType}
          onChange={(event) => onChange({ ...filters, issueType: event.target.value })}
        >
          {issueOptions.map((option) => (
            <option key={option || "all"} value={option}>
              {option ? option.replace("_", " ") : "All"}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label htmlFor="sentiment">Customer Sentiment</label>
        <select
          id="sentiment"
          value={filters.sentiment}
          onChange={(event) => onChange({ ...filters, sentiment: event.target.value })}
        >
          {sentimentOptions.map((option) => (
            <option key={option || "all"} value={option}>
              {option || "All"}
            </option>
          ))}
        </select>
      </div>

      <div>
        <label htmlFor="minScore">Min Score</label>
        <input
          id="minScore"
          type="number"
          min={0}
          max={100}
          placeholder="0"
          value={filters.minScore}
          onChange={(event) => onChange({ ...filters, minScore: event.target.value })}
        />
      </div>
    </div>
  );
};

export default FiltersBar;
export type { Filters };
