const button = document.querySelector("#analyze");
const status = document.querySelector("#status");
const report = document.querySelector("#report");
const findings = document.querySelector("#findings");
const download = document.querySelector("#download");
const endpoint = "https://privacyguard-bm9a.onrender.com/api/analyze/text";
const numberFormat = new Intl.NumberFormat();
const severityOrder = {high: 0, medium: 1, low: 2};

function showReport(result) {
  const clauseCount = result.clauses.length;
  const findingCount = result.findings.length;
  document.querySelector("#clause-count").textContent = numberFormat.format(clauseCount);
  document.querySelector("#finding-count").textContent = numberFormat.format(findingCount);
  document.querySelector("#empty").hidden = findingCount > 0;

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
  if (download.hasAttribute("href")) URL.revokeObjectURL(download.href);
  download.href = URL.createObjectURL(
    new Blob([JSON.stringify(result, null, 2)], {type: "application/json"}),
  );
  report.hidden = false;
  status.className = "visually-hidden";
  status.textContent = `Review complete. Policy sections reviewed: ${clauseCount}. Points to check: ${findingCount}.`;
}

function readPolicy() {
  const selected = window.getSelection()?.toString().trim();
  const article = document.querySelector("main, article, [role=main]");
  return selected || (article ?? document.body)?.innerText.trim() || "";
}

button.addEventListener("click", async () => {
  button.disabled = true;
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

    status.textContent = "Analyzing… The online service may take a minute to wake up.";
    let response;
    try {
      response = await fetch(endpoint, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({text}),
        signal: AbortSignal.timeout(90000),
      });
    } catch {
      throw new Error("PrivacyGuard’s online service did not respond. Try again in a moment.");
    }
    const result = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(typeof result?.detail === "string"
        ? result.detail
        : "PrivacyGuard could not complete the analysis. Try again.");
    }
    if (!result || !Array.isArray(result.clauses) || !Array.isArray(result.findings)) {
      throw new Error("PrivacyGuard returned an unexpected response. Try again.");
    }
    showReport(result);
  } catch (error) {
    status.className = "error";
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
