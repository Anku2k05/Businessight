import { useEffect, useState } from "react";
import { BrainCircuit, Send, History, AlertTriangle, Sparkles } from "lucide-react";
import {
  askBusinessQuestion,
  getBusinessInsightHistory,
  type BusinessQuestionResponse,
  type BusinessInsightHistoryItem,
} from "../api/businessInsights";
import "./BusinessInsightsPage.css";

interface Props {
  organizationId: string;
  datasetId?: string;
  cleanedDatasetId?: string;
}

export default function BusinessInsightsPage({
  organizationId,
  datasetId,
  cleanedDatasetId,
}: Props) {
  const [question, setQuestion] = useState("");
  const [result, setResult] = useState<BusinessQuestionResponse | null>(null);
  const [history, setHistory] = useState<BusinessInsightHistoryItem[]>([]);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function refreshHistory() {
    if (!datasetId) return;
    try {
      setHistory(await getBusinessInsightHistory(organizationId, datasetId));
    } catch {
      setHistory([]);
    }
  }

  useEffect(() => {
    setResult(null);
    setConversationId(undefined);
    void refreshHistory();
  }, [organizationId, datasetId]);

  async function submitQuestion(event: React.FormEvent) {
    event.preventDefault();
    if (!datasetId || question.trim().length < 5) return;
    setLoading(true);
    setError("");
    try {
      const response = await askBusinessQuestion(
        organizationId,
        datasetId,
        question.trim(),
        cleanedDatasetId,
        conversationId,
      );
      setResult(response);
      setConversationId(response.conversation_id);
      setQuestion("");
      await refreshHistory();
    } catch (err: any) {
      setError(err?.response?.data?.detail?.message ||
        err?.response?.data?.detail ||
        "Unable to analyze this question. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  function startNewConversation() {
    setConversationId(undefined);
    setResult(null);
    setError("");
  }

  if (!datasetId) {
    return (
      <section className="business-insights">
        <div className="bi-empty">
          <BrainCircuit size={32} />
          <h2>Select a dataset to investigate</h2>
          <p>Choose a dataset from the Datasets page before asking a business question.</p>
        </div>
      </section>
    );
  }

  return (
    <section className="business-insights">
      <header className="bi-header">
        <div>
          <span className="bi-eyebrow"><BrainCircuit size={15} /> INSIGHTFLOW AI</span>
          <h1>Business Insights</h1>
          <p>Ask questions about performance and investigate the evidence in your data.</p>
        </div>
        <button className="bi-secondary" onClick={startNewConversation}>New conversation</button>
      </header>

      <form className="bi-question" onSubmit={submitQuestion}>
        <textarea
          value={question}
          onChange={(event) => setQuestion(event.target.value)}
          placeholder="Example: Why is revenue lower in the East region?"
          rows={3}
          maxLength={1000}
        />
        <div className="bi-question-footer">
          <small>{cleanedDatasetId ? "Analyzing cleaned dataset" : "Analyzing original dataset"}</small>
          <button type="submit" disabled={loading || question.trim().length < 5}>
            <Send size={16} /> {loading ? "Analyzing..." : "Analyze"}
          </button>
        </div>
      </form>

      {error && <div className="bi-error"><AlertTriangle size={17} /> {String(error)}</div>}

      {result && (
        <div className="bi-result">
          <div className="bi-result-heading">
            <div>
              <span className="bi-eyebrow"><Sparkles size={14} /> ANALYSIS RESULT</span>
              <h2>{result.question}</h2>
              <p>{result.filename} · {result.selected_version} · {result.rows_analyzed} rows · Metric: {result.metric_column}</p>
            </div>
          </div>
          <div className="bi-summary">{result.summary}</div>

          {result.gemini_explanation && (
            <article className="bi-panel">
              <h3><Sparkles size={16} /> Business interpretation</h3>
              <p className="bi-preserve">{result.gemini_explanation}</p>
              {!result.ai_available && <small>Fallback explanation shown; Gemini is not configured or is temporarily unavailable.</small>}
            </article>
          )}

          {result.limitations.length > 0 && (
            <article className="bi-panel bi-warning">
              <h3><AlertTriangle size={16} /> Data limitations</h3>
              <ul>{result.limitations.map((item, i) => <li key={i}>{item}</li>)}</ul>
            </article>
          )}

          <article className="bi-panel">
            <h3>Evidence and comparisons</h3>
            {result.findings.length === 0 ? <p>No comparable groups or periods were found.</p> : (
              <div className="bi-table-wrap">
                <table>
                  <thead><tr><th>Dimension</th><th>Group / Period</th><th>Value</th><th>Baseline</th><th>Difference</th></tr></thead>
                  <tbody>
                    {result.findings.map((item, i) => (
                      <tr key={`${item.dimension}-${item.group}-${i}`}>
                        <td>{item.dimension}</td><td>{item.group}</td>
                        <td>{item.metric_value.toLocaleString()}</td>
                        <td>{item.comparison_value.toLocaleString()}</td>
                        <td>{item.difference_percent == null ? "—" : `${item.difference_percent}%`}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </article>

          <article className="bi-panel">
            <h3>Recommended next checks</h3>
            <ul>{result.recommendations.map((item, i) => <li key={i}>{item}</li>)}</ul>
          </article>
        </div>
      )}

      <aside className="bi-history">
        <h3><History size={17} /> Recent analysis history</h3>
        {history.length === 0 ? <p>No saved analyses yet.</p> : history.map((item) => (
          <div className="bi-history-item" key={item.id}>
            <strong>{item.question}</strong>
            <small>{new Date(item.created_at).toLocaleString()} · {item.selected_version}</small>
          </div>
        ))}
      </aside>
    </section>
  );
}
