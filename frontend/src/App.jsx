import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import {
  AlertCircle,
  ArrowRight,
  BookPlus,
  Bot,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Database,
  Download,
  FileText,
  Layers,
  Loader2,
  Plus,
  Search,
  Sparkles,
  Terminal,
  Trash2,
} from "lucide-react";
import { api } from "./api";

const PIPELINE_STAGES = [
  { key: "Supervisor", label: "Supervisor", subtitle: "Plans & delegates" },
  { key: "Researcher", label: "Researcher", subtitle: "Web + RAG search" },
  { key: "Analyst", label: "Analyst", subtitle: "Evaluates & compares" },
  { key: "Writer", label: "Writer", subtitle: "Drafts Markdown" },
  { key: "Reviewer", label: "Reviewer", subtitle: "Quality check" },
];

const EXAMPLE_PROMPTS = [
  "Compare custom Python multi-agent orchestration vs LangGraph for production AI apps",
  "Research the key trade-offs between PostgreSQL and vector databases like ChromaDB for AI agents",
  "Design a production checklist for deploying FastAPI + React multi-agent systems with Docker",
];

function computeStageState(stageKey, activeTask) {
  if (!activeTask) {
    return { status: "idle", label: "Idle", durationMs: null, runs: 0 };
  }

  const logsForStage = (activeTask.logs || []).filter(
    (log) => log.agent_name.toLowerCase() === stageKey.toLowerCase()
  );

  if (logsForStage.length > 0) {
    const hasError = logsForStage.some((l) => l.status === "error");
    const totalMs = logsForStage.reduce((acc, item) => acc + (item.duration_ms || 0), 0);
    if (hasError && logsForStage.every((l) => l.status === "error")) {
      return { status: "error", label: "Failed", durationMs: totalMs, runs: logsForStage.length };
    }
    if (stageKey === "Reviewer" && activeTask.revisions > 0 && activeTask.status === "running") {
      return { status: "running", label: "Revising", durationMs: totalMs, runs: logsForStage.length };
    }
    return { status: "done", label: "Done", durationMs: totalMs, runs: logsForStage.length };
  }

  if (activeTask.status === "running") {
    const loggedNames = new Set((activeTask.logs || []).map((l) => l.agent_name));
    const stageIdx = PIPELINE_STAGES.findIndex((s) => s.key === stageKey);
    const prevStage = stageIdx > 0 ? PIPELINE_STAGES[stageIdx - 1].key : null;
    if (stageIdx === 0 || (prevStage && loggedNames.has(prevStage))) {
      return { status: "running", label: "Running", durationMs: null, runs: 0 };
    }
  }

  return { status: "idle", label: "Pending", durationMs: null, runs: 0 };
}

function StatusIcon({ status }) {
  if (status === "completed" || status === "done" || status === "success") {
    return <CheckCircle2 size={15} aria-hidden="true" />;
  }
  if (status === "running" || status === "pending") {
    return <Loader2 size={15} className="spin" aria-hidden="true" />;
  }
  if (status === "failed" || status === "error") {
    return <AlertCircle size={15} aria-hidden="true" />;
  }
  return <Clock size={15} aria-hidden="true" />;
}

export default function App() {
  const [health, setHealth] = useState({ status: "connecting", provider: "mock", memory_chunks: 0 });
  const [tasks, setTasks] = useState([]);
  const [activeTask, setActiveTask] = useState(null);
  const [promptInput, setPromptInput] = useState(EXAMPLE_PROMPTS[0]);
  const [provider, setProvider] = useState("");
  const [activeTab, setActiveTab] = useState("report");
  const [submitting, setSubmitting] = useState(false);
  const [copied, setCopied] = useState(false);
  const [errorBanner, setErrorBanner] = useState("");
  const [liveStatusMsg, setLiveStatusMsg] = useState("");

  // Knowledge RAG Modal state
  const dialogRef = useRef(null);
  const [docTitle, setDocTitle] = useState("");
  const [docContent, setDocContent] = useState("");
  const [docNotice, setDocNotice] = useState("");
  const [memoryQuery, setMemoryQuery] = useState("");
  const [memoryResults, setMemoryResults] = useState([]);

  const taskInputId = useId();
  const providerSelectId = useId();
  const docTitleId = useId();
  const docContentId = useId();
  const memSearchId = useId();

  const refreshHealthAndTasks = useCallback(async () => {
    try {
      const [h, list] = await Promise.all([api.health(), api.listTasks()]);
      setHealth(h);
      setTasks(list);
      setErrorBanner("");
    } catch (err) {
      setErrorBanner(err.message || "Unable to connect to AgentFlow backend on port 8000.");
    }
  }, []);

  useEffect(() => {
    refreshHealthAndTasks();
  }, [refreshHealthAndTasks]);

  // Poll active task while running or pending
  useEffect(() => {
    if (!activeTask || !["pending", "running"].includes(activeTask.status)) {
      return undefined;
    }

    const interval = setInterval(async () => {
      try {
        const updated = await api.getTask(activeTask.id);
        setActiveTask(updated);
        if (updated.status === "completed") {
          setLiveStatusMsg(`Workflow completed with ${updated.logs?.length || 0} agent steps.`);
          refreshHealthAndTasks();
        } else if (updated.status === "failed") {
          setLiveStatusMsg(`Workflow failed: ${updated.error || "Unknown error"}`);
          refreshHealthAndTasks();
        }
      } catch (err) {
        setErrorBanner(err.message);
      }
    }, 800);

    return () => clearInterval(interval);
  }, [activeTask, refreshHealthAndTasks]);

  const handleSelectTask = async (taskId) => {
    try {
      const full = await api.getTask(taskId);
      setActiveTask(full);
      setPromptInput(full.user_task);
      setErrorBanner("");
    } catch (err) {
      setErrorBanner(err.message);
    }
  };

  const handleRunTask = async (event) => {
    event.preventDefault();
    const cleaned = promptInput.trim();
    if (cleaned.length < 3 || submitting) return;

    setSubmitting(true);
    setErrorBanner("");
    setActiveTab("report");
    try {
      const created = await api.createTask(cleaned, provider || null);
      setActiveTask(created);
      setLiveStatusMsg("Started multi-agent orchestration workflow.");
      await refreshHealthAndTasks();
    } catch (err) {
      setErrorBanner(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteTask = async (event, taskId) => {
    event.stopPropagation();
    try {
      await api.deleteTask(taskId);
      if (activeTask?.id === taskId) {
        setActiveTask(null);
      }
      await refreshHealthAndTasks();
    } catch (err) {
      setErrorBanner(err.message);
    }
  };

  const handleCopyReport = async () => {
    if (!activeTask?.final_report) return;
    await navigator.clipboard.writeText(activeTask.final_report);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleDownloadReport = () => {
    if (!activeTask?.final_report) return;
    const blob = new Blob([activeTask.final_report], { type: "text/markdown;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `agentflow-report-${activeTask.id.slice(0, 8)}.md`;
    link.click();
    URL.revokeObjectURL(url);
  };

  const handleIngestDoc = async (event) => {
    event.preventDefault();
    setDocNotice("");
    try {
      const res = await api.ingestDocument(docTitle, docContent);
      setDocNotice(`Stored ${res.chunks_added} chunk(s) in ChromaDB (total: ${res.total_chunks}).`);
      setDocTitle("");
      setDocContent("");
      refreshHealthAndTasks();
    } catch (err) {
      setDocNotice(`Error: ${err.message}`);
    }
  };

  const handleSearchMemory = async (event) => {
    event.preventDefault();
    if (!memoryQuery.trim()) return;
    try {
      const matches = await api.searchMemory(memoryQuery.trim());
      setMemoryResults(matches);
    } catch (err) {
      setDocNotice(`Search error: ${err.message}`);
    }
  };

  const stageStates = useMemo(
    () => PIPELINE_STAGES.map((stage) => ({ ...stage, ...computeStageState(stage.key, activeTask) })),
    [activeTask]
  );

  const isRunning = activeTask && ["pending", "running"].includes(activeTask.status);

  return (
    <div className="app-shell">
      <a href="#main-workspace" className="skip-link visually-hidden">
        Skip to workspace
      </a>

      <header className="topbar">
        <div className="brand">
          <div className="brand-badge" aria-hidden="true">
            <Bot size={18} />
          </div>
          <div>
            <h1>AgentFlow AI</h1>
            <p className="brand-sub">Multi-Agent Orchestration Studio</p>
          </div>
        </div>

        <div className="topbar-actions">
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setActiveTask(null);
              setPromptInput("");
            }}
          >
            <Plus size={15} aria-hidden="true" />
            <span>New Task</span>
          </button>

          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => dialogRef.current?.showModal()}
          >
            <BookPlus size={15} aria-hidden="true" />
            <span>RAG Memory ({health.memory_chunks ?? 0})</span>
          </button>

          <div className={`status-pill status-${health.status === "ok" ? "ok" : "warn"}`}>
            <span className="dot" aria-hidden="true" />
            <span>
              {health.status === "ok"
                ? `API Ready · ${health.provider}`
                : "Backend Offline"}
            </span>
          </div>
        </div>
      </header>

      <div className="workspace-grid">
        <aside className="sidebar" aria-label="Task History">
          <div className="sidebar-head">
            <h2>Task History</h2>
            <span className="count-badge">{tasks.length}</span>
          </div>

          <nav aria-label="Saved agent runs" className="history-list">
            {tasks.length === 0 ? (
              <p className="empty-hint">No saved runs yet. Submit a task to start.</p>
            ) : (
              tasks.map((item) => {
                const isSelected = activeTask?.id === item.id;
                return (
                  <div
                    key={item.id}
                    className={`history-row ${isSelected ? "selected" : ""}`}
                  >
                    <button
                      type="button"
                      className="history-item-btn"
                      onClick={() => handleSelectTask(item.id)}
                      aria-current={isSelected ? "page" : undefined}
                    >
                      <span className={`history-status badge-${item.status}`}>
                        <StatusIcon status={item.status} />
                      </span>
                      <span className="history-text">
                        <span className="history-title">{item.user_task}</span>
                        <span className="history-meta">
                          {item.status} · {item.revisions} rev
                        </span>
                      </span>
                    </button>
                    <button
                      type="button"
                      className="icon-btn delete-btn"
                      aria-label={`Delete task ${item.user_task}`}
                      onClick={(e) => handleDeleteTask(e, item.id)}
                    >
                      <Trash2 size={14} aria-hidden="true" />
                    </button>
                  </div>
                );
              })
            )}
          </nav>
        </aside>

        <main id="main-workspace" tabIndex={-1} className="main-content">
          <div className="visually-hidden" aria-live="polite">
            {liveStatusMsg}
          </div>

          {errorBanner && (
            <div role="alert" className="alert-banner">
              <AlertCircle size={16} aria-hidden="true" />
              <span>{errorBanner}</span>
            </div>
          )}

          <section className="card composer-card">
            <form onSubmit={handleRunTask}>
              <div className="composer-top">
                <label htmlFor={taskInputId} className="field-label">
                  Submit a Multi-Agent Task
                </label>
                <div className="provider-group">
                  <label htmlFor={providerSelectId} className="provider-label">
                    Provider
                  </label>
                  <select
                    id={providerSelectId}
                    value={provider}
                    onChange={(e) => setProvider(e.target.value)}
                    className="select-input"
                  >
                    <option value="">Auto ({health.provider})</option>
                    <option value="gemini">Gemini</option>
                    <option value="openai">OpenAI-compatible</option>
                    <option value="mock">Mock (Offline)</option>
                  </select>
                </div>
              </div>

              <textarea
                id={taskInputId}
                rows={3}
                value={promptInput}
                onChange={(e) => setPromptInput(e.target.value)}
                placeholder="Describe a research, comparison, or planning task for the agent team..."
                required
                minLength={3}
                className="task-textarea"
              />

              <div className="composer-footer">
                <div className="chips-row" aria-label="Example prompts">
                  {EXAMPLE_PROMPTS.map((example, idx) => (
                    <button
                      key={example}
                      type="button"
                      className="chip-btn"
                      onClick={() => setPromptInput(example)}
                    >
                      <Sparkles size={12} aria-hidden="true" />
                      <span>Example {idx + 1}</span>
                    </button>
                  ))}
                </div>

                <button
                  type="submit"
                  className="btn btn-primary"
                  disabled={submitting || isRunning || promptInput.trim().length < 3}
                >
                  {isRunning ? (
                    <>
                      <Loader2 size={16} className="spin" aria-hidden="true" />
                      <span>Agents Running...</span>
                    </>
                  ) : (
                    <>
                      <span>Run Agents</span>
                      <ArrowRight size={16} aria-hidden="true" />
                    </>
                  )}
                </button>
              </div>
            </form>
          </section>

          <section className="pipeline-section" aria-label="Live Agent Pipeline">
            <div className="section-head">
              <h2>Live Pipeline</h2>
              {activeTask && (
                <span className={`pill-tag badge-${activeTask.status}`}>
                  <StatusIcon status={activeTask.status} />
                  <span>
                    {activeTask.status.toUpperCase()}
                    {activeTask.revisions > 0 ? ` · ${activeTask.revisions} revision(s)` : ""}
                  </span>
                </span>
              )}
            </div>

            <div className="pipeline-grid">
              {stageStates.map((stage, index) => (
                <div key={stage.key} className="pipeline-step-wrap">
                  <div className={`stage-card stage-${stage.status}`}>
                    <div className="stage-header">
                      <span className="stage-name">{stage.label}</span>
                      <span className={`stage-badge badge-${stage.status}`}>
                        <StatusIcon status={stage.status} />
                        <span>{stage.label}</span>
                      </span>
                    </div>
                    <p className="stage-sub">{stage.subtitle}</p>
                    <p className="stage-meta">
                      {stage.durationMs !== null
                        ? `${stage.durationMs.toFixed(1)} ms${stage.runs > 1 ? ` (${stage.runs}x)` : ""}`
                        : "Waiting"}
                    </p>
                  </div>
                  {index < stageStates.length - 1 && (
                    <ArrowRight size={16} className="stage-arrow" aria-hidden="true" />
                  )}
                </div>
              ))}
            </div>
          </section>

          <section className="card output-card">
            <div className="output-header">
              <div role="tablist" aria-label="Workflow output views" className="tabs">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === "report"}
                  className={`tab-btn ${activeTab === "report" ? "active" : ""}`}
                  onClick={() => setActiveTab("report")}
                >
                  <FileText size={15} aria-hidden="true" />
                  <span>Final Report</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === "logs"}
                  className={`tab-btn ${activeTab === "logs" ? "active" : ""}`}
                  onClick={() => setActiveTab("logs")}
                >
                  <Terminal size={15} aria-hidden="true" />
                  <span>Agent Logs ({activeTask?.logs?.length || 0})</span>
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === "analysis"}
                  className={`tab-btn ${activeTab === "analysis" ? "active" : ""}`}
                  onClick={() => setActiveTab("analysis")}
                >
                  <Layers size={15} aria-hidden="true" />
                  <span>Plan &amp; Analysis</span>
                </button>
              </div>

              {activeTab === "report" && activeTask?.final_report && (
                <div className="report-actions">
                  <button type="button" className="btn btn-secondary btn-sm" onClick={handleCopyReport}>
                    {copied ? <Check size={14} aria-hidden="true" /> : <Copy size={14} aria-hidden="true" />}
                    <span>{copied ? "Copied" : "Copy"}</span>
                  </button>
                  <button type="button" className="btn btn-secondary btn-sm" onClick={handleDownloadReport}>
                    <Download size={14} aria-hidden="true" />
                    <span>Download .md</span>
                  </button>
                </div>
              )}
            </div>

            <div role="tabpanel" className="tab-panel">
              {!activeTask ? (
                <div className="empty-state">
                  <Bot size={32} aria-hidden="true" />
                  <h3>Ready to Orchestrate</h3>
                  <p>
                    Submit a task above or pick a saved run from the sidebar. Five specialized agents
                    will plan, research, analyze, write, and review your report.
                  </p>
                </div>
              ) : activeTab === "report" ? (
                activeTask.final_report ? (
                  <article className="markdown-body">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {activeTask.final_report}
                    </ReactMarkdown>
                  </article>
                ) : activeTask.status === "failed" ? (
                  <div className="alert-banner">
                    <AlertCircle size={16} aria-hidden="true" />
                    <span>{activeTask.error || "Task failed."}</span>
                  </div>
                ) : (
                  <p className="muted-msg">Generating report... Watch the pipeline stages above.</p>
                )
              ) : activeTab === "logs" ? (
                <div className="logs-list">
                  {(activeTask.logs || []).length === 0 ? (
                    <p className="muted-msg">Waiting for the first agent trace...</p>
                  ) : (
                    activeTask.logs.map((log) => (
                      <div key={log.id} className="log-card">
                        <div className="log-card-top">
                          <div>
                            <strong>{log.agent_name}</strong>
                            <span className="log-role"> · {log.role}</span>
                          </div>
                          <div className="log-badges">
                            {log.metadata_json?.tools_used?.length > 0 && (
                              <span className="tool-chip">
                                Tools: {log.metadata_json.tools_used.join(", ")}
                              </span>
                            )}
                            <span className={`pill-tag badge-${log.status}`}>
                              <StatusIcon status={log.status} />
                              <span>{log.duration_ms.toFixed(1)} ms</span>
                            </span>
                          </div>
                        </div>
                        <p className="log-preview">
                          <strong>Input:</strong> {log.input_preview}
                        </p>
                        <p className="log-preview">
                          <strong>Output:</strong> {log.output_preview}
                        </p>
                      </div>
                    ))
                  )}
                </div>
              ) : (
                <div className="analysis-grid">
                  <div className="subpanel">
                    <h3>Supervisor Subtasks</h3>
                    {activeTask.plan_subtasks?.length ? (
                      <ul>
                        {activeTask.plan_subtasks.map((sub) => (
                          <li key={sub}>{sub}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="muted-msg">No subtasks planned yet.</p>
                    )}
                  </div>
                  <div className="subpanel">
                    <h3>Analyst Takeaways</h3>
                    <pre className="plain-pre">{activeTask.analysis || "Pending..."}</pre>
                  </div>
                  <div className="subpanel">
                    <h3>Reviewer Verdict</h3>
                    <pre className="plain-pre">{activeTask.review_feedback || "Pending..."}</pre>
                  </div>
                </div>
              )}
            </div>
          </section>
        </main>
      </div>

      <dialog ref={dialogRef} aria-labelledby="rag-dialog-title" className="rag-dialog">
        <div className="dialog-header">
          <div className="dialog-title-wrap">
            <Database size={18} aria-hidden="true" />
            <h2 id="rag-dialog-title">ChromaDB RAG Knowledge Base</h2>
          </div>
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            onClick={() => dialogRef.current?.close()}
          >
            Close
          </button>
        </div>

        <div className="dialog-body">
          <form onSubmit={handleIngestDoc} className="dialog-form">
            <h3>Add Knowledge Document</h3>
            <label htmlFor={docTitleId} className="field-label">
              Document Title
            </label>
            <input
              id={docTitleId}
              type="text"
              value={docTitle}
              onChange={(e) => setDocTitle(e.target.value)}
              placeholder="e.g., Internal AI Architecture Notes"
              required
              className="text-input"
            />
            <label htmlFor={docContentId} className="field-label">
              Content
            </label>
            <textarea
              id={docContentId}
              rows={4}
              value={docContent}
              onChange={(e) => setDocContent(e.target.value)}
              placeholder="Paste notes, specs, or reference facts for ResearcherAgent..."
              required
              minLength={10}
              className="task-textarea"
            />
            <button type="submit" className="btn btn-primary">
              Save to ChromaDB
            </button>
            {docNotice && <p className="notice-text">{docNotice}</p>}
          </form>

          <hr className="divider" />

          <form onSubmit={handleSearchMemory} className="dialog-form">
            <h3>Test Semantic Search</h3>
            <div className="search-row">
              <label htmlFor={memSearchId} className="visually-hidden">
                Search ChromaDB memory
              </label>
              <input
                id={memSearchId}
                type="search"
                value={memoryQuery}
                onChange={(e) => setMemoryQuery(e.target.value)}
                placeholder="Query stored documents..."
                className="text-input"
              />
              <button type="submit" className="btn btn-secondary">
                <Search size={14} aria-hidden="true" />
                <span>Search</span>
              </button>
            </div>
            {memoryResults.length > 0 && (
              <ul className="memory-results">
                {memoryResults.map((match) => (
                  <li key={match.chunk_id}>
                    <strong>{match.title || "Untitled"}</strong> ({match.source}): {match.text}
                  </li>
                ))}
              </ul>
            )}
          </form>
        </div>
      </dialog>
    </div>
  );
}
