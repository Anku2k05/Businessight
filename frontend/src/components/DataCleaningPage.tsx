
import { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Database,
  Eye,
  History,
  Loader2,
  RefreshCw,
  Sparkles,
  XCircle,
} from "lucide-react";

import { getDatasets, type Dataset } from "../api/datasets";

import {
  generateCleaningRecommendations,
  reviewCleaningRecommendation,
  executeCleaning,
  getCleaningComparison,
  getCleaningHistory,
  type CleaningRecommendation,
  type CleaningComparison,
  type CleaningHistoryItem,
} from "../api/cleaning";

import "./DataCleaningPage.css";

interface Props {
  organizationId: string;
}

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

function formatAction(action: string): string {
  return action.replaceAll("_", " ");
}

function formatDate(value: string): string {
  return new Date(value).toLocaleString();
}

function DataTable({
  title,
  columns,
  rows,
  totalRows,
}: {
  title: string;
  columns: string[];
  rows: Record<string, unknown>[];
  totalRows: number;
}) {
  return (
    <div className="cleaning-table-card">
      <div className="cleaning-table-heading">
        <h4>{title}</h4>
        <span>{totalRows} total rows</span>
      </div>

      {rows.length === 0 ? (
        <p className="cleaning-muted">No rows available in this preview.</p>
      ) : (
        <div className="cleaning-table-scroll">
          <table className="cleaning-table">
            <thead>
              <tr>
                {columns.map((column) => (
                  <th key={column}>{column}</th>
                ))}
              </tr>
            </thead>

            <tbody>
              {rows.map((row, index) => (
                <tr key={index}>
                  {columns.map((column) => (
                    <td key={column}>
                      {row[column] === null || row[column] === undefined
                        ? <span className="cleaning-null">NULL</span>
                        : String(row[column])}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function DataCleaningPage({ organizationId }: Props) {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");

  const [recommendations, setRecommendations] = useState<
    CleaningRecommendation[]
  >([]);

  const [history, setHistory] = useState<CleaningHistoryItem[]>([]);
  const [comparison, setComparison] = useState<CleaningComparison | null>(null);

  const [loadingDatasets, setLoadingDatasets] = useState(true);
  const [loadingRecommendations, setLoadingRecommendations] = useState(false);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [executing, setExecuting] = useState(false);
  const [activeRecommendation, setActiveRecommendation] = useState("");

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const selectedDataset = datasets.find(
    (dataset) => dataset.id === selectedDatasetId
  );

  const approvedCount = recommendations.filter(
    (item) => item.status === "approved"
  ).length;

  const pendingCount = recommendations.filter(
    (item) => item.status === "pending"
  ).length;

  const rejectedCount = recommendations.filter(
    (item) => item.status === "rejected"
  ).length;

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

  const loadHistory = async (datasetId: string) => {
    if (!datasetId) return;

    try {
      setLoadingHistory(true);

      const result = await getCleaningHistory(
        organizationId,
        datasetId
      );

      setHistory(result);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoadingHistory(false);
    }
  };

  useEffect(() => {
    setSelectedDatasetId("");
    setRecommendations([]);
    setHistory([]);
    setComparison(null);
    void loadDatasets();
  }, [organizationId]);

  useEffect(() => {
    if (!selectedDatasetId) {
      setRecommendations([]);
      setHistory([]);
      setComparison(null);
      return;
    }

    setRecommendations([]);
    setComparison(null);
    setSuccess("");
    setError("");

    void loadHistory(selectedDatasetId);
  }, [selectedDatasetId]);

  const handleGenerateRecommendations = async () => {
    if (!selectedDatasetId) return;

    try {
      setLoadingRecommendations(true);
      setError("");
      setSuccess("");
      setComparison(null);

      const result = await generateCleaningRecommendations(
        organizationId,
        selectedDatasetId
      );

      setRecommendations(result.recommendations ?? []);

      setSuccess(
        `${result.total_recommendations} cleaning recommendations generated.`
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoadingRecommendations(false);
    }
  };

  const handleReview = async (
    recommendation: CleaningRecommendation,
    decision: "approved" | "rejected"
  ) => {
    try {
      setActiveRecommendation(recommendation.id);
      setError("");
      setSuccess("");

      await reviewCleaningRecommendation(
        organizationId,
        selectedDatasetId,
        recommendation.id,
        decision
      );

      setRecommendations((current) =>
        current.map((item) =>
          item.id === recommendation.id
            ? { ...item, status: decision }
            : item
        )
      );

      setSuccess(
        `Recommendation ${decision} successfully.`
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setActiveRecommendation("");
    }
  };

  const handleExecuteCleaning = async () => {
    if (!selectedDatasetId || approvedCount === 0) return;

    const confirmed = window.confirm(
      `Execute ${approvedCount} approved cleaning operation(s)?`
    );

    if (!confirmed) return;

    try {
      setExecuting(true);
      setError("");
      setSuccess("");
      setComparison(null);

      const result = await executeCleaning(
        organizationId,
        selectedDatasetId
      );

      setSuccess(
        `${result.message} ${result.row_count} rows and ${result.column_count} columns in the cleaned dataset.`
      );

      const preview = await getCleaningComparison(
        organizationId,
        selectedDatasetId,
        result.cleaned_dataset_id
      );

      setComparison(preview);

      await loadHistory(selectedDatasetId);

      // Mark approved recommendations as applied in the local UI.
      setRecommendations((current) =>
        current.map((item) =>
          item.status === "approved"
            ? { ...item, status: "applied" }
            : item
        )
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setExecuting(false);
    }
  };

  const handleViewHistory = async (item: CleaningHistoryItem) => {
    try {
      setError("");
      setSuccess("");
      setComparison(null);

      const result = await getCleaningComparison(
        organizationId,
        selectedDatasetId,
        item.cleaned_dataset_id
      );

      setComparison(result);
      setSuccess(`Showing cleaning result: ${item.filename}`);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  if (loadingDatasets) {
    return (
      <div className="cleaning-loading">
        <Loader2 className="cleaning-spinner" size={25} />
        <p>Loading datasets...</p>
      </div>
    );
  }

  return (
    <div className="data-cleaning-page">
      <div className="cleaning-page-heading">
        <div>
          <h1>Data Cleaning</h1>
          <p>
            Review data quality recommendations, approve cleaning operations,
            and compare the results.
          </p>
        </div>

        <button
          className="cleaning-secondary-button"
          onClick={loadDatasets}
          disabled={loadingDatasets}
        >
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && (
        <div className="cleaning-alert cleaning-error">
          <AlertCircle size={18} />
          <span>{error}</span>
          <button onClick={() => setError("")}>×</button>
        </div>
      )}

      {success && (
        <div className="cleaning-alert cleaning-success">
          <CheckCircle2 size={18} />
          <span>{success}</span>
          <button onClick={() => setSuccess("")}>×</button>
        </div>
      )}

      {/* Dataset selector */}
      <section className="cleaning-panel">
        <div className="cleaning-panel-heading">
          <div>
            <h2>Select dataset</h2>
            <p>Choose the dataset you want to clean.</p>
          </div>
          <Database size={22} />
        </div>

        {datasets.length === 0 ? (
          <div className="cleaning-empty">
            <Database size={32} />
            <h3>No datasets available</h3>
            <p>Upload a dataset from the Datasets page first.</p>
          </div>
        ) : (
          <>
            <select
              className="cleaning-select"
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

            {selectedDataset && (
              <div className="cleaning-selected-info">
                <span>
                  <strong>Rows:</strong>{" "}
                  {selectedDataset.row_count ?? "--"}
                </span>
                <span>
                  <strong>Columns:</strong>{" "}
                  {selectedDataset.column_count ?? "--"}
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

      {selectedDatasetId && (
        <>
          {/* Generate recommendations */}
          <section className="cleaning-panel">
            <div className="cleaning-panel-heading">
              <div>
                <h2>Cleaning recommendations</h2>
                <p>
                  Generate suggested operations and review them before
                  modifying your dataset.
                </p>
              </div>

              <Sparkles size={22} />
            </div>

            <button
              className="cleaning-primary-button"
              onClick={handleGenerateRecommendations}
              disabled={loadingRecommendations || executing}
            >
              {loadingRecommendations ? (
                <Loader2 className="cleaning-spinner" size={17} />
              ) : (
                <Sparkles size={17} />
              )}

              {loadingRecommendations
                ? "Generating..."
                : "Generate Recommendations"}
            </button>

            {recommendations.length > 0 && (
              <>
                <div className="cleaning-summary">
                  <div>
                    <strong>{recommendations.length}</strong>
                    <span>Total</span>
                  </div>
                  <div>
                    <strong>{pendingCount}</strong>
                    <span>Pending</span>
                  </div>
                  <div>
                    <strong>{approvedCount}</strong>
                    <span>Approved</span>
                  </div>
                  <div>
                    <strong>{rejectedCount}</strong>
                    <span>Rejected</span>
                  </div>
                </div>

                <div className="recommendation-list">
                  {recommendations.map((item) => (
                    <article
                      className="recommendation-card"
                      key={item.id}
                    >
                      <div className="recommendation-top">
                        <div>
                          <span className="recommendation-type">
                            {formatAction(item.issue_type)}
                          </span>

                          <h3>
                            {item.column_name ?? "Dataset-wide operation"}
                          </h3>
                        </div>

                        <span
                          className={`recommendation-status ${item.status.toLowerCase()}`}
                        >
                          {item.status}
                        </span>
                      </div>

                      <p className="recommendation-description">
                        {item.description}
                      </p>

                      <div className="recommendation-details">
                        <div>
                          <span>Recommended action</span>
                          <strong>{formatAction(item.action)}</strong>
                        </div>

                        <div>
                          <span>Affected records</span>
                          <strong>{item.issue_count}</strong>
                        </div>
                      </div>

                      {item.parameters &&
                        Object.keys(item.parameters).length > 0 && (
                          <details className="recommendation-parameters">
                            <summary>View operation parameters</summary>
                            <pre>
                              {JSON.stringify(item.parameters, null, 2)}
                            </pre>
                          </details>
                        )}

                      {item.status.toLowerCase() === "pending" && (
                        <div className="recommendation-actions">
                          <button
                            className="cleaning-approve-button"
                            onClick={() =>
                              handleReview(item, "approved")
                            }
                            disabled={activeRecommendation === item.id}
                          >
                            <CheckCircle2 size={16} />
                            Approve
                          </button>

                          <button
                            className="cleaning-reject-button"
                            onClick={() =>
                              handleReview(item, "rejected")
                            }
                            disabled={activeRecommendation === item.id}
                          >
                            <XCircle size={16} />
                            Reject
                          </button>
                        </div>
                      )}

                      {activeRecommendation === item.id && (
                        <span className="cleaning-muted">
                          Updating recommendation...
                        </span>
                      )}
                    </article>
                  ))}
                </div>

                <div className="cleaning-execute-area">
                  <div>
                    <strong>{approvedCount} approved operation(s)</strong>
                    <p>
                      Only approved recommendations will be executed.
                    </p>
                  </div>

                  <button
                    className="cleaning-execute-button"
                    onClick={handleExecuteCleaning}
                    disabled={approvedCount === 0 || executing}
                  >
                    {executing ? (
                      <Loader2
                        className="cleaning-spinner"
                        size={17}
                      />
                    ) : (
                      <Sparkles size={17} />
                    )}

                    {executing ? "Cleaning..." : "Execute Cleaning"}
                  </button>
                </div>
              </>
            )}

            {!loadingRecommendations &&
              recommendations.length === 0 && (
                <p className="cleaning-muted cleaning-empty-message">
                  No recommendations loaded yet. Generate recommendations
                  to get started.
                </p>
              )}
          </section>

          {/* Original vs cleaned comparison */}
          {comparison && (
            <section className="cleaning-panel">
              <div className="cleaning-panel-heading">
                <div>
                  <h2>Before and after comparison</h2>
                  <p>
                    Compare the original dataset with the cleaned output.
                  </p>
                </div>
                <Eye size={22} />
              </div>

              <div className="comparison-summary">
                <div>
                  <span>Original rows</span>
                  <strong>{comparison.original.total_rows}</strong>
                </div>

                <div>
                  <span>Cleaned rows</span>
                  <strong>{comparison.cleaned.total_rows}</strong>
                </div>

                <div>
                  <span>Rows changed</span>
                  <strong>
                    {comparison.original.total_rows -
                      comparison.cleaned.total_rows}
                  </strong>
                </div>
              </div>

              <div className="comparison-grid">
                <DataTable
                  title="Original dataset"
                  columns={comparison.original.columns}
                  rows={comparison.original.rows}
                  totalRows={comparison.original.total_rows}
                />

                <DataTable
                  title="Cleaned dataset"
                  columns={comparison.cleaned.columns}
                  rows={comparison.cleaned.rows}
                  totalRows={comparison.cleaned.total_rows}
                />
              </div>
            </section>
          )}

          {/* Cleaning history */}
          <section className="cleaning-panel">
            <div className="cleaning-panel-heading">
              <div>
                <h2>Cleaning history</h2>
                <p>Previously generated cleaned datasets.</p>
              </div>

              <History size={22} />
            </div>

            {loadingHistory ? (
              <div className="cleaning-loading">
                <Loader2 className="cleaning-spinner" size={22} />
                <p>Loading history...</p>
              </div>
            ) : history.length === 0 ? (
              <div className="cleaning-empty">
                <Clock size={30} />
                <p>No cleaning history available yet.</p>
              </div>
            ) : (
              <div className="cleaning-history-list">
                {history.map((item) => (
                  <div
                    className="cleaning-history-item"
                    key={item.cleaned_dataset_id}
                  >
                    <div>
                      <strong>{item.filename}</strong>
                      <span>
                        {item.row_count} rows · {item.column_count} columns
                      </span>
                      <span>{formatDate(item.created_at)}</span>
                    </div>

                    <button
                      className="cleaning-secondary-button"
                      onClick={() => handleViewHistory(item)}
                    >
                      <Eye size={16} />
                      Compare
                    </button>
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
