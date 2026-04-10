import type {
  AnalysisDetail,
  AnalysisSummary,
  BatchReport,
  FetchAnalysesParams,
} from "../types";

const API_BASE_URL = "http://127.0.0.1:8000";

const buildQuery = (params: FetchAnalysesParams) => {
  const query = new URLSearchParams();
  if (params.issue_type) query.set("issue_type", params.issue_type);
  if (params.customer_sentiment) query.set("customer_sentiment", params.customer_sentiment);
  if (typeof params.call_context_detected === "boolean") {
    query.set("call_context_detected", String(params.call_context_detected));
  }
  if (typeof params.min_score === "number") query.set("min_score", String(params.min_score));
  if (typeof params.limit === "number") query.set("limit", String(params.limit));
  if (typeof params.offset === "number") query.set("offset", String(params.offset));
  return query.toString();
};

const handleResponse = async <T>(response: Response): Promise<T> => {
  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || "Request failed");
  }
  return response.json() as Promise<T>;
};

export const fetchAnalyses = async (
  params: FetchAnalysesParams
): Promise<AnalysisSummary[]> => {
  const query = buildQuery(params);
  const url = query ? `${API_BASE_URL}/analyses?${query}` : `${API_BASE_URL}/analyses`;
  const response = await fetch(url);
  return handleResponse<AnalysisSummary[]>(response);
};

export const fetchAnalysisById = async (analysisId: string): Promise<AnalysisDetail> => {
  const response = await fetch(`${API_BASE_URL}/analysis/${analysisId}`);
  return handleResponse<AnalysisDetail>(response);
};

export const batchAnalyze = async (transcripts: string[]): Promise<BatchReport> => {
  const form = new FormData();
  form.append("transcripts", JSON.stringify(transcripts));
  const response = await fetch(`${API_BASE_URL}/batch-analyze`, {
    method: "POST",
    body: form,
  });
  return handleResponse<BatchReport>(response);
};

export const batchAnalyzeFiles = async (files: File[]): Promise<BatchReport> => {
  const form = new FormData();
  files.forEach((file) => form.append("files", file));
  const response = await fetch(`${API_BASE_URL}/batch-analyze`, {
    method: "POST",
    body: form,
  });
  return handleResponse<BatchReport>(response);
};

export const analyzeTranscript = async (transcript: string): Promise<AnalysisDetail> => {
  const response = await fetch(`${API_BASE_URL}/analyze-transcript`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ transcript }),
  });
  return handleResponse<AnalysisDetail>(response);
};

export const analyzeCall = async (file: File): Promise<AnalysisDetail> => {
  const form = new FormData();
  form.append("file", file);
  const response = await fetch(`${API_BASE_URL}/analyze-call`, {
    method: "POST",
    body: form,
  });
  return handleResponse<AnalysisDetail>(response);
};

export const reprocessAnalysis = async (analysisId: string): Promise<AnalysisDetail> => {
  const response = await fetch(`${API_BASE_URL}/analysis/${analysisId}/reprocess`, {
    method: "POST",
  });
  return handleResponse<AnalysisDetail>(response);
};

export const exportAnalysis = async (analysisId: string): Promise<AnalysisDetail> => {
  const response = await fetch(`${API_BASE_URL}/analysis/${analysisId}/export`);
  return handleResponse<AnalysisDetail>(response);
};
