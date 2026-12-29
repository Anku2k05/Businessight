
import api from "./client";

const datasetPath = (organizationId: string, datasetId: string) =>
  `/api/v1/organizations/${organizationId}/datasets/${datasetId}`;

export interface AnalyticsSummary {
  total_rows: number;
  total_columns: number;
  numeric_columns: number;
  categorical_columns: number;
  duplicate_rows: number;
  missing_cells: number;
}

export interface NumericStatistics {
  mean: number | null;
  median: number | null;
  minimum: number | null;
  maximum: number | null;
  sum: number | null;
}

export interface TopValue {
  value: string;
  count: number;
}

export interface CategoricalStatistics {
  unique_values: number;
  most_common_value: string | null;
  top_values: TopValue[];
}

export interface DatasetAnalytics {
  original_dataset_id: string;
  analysed_dataset_id: string;
  filename: string;
  version: "original" | "cleaned";
  summary: AnalyticsSummary;
  numeric_statistics: Record<string, NumericStatistics>;
  categorical_statistics: Record<string, CategoricalStatistics>;
  missing_values: Record<string, number>;
}

export type Aggregation = "sum" | "mean" | "count" | "min" | "max";
export type ChartType = "bar" | "pie" | "line";

export interface AnalyticsFilter {
  column: string;
  operator:
    | "eq"
    | "neq"
    | "gt"
    | "gte"
    | "lt"
    | "lte"
    | "contains"
    | "is_null"
    | "not_null";
  value: string | number | null;
}

export interface AnalyticsQueryRequest {
  group_by: string[];
  metric_column: string;
  aggregation: Aggregation;
  chart_type: ChartType;
  filters: AnalyticsFilter[];
  limit: number;
}

export interface AnalyticsQueryResult {
  original_dataset_id: string;
  analysed_dataset_id: string;
  version: string;
  filtered_rows: number;
  group_by: string[];
  metric_column: string;
  aggregation: Aggregation;
  chart_type: ChartType;
  results: {
    group: string;
    value: number;
  }[];
  chart_data: {
    label: string;
    value: number;
  }[];
}

export const getDatasetAnalytics = async (
  organizationId: string,
  datasetId: string,
  cleanedDatasetId?: string
): Promise<DatasetAnalytics> => {
  const response = await api.get<DatasetAnalytics>(
    `${datasetPath(organizationId, datasetId)}/analytics`,
    {
      params: cleanedDatasetId
        ? { cleaned_dataset_id: cleanedDatasetId }
        : undefined,
    }
  );

  return response.data;
};

export const runAnalyticsQuery = async (
  organizationId: string,
  datasetId: string,
  request: AnalyticsQueryRequest,
  cleanedDatasetId?: string
): Promise<AnalyticsQueryResult> => {
  const response = await api.post<AnalyticsQueryResult>(
    `${datasetPath(organizationId, datasetId)}/analytics/query`,
    request,
    {
      params: cleanedDatasetId
        ? { cleaned_dataset_id: cleanedDatasetId }
        : undefined,
    }
  );

  return response.data;
};
