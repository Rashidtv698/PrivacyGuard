const button = document.querySelector("#analyze");
const status = document.querySelector("#status");
const findings = document.querySelector("#findings");
const full = document.querySelector("#full");

function readPolicy() {
  const selected = window.getSelection()?.toString().trim();
  const article = document.querySelector("main, article, [role=main]");
  return selected || (article ?? document.body)?.innerText.trim() || "";
}

button.addEventListener("click", async () => {
  button.disabled = true;
  const save = document.querySelector("#save").checked;
  findings.replaceChildren();
  findings.hidden = true;
  full.hidden = true;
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
    status.textContent = result.clauses.length + " clauses reviewed · " +
      result.findings.length + " review prompts. Save to history to reopen the full analysis.";
    for (const finding of result.findings.slice(0, 4)) {
      const item = document.createElement("li");
      item.textContent = finding.title + " (" + finding.severity + ")";
      findings.append(item);
    }
    findings.hidden = result.findings.length === 0;
    if (result.id) {
      status.textContent = result.clauses.length + " clauses reviewed · " +
        result.findings.length + " review prompts. Saved locally.";
      full.href = "http://127.0.0.1:5173/#analysis=" + encodeURIComponent(result.id);
      full.hidden = false;
    }
  } catch (error) {
    status.textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
