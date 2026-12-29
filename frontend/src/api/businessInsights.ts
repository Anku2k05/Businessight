import api from "./client";

export interface InsightFinding {
  dimension: string;
  group: string;
  metric_value: number;
  comparison_value: number;
  difference_percent: number | null;
  explanation: string;
}

export interface BusinessQuestionResponse {
  analysis_id: string;
  conversation_id: string;
  question: string;
  dataset_id: string;
  analysed_dataset_id: string;
  filename: string;
  selected_version: "original" | "cleaned";
  metric_column: string;
  aggregation: string;
  rows_analyzed: number;
  summary: string;
  findings: InsightFinding[];
  recommendations: string[];
  chart_data: { label: string; value: number; group: string; dimension: string }[];
  limitations: string[];
  gemini_explanation: string | null;
  ai_available: boolean;
}

export interface BusinessInsightHistoryItem {
  id: string;
  conversation_id: string;
  question: string;
  selected_version: string;
  summary: string;
  created_at: string;
}

export async function askBusinessQuestion(
  organizationId: string,
  datasetId: string,
  question: string,
  cleanedDatasetId?: string,
  conversationId?: string,
) {
  const response = await api.post<BusinessQuestionResponse>(
    `/api/v1/organizations/${organizationId}/datasets/${datasetId}/business-question`,
    {
      question,
      cleaned_dataset_id: cleanedDatasetId || null,
      conversation_id: conversationId || null,
    },
  );
  return response.data;
}

export async function getBusinessInsightHistory(
  organizationId: string,
  datasetId: string,
) {
  const response = await api.get<BusinessInsightHistoryItem[]>(
    `/api/v1/organizations/${organizationId}/datasets/${datasetId}/business-insights/history`,
  );
  return response.data;
}
