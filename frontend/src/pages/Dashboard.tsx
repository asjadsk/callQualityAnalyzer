import { useEffect, useMemo, useState } from "react";
import AnalysisDetail from "../components/AnalysisDetail";
import AnalysisTable from "../components/AnalysisTable";
import FiltersBar, { Filters } from "../components/FiltersBar";
import { exportAnalysis, fetchAnalyses, fetchAnalysisById, reprocessAnalysis } from "../services/api";
import type { AnalysisDetail as AnalysisDetailType, AnalysisSummary } from "../types";

const DEFAULT_LIMIT = 20;

const Dashboard = () => {
  const [filters, setFilters] = useState<Filters>({
    issueType: "",
    sentiment: "",
    minScore: "",
  });
  const [items, setItems] = useState<AnalysisSummary[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<AnalysisDetailType | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [detailActionLoading, setDetailActionLoading] = useState(false);

  const [limit] = useState(DEFAULT_LIMIT);
  const [offset, setOffset] = useState(0);
  const [hasNext, setHasNext] = useState(false);

  const queryParams = useMemo(() => {
    const minScoreValue = filters.minScore ? Number(filters.minScore) : undefined;
    return {
      issue_type: filters.issueType || undefined,
      customer_sentiment: filters.sentiment || undefined,
      min_score: Number.isFinite(minScoreValue) ? minScoreValue : undefined,
      limit,
      offset,
    };
  }, [filters, limit, offset]);

  useEffect(() => {
    let active = true;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const results = await fetchAnalyses(queryParams);
        if (!active) return;
        setItems(results);
        setHasNext(results.length === limit);
        if (results.length === 0) {
          setSelectedId(null);
          setDetail(null);
        }
      } catch (err) {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load analyses");
      } finally {
        if (active) setLoading(false);
      }
    };

    load();
    return () => {
      active = false;
    };
  }, [queryParams, limit]);

  useEffect(() => {
    if (!selectedId) return;

    let active = true;
    const loadDetail = async () => {
      setDetailLoading(true);
      setDetailError(null);
      try {
        const result = await fetchAnalysisById(selectedId);
        if (!active) return;
        setDetail(result);
      } catch (err) {
        if (!active) return;
        setDetailError(err instanceof Error ? err.message : "Failed to load analysis");
      } finally {
        if (active) setDetailLoading(false);
      }
    };

    loadDetail();
    return () => {
      active = false;
    };
  }, [selectedId]);

  const handleReprocess = async (analysisId: string) => {
    setDetailActionLoading(true);
    try {
      const result = await reprocessAnalysis(analysisId);
      setSelectedId(result.analysis_id);
      setDetail(result);
    } catch (err) {
      setDetailError(err instanceof Error ? err.message : "Failed to reprocess analysis");
    } finally {
      setDetailActionLoading(false);
    }
  };

  const handleExport = async (analysisId: string) => {
    setDetailActionLoading(true);
    try {
      const result = await exportAnalysis(analysisId);
      const blob = new Blob([JSON.stringify(result, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `analysis-${analysisId}.json`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setDetailError(err instanceof Error ? err.message : "Failed to export analysis");
    } finally {
      setDetailActionLoading(false);
    }
  };

  const handleFilterChange = (next: Filters) => {
    setFilters(next);
    setOffset(0);
  };

  return (
    <div className="dashboard">
      <div className="card">
        <FiltersBar filters={filters} onChange={handleFilterChange} />
      </div>

      <div className="card">
        <h2>Analyses</h2>
        {loading && <p className="muted">Loading analyses...</p>}
        {error && <div className="error">{error}</div>}
        {!loading && !error && items.length === 0 && (
          <div className="empty">No analyses found for the selected filters.</div>
        )}
        {!error && items.length > 0 && (
          <>
            <AnalysisTable
              items={items}
              selectedId={selectedId}
              onSelect={(analysisId) => setSelectedId(analysisId)}
            />
            <div className="pagination">
              <button
                onClick={() => setOffset((value) => Math.max(0, value - limit))}
                disabled={offset === 0}
              >
                Previous
              </button>
              <span className="muted">Offset: {offset}</span>
              <button
                onClick={() => setOffset((value) => value + limit)}
                disabled={!hasNext}
              >
                Next
              </button>
            </div>
          </>
        )}
      </div>

      <AnalysisDetail
        analysis={detail}
        loading={detailLoading}
        error={detailError}
        onReprocess={handleReprocess}
        onExport={handleExport}
        actionLoading={detailActionLoading}
      />
    </div>
  );
};

export default Dashboard;
