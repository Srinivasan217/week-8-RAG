
import React, { useEffect, useRef, useState } from "react";

const API_URL = "http://127.0.0.1:8001";

const quickActions = [
  {
    title: "Sales snapshot",
    description: "Review sales performance",
    prompt: "Generate a sales report showing total sales by region."
  },
  {
    title: "Employee leave",
    description: "Search HR policies",
    prompt:
      "Search the company knowledge base for information about the employee leave policy."
  },
  {
    title: "Customer update",
    description: "Update CRM records",
    prompt:
      "Update the CRM for customer CUST-001 with a follow-up note."
  }
];

const FINISHED_STATUSES = [
  "completed",
  "success",
  "invalid_response",
  "failed",
  "paused_for_approval",
  "token_budget_exceeded",
  "iteration_limit_reached",
  "blocked"
];

// Convert backend errors into readable text.
function getErrorMessage(detail, fallback = "Something went wrong.") {
  if (typeof detail === "string") {
    return detail;
  }

  if (detail && typeof detail === "object") {
    if (typeof detail.message === "string") {
      return detail.message;
    }

    if (typeof detail.detail === "string") {
      return detail.detail;
    }

    try {
      return JSON.stringify(detail);
    } catch {
      return fallback;
    }
  }

  return fallback;
}

// Safely read JSON responses.
async function readResponse(response) {
  try {
    return await response.json();
  } catch {
    return {};
  }
}

function Icon({ name, size = 20 }) {
  const paths = {
    chat: (
      <path d="M21 15a4 4 0 0 1-4 4H8l-5 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4z" />
    ),
    history: (
      <>
        <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
        <path d="M3 3v5h5" />
        <path d="M12 7v5l3 2" />
      </>
    ),
    shield: (
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
    ),
    send: (
      <>
        <path d="m22 2-7 20-4-9-9-4z" />
        <path d="M22 2 11 13" />
      </>
    ),
    plus: (
      <>
        <path d="M12 5v14" />
        <path d="M5 12h14" />
      </>
    ),
    menu: (
      <>
        <path d="M4 6h16" />
        <path d="M4 12h16" />
        <path d="M4 18h16" />
      </>
    )
  };

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      text: "Hello, Srinivasan. What would you like to accomplish?"
    }
  ]);

  const [goal, setGoal] = useState("");
  const [loading, setLoading] = useState(false);
  const [health, setHealth] = useState(false);
  const [pending, setPending] = useState(null);
  const [activeRunId, setActiveRunId] = useState(null);
  const [activeView, setActiveView] = useState("chat");
  const [runs, setRuns] = useState([]);
  const [mobileNav, setMobileNav] = useState(false);

  const endRef = useRef(null);
  const pollTimeoutRef = useRef(null);

  function formatStatus(status) {
    return (status || "unknown")
      .replaceAll("_", " ")
      .replace(/\b\w/g, (letter) => letter.toUpperCase());
  }

  // Check backend health.
  useEffect(() => {
    async function checkHealth() {
      try {
        const response = await fetch(`${API_URL}/health`);
        const data = await readResponse(response);

        setHealth(response.ok && data.status === "healthy");
      } catch {
        setHealth(false);
      }
    }

    checkHealth();
  }, []);

  // Scroll to the latest conversation message.
  useEffect(() => {
    endRef.current?.scrollIntoView({
      behavior: "smooth"
    });
  }, [messages, loading, pending]);

  // Load run history.
  async function loadRuns() {
    try {
      const response = await fetch(`${API_URL}/runs?limit=20`);

      if (!response.ok) {
        throw new Error("Could not load run history.");
      }

      const data = await readResponse(response);
      setRuns(data.runs || []);
    } catch (error) {
      console.error("Run history error:", error);
    }
  }

  useEffect(() => {
    if (activeView === "history") {
      loadRuns();
    }
  }, [activeView]);

  // Poll for live progress.
  useEffect(() => {
    if (!activeRunId) {
      return;
    }

    let cancelled = false;

    async function checkProgress() {
      try {
        const response = await fetch(
          `${API_URL}/runs/${activeRunId}`
        );

        if (!response.ok) {
          throw new Error("Could not retrieve agent progress.");
        }

        const data = await readResponse(response);
        const state = data.state;

        if (!state || cancelled) {
          return;
        }

        setMessages((current) =>
          current.map((message) => {
            if (message.runId !== activeRunId) {
              return message;
            }

            return {
              ...message,
              text:
                state.final_answer ||
                `Agent status: ${formatStatus(state.status)}`,
              state
            };
          })
        );

        if (
          state.status === "paused_for_approval" &&
          state.pending_action
        ) {
          setPending({
            actionId: state.pending_action.action_id,
            toolName: state.pending_action.tool_name,
            runId: activeRunId
          });
        } else {
          setPending(null);
        }

        if (FINISHED_STATUSES.includes(state.status)) {
          setActiveRunId(null);
          setLoading(false);
          loadRuns();
          return;
        }
      } catch (error) {
        if (!cancelled) {
          console.error("Progress polling error:", error);
        }
      }

      if (!cancelled) {
        pollTimeoutRef.current = setTimeout(checkProgress, 2000);
      }
    }

    checkProgress();

    return () => {
      cancelled = true;

      if (pollTimeoutRef.current) {
        clearTimeout(pollTimeoutRef.current);
      }
    };
  }, [activeRunId]);

  // Start a new agent run.
  async function submitGoal(prompt = goal) {
    const text = prompt.trim();

    if (!text || loading || activeRunId || pending) {
      return;
    }

    const temporaryId = `temporary-${Date.now()}`;

    setMessages((current) => [
      ...current,
      {
        role: "user",
        text
      },
      {
        role: "assistant",
        text: "Starting your agent run...",
        state: null,
        runId: temporaryId
      }
    ]);

    setGoal("");
    setLoading(true);
    setPending(null);

    try {
      const response = await fetch(`${API_URL}/runs`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify({
          user_goal: text
        })
      });

      const data = await readResponse(response);

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data.detail,
            "The agent could not start this request."
          )
        );
      }

      if (!data.run_id) {
        throw new Error("The API did not return a run ID.");
      }

      setMessages((current) =>
        current.map((message) =>
          message.runId === temporaryId
            ? {
                ...message,
                text: "Agent is working on your request...",
                runId: data.run_id
              }
            : message
        )
      );

      setActiveRunId(data.run_id);
    } catch (error) {
      setMessages((current) =>
        current.map((message) =>
          message.runId === temporaryId
            ? {
                ...message,
                text: getErrorMessage(
                  error.message,
                  "The agent request failed."
                ),
                error: true,
                runId: null
              }
            : message
        )
      );

      setLoading(false);
    }
  }

  // Approve or reject a pending action.
  async function decideAction(decision) {
    if (!pending?.actionId || loading) {
      return;
    }

    const currentPending = pending;
    setLoading(true);

    try {
      const response = await fetch(
        `${API_URL}/approvals/${currentPending.actionId}/${decision}`,
        {
          method: "POST"
        }
      );

      const data = await readResponse(response);

      if (!response.ok) {
        throw new Error(
          getErrorMessage(
            data.detail,
            "Approval could not be processed."
          )
        );
      }

      const result = data.result || {};
      const state = result.state || null;

      setMessages((current) =>
        current.map((message) => {
          if (message.runId !== currentPending.runId) {
            return message;
          }

          return {
            ...message,
            text:
              result.answer ||
              (decision === "approve"
                ? "Action approved."
                : "Action rejected."),
            state
          };
        })
      );

      setPending(null);

      if (
        state?.status === "paused_for_approval" &&
        state.pending_action
      ) {
        setPending({
          actionId: state.pending_action.action_id,
          toolName: state.pending_action.tool_name,
          runId: currentPending.runId
        });

        setActiveRunId(null);
        setLoading(false);
      } else if (
        state &&
        ["running", "queued"].includes(state.status)
      ) {
        setActiveRunId(currentPending.runId);
        setLoading(true);
      } else {
        setActiveRunId(null);
        setLoading(false);
        loadRuns();
      }
    } catch (error) {
      setMessages((current) => [
        ...current,
        {
          role: "assistant",
          text: getErrorMessage(
            error.message,
            "Approval could not be processed."
          ),
          error: true
        }
      ]);

      setLoading(false);
    }
  }

  // Open a previous run from history.
  async function openRun(runId) {
    try {
      const response = await fetch(
        `${API_URL}/runs/${runId}`
      );

      const data = await readResponse(response);

      if (!response.ok) {
        throw new Error(
          getErrorMessage(data.detail, "Could not open this run.")
        );
      }

      const state = data.state || {};
      const run = data.run || {};

      const replay = {
        runId,
        user_goal: state.user_goal || "Previous agent run",
        status: run.status || state.status || "unknown",
        total_tokens:
          run.total_tokens ?? state.total_tokens ?? 0,
        iterations:
          run.iterations ?? state.iterations ?? 0,
        steps: data.steps || [],
        approvals: data.approvals || [],
        guard_decisions: data.guard_decisions || [],
        final_answer: state.final_answer || null
      };

      setMessages([
        {
          role: "assistant",
          text:
            replay.final_answer ||
            `Replaying previous run: ${replay.user_goal}`,
          state: replay,
          runId
        }
      ]);

      setActiveRunId(null);
      setPending(null);
      setLoading(false);
      setActiveView("chat");
    } catch (error) {
      alert(
        getErrorMessage(error.message, "Could not open this run.")
      );
    }
  }

  // Start a new conversation.
  function newChat() {
    setMessages([
      {
        role: "assistant",
        text: "Hello, Srinivasan. What would you like to accomplish?"
      }
    ]);

    setGoal("");
    setPending(null);
    setActiveRunId(null);
    setLoading(false);
    setActiveView("chat");
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${mobileNav ? "open" : ""}`}>
        <div className="brand">
          <div className="brand-mark">
            <span>✦</span>
          </div>

          <div>
            <strong>Operations</strong>
            <small>AI Agent</small>
          </div>
        </div>

        <button className="new-chat" onClick={newChat}>
          <Icon name="plus" size={17} />
          <span>New conversation</span>
        </button>

        <nav>
          <button
            className={activeView === "chat" ? "active" : ""}
            onClick={() => {
              setActiveView("chat");
              setMobileNav(false);
            }}
          >
            <Icon name="chat" />
            <span>Agent chat</span>
          </button>

          <button
            className={activeView === "history" ? "active" : ""}
            onClick={() => {
              setActiveView("history");
              setMobileNav(false);
            }}
          >
            <Icon name="history" />
            <span>Run history</span>
          </button>
        </nav>

        <div className="sidebar-footer">
          <div className="system-status">
            <span
              className={
                health ? "status-dot" : "status-dot offline"
              }
            />

            <div>
              <small>System status</small>
              <strong>
                {health
                  ? "All systems operational"
                  : "API offline"}
              </strong>
            </div>
          </div>
        </div>
      </aside>

      {mobileNav && (
        <button
          className="nav-backdrop"
          onClick={() => setMobileNav(false)}
          aria-label="Close navigation"
        />
      )}

      <main>
        <header>
          <button
            className="menu-button"
            onClick={() => setMobileNav(true)}
            aria-label="Open navigation"
          >
            <Icon name="menu" />
          </button>

          <div>
            <p>Workspace</p>
            <h1>
              {activeView === "chat"
                ? "Business Operations"
                : "Run history"}
            </h1>
          </div>

          <div className="reviewer">
            <span>Approver</span>
            <div className="avatar">S</div>
          </div>
        </header>

        {activeView === "chat" ? (
          <section className="chat-layout">
            <div className="conversation">
              <div className="messages">
                {messages.map((message, index) => (
                  <div
                    className={`message ${message.role}`}
                    key={message.runId || index}
                  >
                    {message.role === "assistant" && (
                      <div className="agent-avatar">
                        <span>O</span>
                      </div>
                    )}

                    <div className="message-content">
                      {message.role === "assistant" && (
                        <strong>Operations Agent</strong>
                      )}

                      <p
                        className={
                          message.error ? "error-text" : ""
                        }
                      >
                        {message.text}
                      </p>

                      {message.state && (
                        <div className="run-progress">
                          <div className="progress-summary">
                            <span>
                              Status:{" "}
                              <strong>
                                {formatStatus(message.state.status)}
                              </strong>
                            </span>

                            <span>
                              Tokens:{" "}
                              <strong>
                                {message.state.total_tokens ?? 0}
                              </strong>
                            </span>

                            <span>
                              Iterations:{" "}
                              <strong>
                                {message.state.iterations ?? 0}
                              </strong>
                            </span>

                            <span>
                              Cost: <strong>Not available</strong>
                            </span>
                          </div>

                          {message.state.steps?.length > 0 && (
                            <details className="step-details" open>
                              <summary>
                                {message.state.steps.length} recorded
                                execution step(s)
                              </summary>

                              {message.state.steps.map((step, i) => (
                                <div
                                  className="step"
                                  key={step.step_number ?? step.step ?? i}
                                >
                                  <span>
                                    {step.step_number ?? step.step ?? i + 1}
                                  </span>

                                  <div>
                                    <strong>
                                      {step.action ||
                                        step.tool ||
                                        "Recorded action"}
                                    </strong>

                                    <small>
                                      <b>Status:</b>{" "}
                                      {step.status || "Recorded"}
                                    </small>

                                    {step.thought && (
                                      <small>
                                        <b>Thought:</b> {step.thought}
                                      </small>
                                    )}

                                    {step.action_input && (
                                      <small>
                                        <b>Action Input:</b>{" "}
                                        {JSON.stringify(step.action_input)}
                                      </small>
                                    )}

                                    {step.observation != null && (
                                      <small>
                                        <b>Observation:</b>{" "}
                                        {typeof step.observation === "string"
                                          ? step.observation
                                          : JSON.stringify(step.observation)}
                                      </small>
                                    )}

                                    {step.risk_level && (
                                      <small>
                                        <b>Risk Level:</b>{" "}
                                        {step.risk_level}
                                      </small>
                                    )}

                                    {step.tokens != null && (
                                      <small>
                                        <b>Tokens:</b> {step.tokens}
                                      </small>
                                    )}

                                    {step.created_at && (
                                      <small>
                                        {String(step.created_at)}
                                      </small>
                                    )}
                                  </div>
                                </div>
                              ))}
                            </details>
                          )}

                          {message.state.approvals?.length > 0 && (
                            <details className="step-details">
                              <summary>
                                Approval history (
                                {message.state.approvals.length})
                              </summary>

                              {message.state.approvals.map(
                                (approval, i) => (
                                  <div
                                    className="step"
                                    key={approval.action_id || i}
                                  >
                                    <span>
                                      {approval.decision || "Recorded"}
                                    </span>

                                    <div>
                                      <strong>
                                        Reviewer:{" "}
                                        {approval.reviewer || "Unknown"}
                                      </strong>

                                      {approval.reviewed_at && (
                                        <small>
                                          {String(approval.reviewed_at)}
                                        </small>
                                      )}
                                    </div>
                                  </div>
                                )
                              )}
                            </details>
                          )}

                          {message.state.guard_decisions?.length > 0 && (
                            <details className="step-details">
                              <summary>
                                Safety checks (
                                {message.state.guard_decisions.length})
                              </summary>

                              {message.state.guard_decisions.map(
                                (guard, i) => (
                                  <div className="step" key={i}>
                                    <strong>
                                      {guard.guard_name || "Safety check"}
                                    </strong>

                                    <small>
                                      Decision:{" "}
                                      {guard.decision || "Recorded"}
                                    </small>
                                  </div>
                                )
                              )}
                            </details>
                          )}

                          {message.state.status ===
                            "paused_for_approval" && (
                            <p>
                              Waiting for human approval.
                            </p>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ))}

                {pending && (
                  <div className="approval-card">
                    <div className="approval-icon">
                      <Icon name="shield" size={22} />
                    </div>

                    <div className="approval-copy">
                      <strong>Approval required</strong>

                      <p>
                        <b>
                          {pending.toolName || "Sensitive action"}
                        </b>{" "}
                        is waiting for your review.
                      </p>

                      <small>Reviewer: Srinivasan</small>
                    </div>

                    <div className="approval-actions">
                      <button
                        className="reject"
                        onClick={() => decideAction("reject")}
                        disabled={loading}
                      >
                        Reject
                      </button>

                      <button
                        className="approve"
                        onClick={() => decideAction("approve")}
                        disabled={loading}
                      >
                        Approve
                      </button>
                    </div>
                  </div>
                )}

                {loading && (
                  <div className="message assistant">
                    <div className="agent-avatar">
                      <span>O</span>
                    </div>

                    <div className="typing">
                      <i />
                      <i />
                      <i />
                    </div>
                  </div>
                )}

                <div ref={endRef} />
              </div>

              <div className="composer-wrap">
                {messages.length === 1 && (
                  <div className="quick-actions">
                    {quickActions.map((action) => (
                      <button
                        key={action.title}
                        onClick={() => submitGoal(action.prompt)}
                        disabled={
                          loading || Boolean(activeRunId) || Boolean(pending)
                        }
                      >
                        <span>
                          <b>{action.title}</b>
                          <small>{action.description}</small>
                        </span>

                        <Icon name="send" size={16} />
                      </button>
                    ))}
                  </div>
                )}

                <form
                  className="composer"
                  onSubmit={(event) => {
                    event.preventDefault();
                    submitGoal();
                  }}
                >
                  <textarea
                    value={goal}
                    onChange={(event) =>
                      setGoal(event.target.value)
                    }
                    onKeyDown={(event) => {
                      if (
                        event.key === "Enter" &&
                        !event.shiftKey
                      ) {
                        event.preventDefault();
                        submitGoal();
                      }
                    }}
                    placeholder="Ask the agent to complete a business task..."
                    rows="1"
                    disabled={
                      loading ||
                      Boolean(activeRunId) ||
                      Boolean(pending)
                    }
                  />

                  <button
                    type="submit"
                    disabled={
                      !goal.trim() ||
                      loading ||
                      Boolean(activeRunId) ||
                      Boolean(pending)
                    }
                    aria-label="Send message"
                  >
                    <Icon name="send" size={18} />
                  </button>
                </form>
              </div>
            </div>
          </section>
        ) : (
          <section className="history-layout">
            <div className="history-head">
              <div>
                <p>Audit trail</p>
                <h2>Recent agent runs</h2>
              </div>

              <button onClick={loadRuns}>
                Refresh
              </button>
            </div>

            <div className="run-table">
              {runs.length === 0 ? (
                <div className="empty-state">
                  <Icon name="history" size={28} />
                  <h3>No runs found</h3>

                  <p>
                    Start a conversation to create an agent run.
                  </p>
                </div>
              ) : (
                runs.map((run) => (
                  <button
                    className="run-row"
                    key={run.run_id}
                    onClick={() => openRun(run.run_id)}
                  >
                    <div
                      className={`run-status ${run.status}`}
                    >
                      <span />
                    </div>

                    <div className="run-info">
                      <strong>
                        {run.user_goal || "Open run details"}
                      </strong>

                      <small>{run.run_id}</small>
                    </div>

                    <div className="run-meta">
                      <strong>
                        {run.total_steps ?? 0} steps
                      </strong>

                      <small>
                        {run.updated_at ||
                          run.started_at ||
                          ""}
                      </small>
                    </div>
                  </button>
                ))
              )}
            </div>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
