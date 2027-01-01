
import { useEffect, useRef, useState } from "react";
import {
  Upload,
  Database,
  FileSpreadsheet,
  Trash2,
  Eye,
  Activity,
  RefreshCw,
  X,
  AlertCircle,
  CheckCircle2,
} from "lucide-react";

import {
  getDatasets,
  uploadDataset,
  getDatasetPreview,
  getDatasetProfile,
  deleteDataset,
  type Dataset,
  type DatasetPreview,
  type DatasetProfile,
} from "../api/datasets";

import "./DatasetsPage.css";

interface Props {
  organizationId: string;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

// Safely convert backend errors into strings React can render.
function getErrorMessage(error: any): string {
  const detail = error?.response?.data?.detail;

  if (Array.isArray(detail)) {
    return detail
      .map((item: any) => {
        const location = Array.isArray(item.loc)
          ? item.loc.join(" → ")
          : "";

        return `${location ? `${location}: ` : ""}${item.msg ?? "Invalid input"}`;
      })
      .join("\n");
  }

  if (typeof detail === "string") {
    return detail;
  }

  if (detail && typeof detail === "object") {
    return JSON.stringify(detail);
  }

  return (
    error?.message ??
    "Something went wrong. Please try again."
  );
}

export default function DatasetsPage({ organizationId }: Props) {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [selectedDataset, setSelectedDataset] =
    useState<Dataset | null>(null);

  const [preview, setPreview] = useState<DatasetPreview | null>(null);
  const [profile, setProfile] = useState<DatasetProfile | null>(null);

  const [loadingDetails, setLoadingDetails] = useState(false);
  const [detailsError, setDetailsError] = useState("");

  const [detailsTab, setDetailsTab] = useState<"preview" | "profile">(
    "preview"
  );

  // Load datasets for the selected organization.
  const loadDatasets = async () => {
    if (!organizationId) {
      setDatasets([]);
      setLoading(false);
      return;
    }

    try {
      setLoading(true);
      setError("");

      const data = await getDatasets(organizationId);
      setDatasets(data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  
useEffect(() => {
  setSelectedDataset(null);
  setPreview(null);
  setProfile(null);
  setDetailsError("");

  void loadDatasets();

  // Refresh dataset statuses while background jobs are running.
  const intervalId = window.setInterval(() => {
    void loadDatasets();
  }, 4000);

  return () => {
    window.clearInterval(intervalId);
  };
}, [organizationId]);


  // Upload a CSV or XLSX file.
  const handleUpload = async (file?: File) => {
    if (!file) return;

    const extension = file.name.split(".").pop()?.toLowerCase();

    if (!["csv", "xlsx"].includes(extension ?? "")) {
      setError("Only CSV and XLSX files are supported.");
      return;
    }

    if (file.size > 20 * 1024 * 1024) {
      setError("File size cannot exceed 20 MB.");
      return;
    }

    if (file.size === 0) {
      setError("The selected file is empty.");
      return;
    }

    try {
      setUploading(true);
      setError("");
      setSuccess("");

      await uploadDataset(organizationId, file);

      setSuccess(`${file.name} uploaded successfully.`);
      await loadDatasets();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setUploading(false);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  };

  // Open a dataset and load its preview.
  const handleOpenDataset = async (dataset: Dataset) => {
    setSelectedDataset(dataset);
    setPreview(null);
    setProfile(null);
    setDetailsError("");
    setDetailsTab("preview");
    setLoadingDetails(true);

    try {
      const data = await getDatasetPreview(
        organizationId,
        dataset.id
      );

      setPreview(data);
    } catch (err) {
      setDetailsError(getErrorMessage(err));
    } finally {
      setLoadingDetails(false);
    }
  };

  // Generate and load the dataset profile.
  const handleLoadProfile = async () => {
    if (!selectedDataset) return;

    try {
      setLoadingDetails(true);
      setDetailsError("");
      setDetailsTab("profile");

      const data = await getDatasetProfile(
        organizationId,
        selectedDataset.id
      );

      setProfile(data);
    } catch (err) {
      setDetailsError(getErrorMessage(err));
    } finally {
      setLoadingDetails(false);
    }
  };

  // Delete a dataset.
  const handleDelete = async (dataset: Dataset) => {
    const confirmed = window.confirm(
      `Delete "${dataset.original_filename}"? This action cannot be undone.`
    );

    if (!confirmed) return;

    try {
      setError("");
      setSuccess("");

      await deleteDataset(organizationId, dataset.id);

      if (selectedDataset?.id === dataset.id) {
        setSelectedDataset(null);
        setPreview(null);
        setProfile(null);
      }

      setSuccess(`${dataset.original_filename} deleted successfully.`);
      await loadDatasets();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  // Close the preview/profile modal.
  const closeDetails = () => {
    setSelectedDataset(null);
    setPreview(null);
    setProfile(null);
    setDetailsError("");
  };

  return (
    <div className="datasets-page">
      {/* Page heading */}
      <div className="datasets-heading">
        <div>
          <h1>Datasets</h1>
          <p>Upload, manage, preview and profile your data.</p>
        </div>

        <button
          className="primary-button"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploading || !organizationId}
        >
          <Upload size={17} />
          {uploading ? "Uploading..." : "Upload Dataset"}
        </button>

        <input
          ref={fileInputRef}
          type="file"
          accept=".csv,.xlsx"
          hidden
          onChange={(event) => handleUpload(event.target.files?.[0])}
        />
      </div>

      {/* Error message */}
      {error && (
        <div className="dataset-alert error-alert">
          <AlertCircle size={18} />
          <span style={{ whiteSpace: "pre-line" }}>{error}</span>

          <button onClick={() => setError("")}>
            <X size={16} />
          </button>
        </div>
      )}

      {/* Success message */}
      {success && (
        <div className="dataset-alert success-alert">
          <CheckCircle2 size={18} />
          <span>{success}</span>

          <button onClick={() => setSuccess("")}>
            <X size={16} />
          </button>
        </div>
      )}

      {/* Dataset summary */}
      <div className="dataset-summary">
        <div className="dataset-summary-card">
          <Database size={21} />

          <div>
            <strong>{datasets.length}</strong>
            <span>Total datasets</span>
          </div>
        </div>

        <div className="dataset-summary-card">
          <FileSpreadsheet size={21} />

          <div>
            <strong>
              {datasets.reduce(
                (sum, item) => sum + (item.row_count ?? 0),
                0
              )}
            </strong>
            <span>Total rows</span>
          </div>
        </div>

        <div className="dataset-summary-card">
          <Activity size={21} />

          <div>
            <strong>
              {datasets.reduce(
                (sum, item) => sum + (item.column_count ?? 0),
                0
              )}
            </strong>
            <span>Total columns</span>
          </div>
        </div>
      </div>

      {/* Dataset list */}
      <div className="dataset-list-card">
        <div className="dataset-list-heading">
          <div>
            <h2>Your datasets</h2>
            <p>Datasets uploaded to this workspace.</p>
          </div>

          <button
            className="refresh-button"
            onClick={loadDatasets}
            disabled={loading}
            title="Refresh datasets"
          >
            <RefreshCw size={17} />
          </button>
        </div>

        {loading ? (
          <div className="dataset-empty">
            <RefreshCw className="spin-icon" size={25} />
            <p>Loading datasets...</p>
          </div>
        ) : datasets.length === 0 ? (
          <div className="dataset-empty">
            <Database size={36} />
            <h3>No datasets yet</h3>
            <p>Upload your first CSV or Excel file to get started.</p>

            <button
              className="primary-button"
              onClick={() => fileInputRef.current?.click()}
            >
              <Upload size={17} />
              Upload your first dataset
            </button>
          </div>
        ) : (
          <div className="dataset-table-wrapper">
            <table className="dataset-table">
              <thead>
                <tr>
                  <th>Dataset</th>
                  <th>Rows</th>
                  <th>Columns</th>
                  <th>Size</th>
                  <th>Uploaded</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>

              <tbody>
                {datasets.map((dataset) => (
                  <tr key={dataset.id}>
                    <td>
                      <div className="dataset-name-cell">
                        <div className="dataset-file-icon">
                          <FileSpreadsheet size={19} />
                        </div>

                        <div>
                          <strong>{dataset.original_filename}</strong>
                          <span>{dataset.file_format.toUpperCase()}</span>
                        </div>
                      </div>
                    </td>

                    <td>{dataset.row_count ?? "--"}</td>
                    <td>{dataset.column_count ?? "--"}</td>
                    <td>{formatFileSize(dataset.file_size)}</td>

                    <td>
                      {new Date(dataset.created_at).toLocaleDateString()}
                    </td>

                    <td>
                      <span className="dataset-status">
                        {dataset.status}
                      </span>
                    </td>

                    <td>
                      <div className="dataset-actions">
                        <button
                          title="Preview and profile"
                          onClick={() => handleOpenDataset(dataset)}
                        >
                          <Eye size={17} />
                        </button>

                        <button
                          title="Delete dataset"
                          onClick={() => handleDelete(dataset)}
                        >
                          <Trash2 size={17} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Dataset preview and profile modal */}
      {selectedDataset && (
        <div
          className="dataset-modal-overlay"
          onClick={closeDetails}
        >
          <div
            className="dataset-details-modal"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="dataset-modal-heading">
              <div>
                <h2>{selectedDataset.original_filename}</h2>

                <p>
                  {selectedDataset.row_count ?? "--"} rows ·{" "}
                  {selectedDataset.column_count ?? "--"} columns
                </p>
              </div>

              <button onClick={closeDetails}>
                <X size={20} />
              </button>
            </div>

            {/* Modal tabs */}
            <div className="dataset-detail-tabs">
              <button
                className={detailsTab === "preview" ? "active" : ""}
                onClick={() => setDetailsTab("preview")}
              >
                Data Preview
              </button>

              <button
                className={detailsTab === "profile" ? "active" : ""}
                onClick={handleLoadProfile}
              >
                Data Profile
              </button>
            </div>

            {loadingDetails ? (
              <div className="dataset-empty">
                <RefreshCw className="spin-icon" size={24} />
                <p>Loading dataset information...</p>
              </div>
            ) : detailsError ? (
              <div className="dataset-alert error-alert">
                <AlertCircle size={18} />
                <span style={{ whiteSpace: "pre-line" }}>
                  {detailsError}
                </span>
              </div>
            ) : detailsTab === "preview" ? (
              preview && (
                <div className="dataset-preview-section">
                  <p className="preview-description">
                    Showing {preview.preview_rows} rows.
                  </p>

                  <div className="dataset-table-wrapper">
                    <table className="dataset-table preview-table">
                      <thead>
                        <tr>
                          {preview.columns.map((column) => (
                            <th key={column}>{column}</th>
                          ))}
                        </tr>
                      </thead>

                      <tbody>
                        {preview.rows.map((row, index) => (
                          <tr key={index}>
                            {preview.columns.map((column) => (
                              <td key={column}>
                                {row[column] === null ||
                                row[column] === undefined ? (
                                  <span className="missing-value">
                                    NULL
                                  </span>
                                ) : (
                                  String(row[column])
                                )}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <button
                    className="primary-button profile-action"
                    onClick={handleLoadProfile}
                  >
                    <Activity size={17} />
                    Generate Data Profile
                  </button>
                </div>
              )
            ) : (
              profile && (
                <div className="dataset-profile-section">
                  {/* Quality score */}
                  <div className="quality-score-card">
                    <div>
                      <span>Data Quality Score</span>
                      <strong>
                        {profile.data_quality.score}/100
                      </strong>
                      <small>{profile.data_quality.grade}</small>
                    </div>

                    <div className="quality-score-icon">
                      <Activity size={30} />
                    </div>
                  </div>

                  {/* Profile summary */}
                  <div className="profile-stats">
                    <div>
                      <strong>{profile.total_rows}</strong>
                      <span>Total rows</span>
                    </div>

                    <div>
                      <strong>{profile.total_columns}</strong>
                      <span>Total columns</span>
                    </div>

                    <div>
                      <strong>{profile.duplicate_rows}</strong>
                      <span>Duplicate rows</span>
                    </div>

                    <div>
                      <strong>{profile.quality_issues.length}</strong>
                      <span>Quality issues</span>
                    </div>
                  </div>

                  {/* Column profiles */}
                  <h3>Column Profiles</h3>

                  <div className="dataset-table-wrapper">
                    <table className="dataset-table">
                      <thead>
                        <tr>
                          <th>Column</th>
                          <th>Type</th>
                          <th>Missing</th>
                          <th>Unique</th>
                          <th>Statistics</th>
                        </tr>
                      </thead>

                      <tbody>
                        {profile.columns.map((column) => (
                          <tr key={column.column_name}>
                            <td>
                              <strong>{column.column_name}</strong>
                            </td>

                            <td>{column.data_type}</td>

                            <td>
                              {column.missing_values} (
                              {column.missing_percentage}%)
                            </td>

                            <td>{column.unique_values}</td>

                            <td>
                              {column.statistics
                                ? `Mean: ${column.statistics.mean ?? "--"}`
                                : "--"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Quality issues */}
                  <h3>Quality Issues</h3>

                  {profile.quality_issues.length === 0 ? (
                    <p className="no-quality-issues">
                      No data quality issues detected.
                    </p>
                  ) : (
                    <div className="quality-issues-list">
                      {profile.quality_issues.map((issue, index) => (
                        <div className="quality-issue" key={index}>
                          <div>
                            <strong>
                              {issue.issue.replaceAll("_", " ")}
                            </strong>

                            <span>
                              {issue.column ?? "Entire dataset"} ·{" "}
                              {issue.count}
                            </span>
                          </div>

                          <span className={`severity ${issue.severity}`}>
                            {issue.severity}
                          </span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )
            )}
          </div>
        </div>
      )}
    </div>
  );
}
