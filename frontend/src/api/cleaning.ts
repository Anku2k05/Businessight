
import api from "./client";

const basePath = (organizationId: string, datasetId: string) =>
  `/api/v1/organizations/${organizationId}/datasets/${datasetId}`;

export interface CleaningRecommendation {
  id: string;
  dataset_id: string;
  column_name: string | null;
  issue_type: string;
  action: string;
  description: string;
  issue_count: number;
  parameters: Record<string, unknown> | null;
  status: string;
  reviewed_by_id?: string | null;
  reviewed_at?: string | null;
  applied_at?: string | null;
}

export interface RecommendationsResponse {
  dataset_id: string;
  total_recommendations: number;
  recommendations: CleaningRecommendation[];
}

export interface CleaningExecutionResponse {
  message: string;
  cleaned_dataset_id: string;
  original_dataset_id: string;
  filename: string;
  row_count: number;
  column_count: number;
  file_format: string;
}

export interface CleaningHistoryItem {
  cleaned_dataset_id: string;
  original_dataset_id: string;
  filename: string;
  file_format: string;
  row_count: number;
  column_count: number;
  created_at: string;
  created_by_id: string | null;
}

export interface CleaningPreviewSide {
  columns: string[];
  rows: Record<string, unknown>[];
  total_rows: number;
}

export interface CleaningComparison {
  original_dataset_id: string;
  cleaned_dataset_id: string;
  original: CleaningPreviewSide;
  cleaned: CleaningPreviewSide;
}

// Generate recommendations
export const generateCleaningRecommendations = async (
  organizationId: string,
  datasetId: string
): Promise<RecommendationsResponse> => {
  const response = await api.post<RecommendationsResponse>(
    `${basePath(organizationId, datasetId)}/cleaning-recommendations`
  );

  return response.data;
};

// Review a recommendation
export const reviewCleaningRecommendation = async (
  organizationId: string,
  datasetId: string,
  recommendationId: string,
  decision: "approved" | "rejected"
): Promise<void> => {
  await api.patch(
    `${basePath(organizationId, datasetId)}/cleaning-recommendations/${recommendationId}`,
    { decision }
  );
};

// Execute approved recommendations
export const executeCleaning = async (
  organizationId: string,
  datasetId: string
): Promise<CleaningExecutionResponse> => {
  const response = await api.post<CleaningExecutionResponse>(
    `${basePath(organizationId, datasetId)}/cleaning-execute`
  );

  return response.data;
};

// Get original vs cleaned preview
export const getCleaningComparison = async (
  organizationId: string,
  datasetId: string,
  cleanedDatasetId: string
): Promise<CleaningComparison> => {
  const response = await api.get<CleaningComparison>(
    `${basePath(organizationId, datasetId)}/cleaned/${cleanedDatasetId}/preview`
  );

  return response.data;
};

// Get cleaning history
export const getCleaningHistory = async (
  organizationId: string,
  datasetId: string
): Promise<CleaningHistoryItem[]> => {
  const response = await api.get<CleaningHistoryItem[]>(
    `${basePath(organizationId, datasetId)}/cleaning-history`
  );

  return response.data;
};
