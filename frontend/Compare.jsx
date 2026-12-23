import {useEffect, useState} from "react";

export default function Compare({api, formatDate, sources, start}) {
  const [items, setItems] = useState(null);
  const [before, setBefore] = useState("");
  const [after, setAfter] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [filter, setFilter] = useState("changed");
  const [limit, setLimit] = useState(25);

  useEffect(() => {
    api("/analyses").then(setItems).catch(err => setError(err.message));
  }, [api]);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setResult(null);
    try {
      setResult(await api("/compare", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({before, after}),
      }));
      setLimit(25);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  const kinds = ["modified", "added", "removed", "unchanged"];
  const changes = result?.clause_changes ?? [];
  const visible = changes.filter(change =>
    filter === "changed" ? change.kind !== "unchanged" : change.kind === filter
  );
  return (
    <div className="page">
      <h1>Compare policy versions</h1>
      <p>Select the earlier and later analyses to see how the policy changed.</p>
      <form className="card" onSubmit={submit}>
        {error && <p role="alert">{error}</p>}
        {!items && !error && <p role="status">Loading history…</p>}
        {items?.length < 2 && (
          <>
            <p>Save two analyses to history before comparing them.</p>
            <button type="button" className="link" onClick={start}>Go to analyzer</button>
          </>
        )}
        {items?.length >= 2 && (
          <>
            <div className="grid">
              {[
                ["Earlier version", before, after, setBefore],
                ["Later version", after, before, setAfter],
              ].map(([label, selected, other, setSelected]) => (
                <label key={label}>
                  {label}
                  <select className="version-select" value={selected} disabled={busy}
                    onChange={event => {
                      setSelected(event.target.value);
                      setResult(null);
                      setError("");
                    }}>
                    <option value="">Choose a saved analysis</option>
                    {items.map(item => (
                      <option key={item.id} value={item.id} disabled={item.id === other}>
                        {item.website_name || sources[item.source]} · {formatDate(item.created)} · {item.id.slice(0, 8)}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            <button className="primary" disabled={!before || !after || before === after || busy}>
              {busy ? "Comparing…" : "Compare versions"}
            </button>
          </>
        )}
      </form>
      {result && (
        <section className="card comparison-results">
          <div className="row">
            <h2>Clause changes</h2>
            <select aria-label="Filter changes" value={filter} onChange={event => {
              setFilter(event.target.value);
              setLimit(25);
            }}>
              <option value="changed">All changes</option>
              {kinds.map(kind => <option key={kind} value={kind}>{kind}</option>)}
            </select>
          </div>
          <p>{kinds.map(kind => changes.filter(c => c.kind === kind).length + " " + kind).join(" · ")}</p>
          <p>{result.added_rules.length} new review prompts · {result.removed_rules.length} cleared review prompts</p>
          {!visible.length && <p>No clauses match this filter.</p>}
          {visible.slice(0, limit).map((change, i) => (
            <article key={i}>
              <span className="badge">{change.kind}</span>
              <div className="grid">
                {["before", "after"].map((side, j) => (
                  <div key={side}>
                    <small>{j === 0 ? "Earlier" : "Later"}</small>
                    <p>{change[side]?.text ?? "—"}</p>
                  </div>
                ))}
              </div>
            </article>
          ))}
          {visible.length > limit && (
            <button className="link" onClick={() => setLimit(limit + 25)}>Show more clauses</button>
          )}
        </section>
      )}
    </div>
  );
}
