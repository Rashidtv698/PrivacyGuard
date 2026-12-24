const button = document.querySelector("#analyze");
const status = document.querySelector("#status");
const report = document.querySelector("#report");
const findings = document.querySelector("#findings");
const full = document.querySelector("#full");
const numberFormat = new Intl.NumberFormat();
const severityOrder = {high: 0, medium: 1, low: 2};

function showReport(result) {
  const clauseCount = result.clauses.length;
  const findingCount = result.findings.length;
  document.querySelector("#clause-count").textContent = numberFormat.format(clauseCount);
  document.querySelector("#finding-count").textContent = numberFormat.format(findingCount);
  document.querySelector("#empty").hidden = findingCount > 0;
  document.querySelector("#report-note").textContent = result.id
    ? "Saved to local history."
    : "To open the full analysis, select Save to local history and run it again.";

  const ordered = [...result.findings].sort((a, b) =>
    (severityOrder[a.severity] ?? 3) - (severityOrder[b.severity] ?? 3)
  );
  findings.replaceChildren();
  for (const finding of ordered) {
    const item = document.createElement("li");
    item.dataset.severity = finding.severity;
    const badge = document.createElement("span");
    badge.className = "severity";
    badge.textContent = finding.severity + " priority";
    const title = document.createElement("h3");
    title.textContent = finding.title;
    const explanation = document.createElement("p");
    explanation.textContent = finding.explanation;
    item.append(badge, title, explanation);
    findings.append(item);
  }
  findings.hidden = findingCount === 0;
  full.hidden = !result.id;
  if (result.id) {
    full.href = "http://127.0.0.1:5173/#analysis=" + encodeURIComponent(result.id);
  }
  report.hidden = false;
  status.className = "visually-hidden";
  status.textContent = `Review complete. ${clauseCount} clauses reviewed. Review prompts: ${findingCount}.`;
}

function readPolicy() {
  const selected = window.getSelection()?.toString().trim();
  const article = document.querySelector("main, article, [role=main]");
  return selected || (article ?? document.body)?.innerText.trim() || "";
}

button.addEventListener("click", async () => {
  button.disabled = true;
  const save = document.querySelector("#save").checked;
  report.hidden = true;
  status.className = "";
  status.textContent = "Reading the active page…";

  try {
    const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
    if (!tab?.id || !/^https?:\/\//i.test(tab.url ?? "")) {
      throw new Error("Open a website privacy policy first.");
    }
    const [{result: text}] = await chrome.scripting.executeScript({
      target: {tabId: tab.id},
      func: readPolicy,
    });
    if (text.length < 40 || text.length > 150000) {
      throw new Error("Highlight a policy passage between 40 and 150,000 characters.");
    }

    status.textContent = "Analyzing with the local backend…";
    const query = new URLSearchParams({
      save: String(save),
      website_name: new URL(tab.url).hostname.replace(/^www\./, "").slice(0, 120),
    });
    let response;
    try {
      response = await fetch("http://127.0.0.1:8000/analyze/text?" + query, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({text}),
        signal: AbortSignal.timeout(45000),
      });
    } catch {
      throw new Error("The local API did not respond. Check that PrivacyGuard is running.");
    }
    const result = await response.json();
    if (!response.ok) {
      throw new Error(typeof result.detail === "string" ? result.detail : "Analysis failed.");
    }
    showReport(result);
  } catch (error) {
    status.className = "error";
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
