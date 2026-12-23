import Compare from "./Compare.jsx";
import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  ScanText,
  History,
  CircleHelp,
  FileText,
  Link2,
  UploadCloud,
  LockKeyhole,
  ArrowRight,
  FlaskConical,
  X,
  LoaderCircle,
  TriangleAlert,
  ChartNoAxesColumn,
  ArrowLeft,
  Download,
  Trash2,
  ChevronRight,
  FileSearch,
  BookOpenCheck,
  ClipboardList,
} from "lucide-react";
import Chart from "chart.js/auto";
import "@fontsource-variable/inter/index.css";
import "@fontsource-variable/manrope/index.css";
import guard from "./guard.svg";
import "./style.css";

const modes = {
  text: ["Paste text", FileText],
  url: ["Website URL", Link2],
  pdf: ["Upload PDF", UploadCloud],
};
const sources = {
  text: "Pasted text",
  url: "Website URL",
  pdf: "PDF document",
};
const sample = `We collect your name, email address and device information when you sign up for an account.

We share your personal information with advertising partners for marketing purposes.

We use reasonable security measures to protect your personal information.

You can request deletion of your personal data by emailing our privacy team.`;
const fmt = (date) =>
  new Date(date).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
async function api(path, options) {
  let res;
  try {
    res = await fetch("/api" + path, options);
  } catch {
    throw Error("Cannot reach the server. Check that FastAPI is running.");
  }
  if (res.status === 204) return;
  const body = await res.json().catch(() => null);
  if (!res.ok || !body)
    throw Error(
      typeof body?.detail === "string"
        ? body.detail
        : body?.detail?.[0]?.msg ||
            "Analysis service unavailable. Check the local backend.",
    );
  return body;
}
function download(item) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(item, null, 2)], { type: "application/json" }),
  );
  link.download = "PrivacyGuard-" + item.created.slice(0, 10) + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}
function Input({ open }) {
  const [mode, setMode] = useState("text"),
    [text, setText] = useState(""),
    [url, setUrl] = useState("");
  const [pdf, setPdf] = useState(null),
    [save, setSave] = useState(false),
    [busy, setBusy] = useState(false);
  const [error, setError] = useState(""),
    [drag, setDrag] = useState(false);
  function pick(file) {
    if (!file) return;
    const message = !file.name.toLowerCase().endsWith(".pdf")
      ? "Choose a PDF file."
      : file.size > 5242880
        ? "Choose a PDF smaller than 5 MiB."
        : "";
    setError(message);
    setPdf(message ? null : file);
  }

  async function submit(e) {
    e.preventDefault();
    setError("");
    if (
      mode === "text" &&
      (text.trim().length < 40 || text.trim().split(/\s+/).length < 7)
    )
      return setError(
        "Paste at least 40 characters and seven words of policy text.",
      );
    if (mode === "url" && !/^https?:\/\//i.test(url.trim()))
      return setError("Enter a full URL starting with https:// or http://.");
    if (mode === "pdf" && !pdf) return setError("Select a PDF to analyze.");
    const options = { method: "POST" };
    if (mode === "pdf") {
      options.body = new FormData();
      options.body.append("file", pdf);
    } else {
      options.headers = { "Content-Type": "application/json" };
      options.body = JSON.stringify(
        mode === "url" ? { url: url.trim() } : { text },
      );
    }
    setBusy(true);
    try {
      const query = new URLSearchParams({ save: String(save) });
      const result = await api("/analyze/" + mode + "?" + query, options);
      setSave(false);
      open(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <div className="intro">
        <div>
          <div className="eyebrow">
            <span />
            Policy analyzer
          </div>
          <h1>
            Understand your privacy<span>.</span>
          </h1>
          <p>
            Check a privacy policy for potential risks, data practices,
            <br className="wide" /> and missing disclosures.
          </p>
        </div>
        <img src={guard} alt="" />
      </div>
      <form onSubmit={submit} className="card editor">
        <fieldset disabled={busy}>
          <div className="tabs">
            {Object.entries(modes).map(([id, [label, Icon]]) => (
              <button
                type="button"
                key={id}
                aria-pressed={id === mode}
                onClick={() => {
                  setMode(id);
                  setError("");
                }}
              >
                <Icon />
                {label}
              </button>
            ))}
          </div>
          <div className="field">
            {mode === "text" ? (
              <>
                <div className="row">
                  <label htmlFor="policy">Privacy policy text</label>
                  <button
                    type="button"
                    className="link"
                    onClick={() => {
                      setText(text ? "" : sample);
                      setError("");
                    }}
                  >
                    {text ? (
                      <>
                        <X />
                        Clear text
                      </>
                    ) : (
                      <>
                        <FlaskConical />
                        Try sample policy
                      </>
                    )}
                  </button>
                </div>
                <div className="box">
                  <textarea
                    id="policy"
                    placeholder="Paste the privacy policy here…"
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    maxLength={150000}
                  />
                  <small>
                    {text.length.toLocaleString()} / 150,000 characters
                  </small>
                </div>
              </>
            ) : mode === "url" ? (
              <>
                <label htmlFor="url">Privacy policy URL</label>
                <input
                  id="url"
                  type="url"
                  placeholder="https://example.com/privacy"
                  value={url}
                  maxLength={4096}
                  onChange={(e) => setUrl(e.target.value)}
                />
                <p>
                  Use a public link to the policy itself. For pages that require
                  JavaScript, paste the text instead.
                </p>
              </>
            ) : (
              <>
                <label
                  className={"drop " + (drag ? "drag" : "")}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDrag(true);
                  }}
                  onDragLeave={() => setDrag(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDrag(false);
                    if (!busy) pick(e.dataTransfer.files[0]);
                  }}
                >
                  <input
                    type="file"
                    accept=".pdf"
                    onChange={(e) => pick(e.target.files[0])}
                  />
                  <UploadCloud />
                  <b>{pdf?.name || "Drop a PDF here or browse files"}</b>
                  <small>
                    {pdf
                      ? "Click to replace"
                      : "Selectable text only · Up to 5 MiB and 100 pages"}
                  </small>
                </label>
              </>
            )}
            {error && <p role="alert">{error}</p>}
          </div>
          <div className="actions row">
            <label className="switch">
              <input
                type="checkbox"
                checked={save}
                onChange={(e) => setSave(e.target.checked)}
              />
              <i />
              Save to history
            </label>
            <button className="primary" type="submit">
              {busy ? (
                <>
                  <LoaderCircle className="spin" />
                  Analyzing…
                </>
              ) : (
                <>
                  Analyze policy
                  <ArrowRight />
                </>
              )}
            </button>
          </div>
        </fieldset>
      </form>
      <div className="privacy">
        <LockKeyhole />{" "}
        {save
          ? "This analysis will be saved on this device."
          : "Analyzed locally. This policy won’t be added to history."}
      </div>
      <section className="benefits">
        {[
          [
            FileSearch,
            "Data practices",
            "See what data is collected and shared.",
          ],
          [
            TriangleAlert,
            "Potential risks",
            "Spot language worth a closer look.",
          ],
          [BookOpenCheck, "Evidence", "Read the clauses behind each finding."],
        ].map(([Icon, title, copy]) => (
          <div key={title}>
            <Icon />
            <div>
              <b>{title}</b>
              <p>{copy}</p>
            </div>
          </div>
        ))}
      </section>
    </>
  );
}
function Stats({ counts }) {
  const ref = useRef();
  useEffect(() => {
    const entries = Object.entries(counts).sort((a, b) => b[1] - a[1]);
    const chart = new Chart(ref.current, {
      type: "bar",
      data: {
        labels: entries.map(([k]) =>
          k.length > 23 ? k.slice(0, 21) + "…" : k,
        ),
        datasets: [
          {
            label: "Clauses",
            data: entries.map(([, n]) => n),
            backgroundColor: "#0d9983",
            borderRadius: 5,
            barThickness: 13,
          },
        ],
      },
      options: {
        maintainAspectRatio: false,
        indexAxis: "y",
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: { title: (items) => entries[items[0].dataIndex][0] },
          },
        },
        scales: {
          x: { beginAtZero: true, ticks: { precision: 0 } },
          y: { grid: { display: false } },
        },
      },
    });
    return () => chart.destroy();
  }, [counts]);
  return (
    <div className="chart">
      <canvas ref={ref} aria-label="Clause counts per category" />
    </div>
  );
}
function Results({ item, back }) {
  const [filter, setFilter] = useState(""),
    [limit, setLimit] = useState(25);
  const clauses = item.clauses.filter(
    (c) => !filter || c.categories.includes(filter),
  );
  return (
    <div className="page">
      <button className="link" onClick={back}>
        <ArrowLeft />
        Back
      </button>
      <div className="row">
        <h1>Policy analysis</h1>
        <button className="primary" onClick={() => download(item)}>
          <Download />
          Download JSON
        </button>
      </div>
      <p>
        {item.website_name || (item.source === "url" ? "Website name unavailable" : sources[item.source])} · {fmt(item.created)} · {item.clauses.length}{" "}
        clauses · {item.id ? "Saved" : "Unsaved"}
      </p>
      <div className="grid">
        <section className="card">
          <h2>
            <FileSearch />
            Findings ({item.findings.length})
          </h2>
          {!item.findings.length && (
            <p>No configured review rules were triggered.</p>
          )}
          {item.findings.map((f) => (
            <article key={f.id}>
              <div className="row">
                <b>{f.title}</b>
                <span className={"badge " + f.severity}>{f.severity}</span>
              </div>
              <p>{f.explanation}</p>
              <small>{f.category}</small>
              {f.evidence.length > 0 && (
                <details>
                  <summary>
                    View {f.kind === "missing" ? "related clauses" : "evidence"}{" "}
                    ({f.evidence.length})
                  </summary>
                  {f.evidence.map((e) => (
                    <blockquote key={e.clause_id}>
                      <strong>Clause {e.clause_id}</strong> {e.text}
                    </blockquote>
                  ))}
                </details>
              )}
            </article>
          ))}
          <small>{item.notice}</small>
        </section>
        <section className="card">
          <h2>
            <ChartNoAxesColumn />
            Category breakdown
          </h2>
          <Stats counts={item.category_counts} />
          <small>One clause may have several categories.</small>
        </section>
      </div>
      <section className="card">
        <div className="row">
          <h2>
            <ClipboardList />
            Clauses ({clauses.length})
          </h2>
          <select
            aria-label="Filter by category"
            value={filter}
            onChange={(e) => {
              setFilter(e.target.value);
              setLimit(25);
            }}
          >
            <option value="">All categories</option>
            {Object.entries(item.category_counts).map(([k, n]) => (
              <option key={k} value={k}>
                {k} ({n})
              </option>
            ))}
          </select>
        </div>
        {clauses.slice(0, limit).map((c) => (
          <article key={c.id}>
            <small>Clause {c.id}</small>
            <p>{c.text}</p>
            {c.categories.map((k) => (
              <span className="tag" key={k}>
                {k}
              </span>
            ))}
          </article>
        ))}
        {clauses.length > limit && (
          <button className="link" onClick={() => setLimit(limit + 25)}>
            Show more clauses
          </button>
        )}
      </section>
    </div>
  );
}
function Saved({ open, start }) {
  const [items, setItems] = useState(null),
    [error, setError] = useState("");
  useEffect(() => {
    api("/analyses")
      .then(setItems)
      .catch((e) => setError(e.message));
  }, []);
  async function action(item, remove) {
    if (remove && !confirm("Delete this saved analysis and its evidence?"))
      return;
    try {
      setError("");
      const data = await api("/analyses/" + item.id, {
        method: remove ? "DELETE" : "GET",
      });
      if (remove) setItems(items.filter((i) => i.id !== item.id));
      else open(data);
    } catch (err) {
      setError(err.message);
    }
  }
  return (
    <div className="page">
      <div className="row">
        <h1>Analysis history</h1>
        <button className="primary" onClick={start}>
          New analysis
          <ArrowRight />
        </button>
      </div>
      <p>Analyses saved on this device.</p>
      <section className="card">
        {error && <p role="alert">{error}</p>}
        {!items && !error && "Loading history…"}
        {items?.length === 0 && (
          <p>
            No saved analyses yet. Turn on “Save to history” when analyzing a
            policy.
          </p>
        )}
        {items?.map((item) => (
          <article key={item.id} className="row history">
            <button onClick={() => action(item)}>
              <FileText />
              {item.website_name || (item.source === "url" ? "Website name unavailable" : sources[item.source])} · {fmt(item.created)}
              <ChevronRight />
            </button>
            <button
              aria-label="Delete analysis"
              onClick={() => action(item, true)}
            >
              <Trash2 />
            </button>
          </article>
        ))}
      </section>
    </div>
  );
}
function App() {
  const [page, setPage] = useState("Analyzer"),
    [item, setItem] = useState(null);
  const dialog = useRef();
  const [linkError, setLinkError] = useState("");
  useEffect(() => {
    const id = new URLSearchParams(window.location.hash.slice(1)).get("analysis");
    if (!id) return;
    let active = true;
    setPage("History");
    api("/analyses/" + encodeURIComponent(id))
      .then((analysis) => { if (active) setItem(analysis); })
      .catch((error) => { if (active) setLinkError(error.message); });
    return () => { active = false; };
  }, []);
  const [draft, setDraft] = useState(0);
  function go(tab) {
    setLinkError("");
    if (window.location.hash) window.history.replaceState(null, "", window.location.pathname);
    setPage(tab);
    setItem(null);
    window.scrollTo(0, 0);
  }
  function open(data) {
    setItem(data);
    window.scrollTo(0, 0);
  }
  return (
    <>
      <header>
        <div className="bar">
          <button className="brand" onClick={() => go("Analyzer")}>
            <ShieldCheck />
            <span>
              Privacy<em>Guard</em>
            </span>
          </button>
          <nav>
            {[
              [ScanText, "Analyzer"],
              [History, "History"],
              [ClipboardList, "Compare"],
            ].map(([Icon, name]) => (
              <button
                key={name}
                aria-current={page === name ? "page" : undefined}
                onClick={() => go(name)}
              >
                <Icon />
                {name}
              </button>
            ))}
          </nav>
          <button className="help" onClick={() => dialog.current.showModal()}>
            <CircleHelp />
            How it works
          </button>
        </div>
      </header>
      <main>
        {linkError && <p role="alert">{linkError}</p>}
        <div hidden={page !== "Analyzer" || !!item}>
          <Input key={draft} open={open} />
        </div>
        {item ? (
          <Results item={item} back={() => go(page)} />
        ) : (
          page === "History" && (
            <Saved
              open={open}
              start={() => {
                setDraft(draft + 1);
                go("Analyzer");
              }}
            />
          )
        )}
        {page === "Compare" && <Compare api={api} formatDate={fmt} sources={sources} start={() => go("Analyzer")} />}
      </main>
      <dialog ref={dialog}>
        <div className="row">
          <h2>How it works</h2>
          <button aria-label="Close" onClick={() => dialog.current.close()}>
            <X />
          </button>
        </div>
        <p>
          Paste an English policy, enter a public URL, or upload a PDF with
          selectable text.
        </p>
        <p>
          PrivacyGuard groups clauses into ten categories using logistic
          regression. Four rules check advertising disclosures, retention,
          access or deletion instructions, and security language.
        </p>
        <p>
          Review the evidence before drawing conclusions. Wording can be missed,
          and the analysis cannot determine legal compliance.
        </p>
        <p>
          Processing runs on your local backend. URL analysis contacts the
          website. Saving keeps the extracted text and findings in local history
          until deleted.
        </p>
      </dialog>
    </>
  );
}
createRoot(document.getElementById("root")).render(<App />);
