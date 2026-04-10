import { useEffect, useState } from "react";
import AnalysisDetail from "../components/AnalysisDetail";
import BatchAnalysisSection from "../components/BatchAnalysisSection";
import { exportAnalysis, fetchAnalysisById, reprocessAnalysis } from "../services/api";
import type { AnalysisDetail as AnalysisDetailType } from "../types";

const BatchPage = () => {
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<AnalysisDetailType | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState(false);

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
    setActionLoading(true);
    try {
      const result = await reprocessAnalysis(analysisId);
      setSelectedId(result.analysis_id);
      setDetail(result);
    } catch (err) {
      setDetailError(err instanceof Error ? err.message : "Failed to reprocess analysis");
    } finally {
      setActionLoading(false);
    }
  };

  const handleExport = async (analysisId: string) => {
    setActionLoading(true);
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
      setActionLoading(false);
    }
  };

  return (
    <div className="dashboard">
      <BatchAnalysisSection onSelectAnalysis={(analysisId) => setSelectedId(analysisId)} />
      <AnalysisDetail
        analysis={detail}
        loading={detailLoading}
        error={detailError}
        onReprocess={handleReprocess}
        onExport={handleExport}
        actionLoading={actionLoading}
      />
    </div>
  );
};

export default BatchPage;
