
import api from "./client";

// Dataset returned by the backend
export interface Dataset {
  id: string;
  organization_id: string;
  uploaded_by_id: string | null;
  original_filename: string;
  file_format: string;
  file_size: number;
  row_count: number | null;
  column_count: number | null;
  status: string;
  created_at: string;
}

// Dataset preview response
export interface DatasetPreview {
  dataset_id: string;
  filename: string;
  columns: string[];
  rows: Record<string, unknown>[];
  preview_rows: number;
}

// Statistics for a column
export interface ColumnStatistics {
  mean: number | null;
  median: number | null;
  min: number | null;
  max: number | null;
}

// Individual column profile
export interface ColumnProfile {
  column_name: string;
  data_type: string;
  missing_values: number;
  missing_percentage: number;
  unique_values: number;
  statistics: ColumnStatistics | null;
}

// Individual data quality issue
export interface QualityIssue {
  column: string | null;
  issue: string;
  count: number;
  severity: string;
}

// Complete dataset profile response
export interface DatasetProfile {
  dataset_id: string;
  filename: string;
  total_rows: number;
  total_columns: number;
  duplicate_rows: number;
  columns: ColumnProfile[];
  quality_issues: QualityIssue[];
  data_quality: {
    score: number;
    grade: string;
    penalties: Record<string, number>;
  };
  profiled_at?: string;
}

// Get all datasets in an organization
export const getDatasets = async (
  organizationId: string
): Promise<Dataset[]> => {
  const response = await api.get<Dataset[]>(
    `/api/v1/organizations/${organizationId}/datasets`
  );

  return response.data;
};

// Upload a dataset
export const uploadDataset = async (
  organizationId: string,
  file: File
): Promise<Dataset> => {
  const formData = new FormData();
  formData.append("file", file);

  const response = await api.post<Dataset>(
    `/api/v1/organizations/${organizationId}/datasets`,
    formData
  );

  return response.data;
};

// Get dataset preview
export const getDatasetPreview = async (
  organizationId: string,
  datasetId: string,
  limit = 10
): Promise<DatasetPreview> => {
  const response = await api.get<DatasetPreview>(
    `/api/v1/organizations/${organizationId}/datasets/${datasetId}/preview`,
    { params: { limit } }
  );

  return response.data;
};

// Generate and get dataset profile
export const getDatasetProfile = async (
  organizationId: string,
  datasetId: string
): Promise<DatasetProfile> => {
  const response = await api.get<DatasetProfile>(
    `/api/v1/organizations/${organizationId}/datasets/${datasetId}/profile`
  );

  return response.data;
};

// Get previously saved dataset profile
export const getSavedDatasetProfile = async (
  organizationId: string,
  datasetId: string
): Promise<DatasetProfile> => {
  const response = await api.get<DatasetProfile>(
    `/api/v1/organizations/${organizationId}/datasets/${datasetId}/saved-profile`
  );

  return response.data;
};

// Delete a dataset
export const deleteDataset = async (
  organizationId: string,
  datasetId: string
): Promise<void> => {
  await api.delete(
    `/api/v1/organizations/${organizationId}/datasets/${datasetId}`
  );
};

export const getDatasetProcessingStatus = async (
  organizationId: string,
  datasetId: string
) => {
  const response = await api.get(
    `/api/v1/organizations/${organizationId}/datasets/${datasetId}/processing-status`
  );

  return response.data;
};
