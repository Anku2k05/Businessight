
import { useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Database,
  Loader2,
  PieChart as PieIcon,
  RefreshCw,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { getDatasets, type Dataset } from "../api/datasets";

import {
  getDatasetAnalytics,
  runAnalyticsQuery,
  type DatasetAnalytics,
  type AnalyticsQueryResult,
  type Aggregation,
  type ChartType,
  type AnalyticsFilter,
} from "../api/analytics";

import "./AnalyticsPage.css";

interface Props {
  organizationId: string;
}

const CHART_COLORS = [
  "#818cf8",
  "#34d399",
  "#fbbf24",
  "#f87171",
  "#38bdf8",
  "#c084fc",
  "#fb923c",
  "#2dd4bf",
];

function getErrorMessage(error: any): string {
  const detail = error?.response?.data?.detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item: any) => {
        const location = Array.isArray(item.loc)
          ? item.loc.join(" → ")
          : "";

        return `${location}: ${item.msg ?? "Invalid input"}`;
      })
      .join("\n");
  }

  if (typeof detail === "string") return detail;

  return error?.message ?? "Something went wrong. Please try again.";
}

function formatNumber(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "—";
  }

  return new Intl.NumberFormat("en-IN", {
    maximumFractionDigits: 2,
  }).format(value);
}

export default function AnalyticsPage({ organizationId }: Props) {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [cleanedDatasetId, setCleanedDatasetId] = useState("");

  const [analytics, setAnalytics] = useState<DatasetAnalytics | null>(null);
  const [queryResult, setQueryResult] = useState<AnalyticsQueryResult | null>(
    null
  );

  const [loadingDatasets, setLoadingDatasets] = useState(true);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);
  const [runningQuery, setRunningQuery] = useState(false);

  const [groupBy, setGroupBy] = useState("");
  const [metricColumn, setMetricColumn] = useState("");
  const [aggregation, setAggregation] = useState<Aggregation>("sum");
  const [chartType, setChartType] = useState<ChartType>("bar");
  const [limit, setLimit] = useState(20);

  const [filterColumn, setFilterColumn] = useState("");
  const [filterOperator, setFilterOperator] =
    useState<AnalyticsFilter["operator"]>("eq");
  const [filterValue] = useState("");

  const [error, setError] = useState("");

  const selectedDataset = datasets.find(
    (dataset) => dataset.id === selectedDatasetId
  );

  const numericColumns = analytics
    ? Object.keys(analytics.numeric_statistics)
    : [];

  const categoricalColumns = analytics
    ? Object.keys(analytics.categorical_statistics)
    : [];

  const allColumns = [
    ...numericColumns,
    ...categoricalColumns,
  ];

  const loadDatasets = async () => {
    try {
      setLoadingDatasets(true);
      setError("");

      const result = await getDatasets(organizationId);
      setDatasets(result);

      if (result.length > 0) {
        setSelectedDatasetId((current) =>
          result.some((item) => item.id === current)
            ? current
            : result[0].id
        );
      } else {
        setSelectedDatasetId("");
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoadingDatasets(false);
    }
  };

  const loadAnalytics = async () => {
    if (!selectedDatasetId) return;

    try {
      setLoadingAnalytics(true);
      setError("");
      setQueryResult(null);

      const result = await getDatasetAnalytics(
        organizationId,
        selectedDatasetId,
        cleanedDatasetId || undefined
      );

      setAnalytics(result);

      const numeric = Object.keys(result.numeric_statistics);
      const categorical = Object.keys(result.categorical_statistics);

      setMetricColumn((current) =>
        numeric.includes(current) ? current : numeric[0] ?? ""
      );

      setGroupBy((current) =>
        categorical.includes(current)
          ? current
          : categorical[0] ?? numeric[0] ?? ""
      );

      setFilterColumn((current) =>
        allColumns.includes(current)
          ? current
          : categorical[0] ?? numeric[0] ?? ""
      );
    } catch (err) {
      setError(getErrorMessage(err));
      setAnalytics(null);
    } finally {
      setLoadingAnalytics(false);
    }
  };

  useEffect(() => {
    setAnalytics(null);
    setQueryResult(null);
    setCleanedDatasetId("");
    void loadDatasets();
  }, [organizationId]);

  useEffect(() => {
    if (selectedDatasetId) {
      setAnalytics(null);
      setQueryResult(null);
      void loadAnalytics();
    } else {
      setAnalytics(null);
    }
  }, [selectedDatasetId, cleanedDatasetId]);

  const handleRunQuery = async () => {
    if (!selectedDatasetId || !groupBy || !metricColumn) {
      setError("Select a grouping column and a metric column first.");
      return;
    }

    try {
      setRunningQuery(true);
      setError("");

      const filters: AnalyticsFilter[] = [];

      if (filterColumn && filterValue.trim()) {
        filters.push({
          column: filterColumn,
          operator: filterOperator,
          value: filterValue.trim(),
        });
      }

      const result = await runAnalyticsQuery(
        organizationId,
        selectedDatasetId,
        {
          group_by: [groupBy],
          metric_column: metricColumn,
          aggregation,
          chart_type: chartType,
          filters,
          limit,
        },
        cleanedDatasetId || undefined
      );

      setQueryResult(result);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setRunningQuery(false);
    }
  };

  if (loadingDatasets) {
    return (
      <div className="analytics-loading">
        <Loader2 className="analytics-spinner" size={25} />
        <p>Loading datasets...</p>
      </div>
    );
  }

  return (
    <div className="analytics-page">
      <div className="analytics-heading">
        <div>
          <h1>Analytics Dashboard</h1>
          <p>
            Explore dataset statistics, trends, and aggregated business
            metrics.
          </p>
        </div>

        <button
          className="analytics-secondary-button"
          onClick={loadDatasets}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="analytics-alert">
          <span>{error}</span>
          <button onClick={() => setError("")}>×</button>
        </div>
      )}

      <section className="analytics-panel">
        <div className="analytics-panel-heading">
          <div>
            <h2>Dataset selection</h2>
            <p>Select a dataset to load its analytics.</p>
          </div>
          <Database size={22} />
        </div>

        {datasets.length === 0 ? (
          <div className="analytics-empty">
            <Database size={32} />
            <h3>No datasets available</h3>
            <p>Upload a dataset in the Datasets section first.</p>
          </div>
        ) : (
          <>
            <div className="analytics-select-row">
              <select
                className="analytics-select"
                value={selectedDatasetId}
                onChange={(event) =>
                  setSelectedDatasetId(event.target.value)
                }
              >
                {datasets.map((dataset) => (
                  <option key={dataset.id} value={dataset.id}>
                    {dataset.original_filename}
                  </option>
                ))}
              </select>

              <select
                className="analytics-select"
                value={cleanedDatasetId}
                onChange={(event) =>
                  setCleanedDatasetId(event.target.value)
                }
              >
                <option value="">Analyze original dataset</option>
                <option value={selectedDatasetId}>
                  Analyze dataset by ID (original)
                </option>
              </select>
            </div>

            {selectedDataset && (
              <div className="analytics-dataset-meta">
                <span>
                  <strong>File:</strong>{" "}
                  {selectedDataset.original_filename}
                </span>
                <span>
                  <strong>Format:</strong>{" "}
                  {selectedDataset.file_format.toUpperCase()}
                </span>
              </div>
            )}
          </>
        )}
      </section>

      {loadingAnalytics ? (
        <div className="analytics-loading">
          <Loader2 className="analytics-spinner" size={25} />
          <p>Calculating analytics...</p>
        </div>
      ) : analytics ? (
        <>
          {/* KPI cards */}
          <section className="analytics-kpi-grid">
            <div className="analytics-kpi-card">
              <div className="analytics-kpi-icon purple">
                <Database size={19} />
              </div>
              <span>Total rows</span>
              <strong>{formatNumber(analytics.summary.total_rows)}</strong>
            </div>

            <div className="analytics-kpi-card">
              <div className="analytics-kpi-icon blue">
                <BarChart3 size={19} />
              </div>
              <span>Total columns</span>
              <strong>{formatNumber(analytics.summary.total_columns)}</strong>
            </div>

            <div className="analytics-kpi-card">
              <div className="analytics-kpi-icon green">
                <Activity size={19} />
              </div>
              <span>Numeric columns</span>
              <strong>{formatNumber(analytics.summary.numeric_columns)}</strong>
            </div>

            <div className="analytics-kpi-card">
              <div className="analytics-kpi-icon orange">
                <PieIcon size={19} />
              </div>
              <span>Categorical columns</span>
              <strong>
                {formatNumber(analytics.summary.categorical_columns)}
              </strong>
            </div>

            <div className="analytics-kpi-card">
              <div className="analytics-kpi-icon red">
                <Activity size={19} />
              </div>
              <span>Duplicate rows</span>
              <strong>{formatNumber(analytics.summary.duplicate_rows)}</strong>
            </div>

            <div className="analytics-kpi-card">
              <div className="analytics-kpi-icon yellow">
                <Sparkles size={19} />
              </div>
              <span>Missing cells</span>
              <strong>{formatNumber(analytics.summary.missing_cells)}</strong>
            </div>
          </section>

          {/* Missing values */}
          <section className="analytics-panel">
            <div className="analytics-panel-heading">
              <div>
                <h2>Missing value analysis</h2>
                <p>Missing values detected in each column.</p>
              </div>
              <Activity size={22} />
            </div>

            {Object.keys(analytics.missing_values).length === 0 ? (
              <div className="analytics-empty">
                <p>No missing value information available.</p>
              </div>
            ) : (
              <div className="analytics-missing-list">
                {Object.entries(analytics.missing_values).map(
                  ([column, count]) => {
                    const percentage =
                      analytics.summary.total_rows > 0
                        ? (count / analytics.summary.total_rows) * 100
                        : 0;

                    return (
                      <div className="analytics-missing-row" key={column}>
                        <div className="analytics-missing-label">
                          <strong>{column}</strong>
                          <span>
                            {count} missing · {percentage.toFixed(1)}%
                          </span>
                        </div>

                        <div className="analytics-progress">
                          <div
                            style={{
                              width: `${Math.min(percentage, 100)}%`,
                            }}
                          />
                        </div>
                      </div>
                    );
                  }
                )}
              </div>
            )}
          </section>

          {/* Numeric statistics */}
          <section className="analytics-panel">
            <div className="analytics-panel-heading">
              <div>
                <h2>Numeric column statistics</h2>
                <p>Summary statistics for numeric variables.</p>
              </div>
              <TrendingUp size={22} />
            </div>

            {numericColumns.length === 0 ? (
              <p className="analytics-muted">
                No numeric columns were identified.
              </p>
            ) : (
              <div className="analytics-table-scroll">
                <table className="analytics-table">
                  <thead>
                    <tr>
                      <th>Column</th>
                      <th>Mean</th>
                      <th>Median</th>
                      <th>Minimum</th>
                      <th>Maximum</th>
                      <th>Sum</th>
                    </tr>
                  </thead>
                  <tbody>
                    {numericColumns.map((column) => {
                      const stats =
                        analytics.numeric_statistics[column];

                      return (
                        <tr key={column}>
                          <td>{column}</td>
                          <td>{formatNumber(stats.mean)}</td>
                          <td>{formatNumber(stats.median)}</td>
                          <td>{formatNumber(stats.minimum)}</td>
                          <td>{formatNumber(stats.maximum)}</td>
                          <td>{formatNumber(stats.sum)}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>

          {/* Categorical statistics */}
          <section className="analytics-panel">
            <div className="analytics-panel-heading">
              <div>
                <h2>Categorical column analysis</h2>
                <p>Unique values and most frequent categories.</p>
              </div>
              <PieIcon size={22} />
            </div>

            {categoricalColumns.length === 0 ? (
              <p className="analytics-muted">
                No categorical columns were identified.
              </p>
            ) : (
              <div className="analytics-category-grid">
                {categoricalColumns.map((column) => {
                  const stats =
                    analytics.categorical_statistics[column];

                  return (
                    <div
                      className="analytics-category-card"
                      key={column}
                    >
                      <h3>{column}</h3>
                      <div>
                        <span>Unique values</span>
                        <strong>{stats.unique_values}</strong>
                      </div>
                      <div>
                        <span>Most common</span>
                        <strong>
                          {stats.most_common_value ?? "—"}
                        </strong>
                      </div>

                      {stats.top_values?.length > 0 && (
                        <div className="analytics-top-values">
                          <span>Top values</span>
                          {stats.top_values.slice(0, 5).map((item, index) => (
                            <div key={index}>
                              <span>{String(item.value)}</span>
                              <strong>{item.count}</strong>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {/* Interactive chart builder */}
          <section className="analytics-panel">
            <div className="analytics-panel-heading">
              <div>
                <h2>Interactive chart builder</h2>
                <p>
                  Choose a dimension and metric to analyze trends and
                  aggregated values.
                </p>
              </div>
              <BarChart3 size={22} />
            </div>

            <div className="analytics-builder-grid">
              <label>
                Group by
                <select
                  className="analytics-select"
                  value={groupBy}
                  onChange={(event) => setGroupBy(event.target.value)}
                >
                  {allColumns.map((column) => (
                    <option key={column} value={column}>
                      {column}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Metric column
                <select
                  className="analytics-select"
                  value={metricColumn}
                  onChange={(event) =>
                    setMetricColumn(event.target.value)
                  }
                >
                  {numericColumns.map((column) => (
                    <option key={column} value={column}>
                      {column}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Aggregation
                <select
                  className="analytics-select"
                  value={aggregation}
                  onChange={(event) =>
                    setAggregation(event.target.value as Aggregation)
                  }
                >
                  <option value="sum">Sum</option>
                  <option value="mean">Average</option>
                  <option value="count">Count</option>
                  <option value="min">Minimum</option>
                  <option value="max">Maximum</option>
                </select>
              </label>

              <label>
                Chart type
                <select
                  className="analytics-select"
                  value={chartType}
                  onChange={(event) =>
                    setChartType(event.target.value as ChartType)
                  }
                >
                  <option value="bar">Bar chart</option>
                  <option value="line">Line chart</option>
                  <option value="pie">Pie chart</option>
                </select>
              </label>

              <label>
                Result limit
                <select
                  className="analytics-select"
                  value={limit}
                  onChange={(event) => setLimit(Number(event.target.value))}
                >
                  <option value={10}>10 groups</option>
                  <option value={20}>20 groups</option>
                  <option value={50}>50 groups</option>
                  <option value={100}>100 groups</option>
                  <option value={500}>500 groups</option>
                </select>
              </label>

              <label>
                Filter column
                <select
                  className="analytics-select"
                  value={filterColumn}
                  onChange={(event) =>
                    setFilterColumn(event.target.value)
                  }
                >
                  <option value="">No filter</option>
                  {allColumns.map((column) => (
                    <option key={column} value={column}>
                      {column}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Filter operator
                <select
                  className="analytics-select"
                  value={filterOperator}
                  onChange={(event) =>
                    setFilterOperator(
                      event.target.value as AnalyticsFilter["operator"]
                    )
                  }
                >
                  <option value="eq">Equals</option>
                  <option value="neq">Not equals</option>
                  <option value="contains">Contains</option>
                  <option value="gt">Greater than</option>
                  <option value="gte">Greater than or equal</option>
                  <option value="lt">Less than</option>
                  <option value="lte">Less than or equal</option>
                </select>
              </label>

              <label>
                Filter value
                <input
                  className="analytics-input"
                  value={cleanedDatasetId}
                  onChange={(event) =>
                    setCleanedDatasetId(event.target.value)}
                  placeholder="Optional filter value"
                />
              </label>
            </div>

            <button
              className="analytics-primary-button"
              onClick={handleRunQuery}
              disabled={runningQuery || !groupBy || !metricColumn}
            >
              {runningQuery ? (
                <Loader2 className="analytics-spinner" size={17} />
              ) : (
                <Sparkles size={17} />
              )}

              {runningQuery ? "Analyzing..." : "Generate Chart"}
            </button>

            {queryResult && (
              <div className="analytics-chart-section">
                <div className="analytics-chart-heading">
                  <div>
                    <h3>
                      {queryResult.aggregation.toUpperCase()} of{" "}
                      {queryResult.metric_column} by{" "}
                      {queryResult.group_by.join(", ")}
                    </h3>
                    <p>
                      {queryResult.filtered_rows} records included in
                      analysis.
                    </p>
                  </div>
                </div>

                {queryResult.chart_data.length === 0 ? (
                  <div className="analytics-empty">
                    <p>No chart data returned for this query.</p>
                  </div>
                ) : (
                  <div className="analytics-chart">
                    <ResponsiveContainer width="100%" height={350}>
                      {queryResult.chart_type === "pie" ? (
                        <PieChart>
                          <Tooltip />
                          <Legend />
                          <Pie
                            data={queryResult.chart_data}
                            dataKey="value"
                            nameKey="label"
                            outerRadius={120}
                            label
                          >
                            {queryResult.chart_data.map((_, index) => (
                              <Cell
                                key={index}
                                fill={
                                  CHART_COLORS[
                                    index % CHART_COLORS.length
                                  ]
                                }
                              />
                            ))}
                          </Pie>
                        </PieChart>
                      ) : queryResult.chart_type === "line" ? (
                        <LineChart data={queryResult.chart_data}>
                          <CartesianGrid strokeDasharray="3 3" />
                          <XAxis dataKey="label" />
                          <YAxis />
                          <Tooltip />
                          <Legend />
                          <Line
                            type="monotone"
                            dataKey="value"
                            stroke="#818cf8"
                            strokeWidth={3}
                          />
                        </LineChart>
                      ) : (
                        <BarChart data={queryResult.chart_data}>
                          <CartesianGrid strokeDasharray="3 3" />
                          <XAxis dataKey="label" />
                          <YAxis />
                          <Tooltip />
                          <Legend />
                          <Bar
                            dataKey="value"
                            fill="#818cf8"
                            radius={[5, 5, 0, 0]}
                          />
                        </BarChart>
                      )}
                    </ResponsiveContainer>
                  </div>
                )}

                <div className="analytics-table-scroll">
                  <table className="analytics-table">
                    <thead>
                      <tr>
                        <th>Group</th>
                        <th>Value</th>
                      </tr>
                    </thead>
                    <tbody>
                      {queryResult.chart_data.map((item, index) => (
                        <tr key={index}>
                          <td>{item.label}</td>
                          <td>{formatNumber(item.value)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>
        </>
      ) : null}
    </div>
  );
}
