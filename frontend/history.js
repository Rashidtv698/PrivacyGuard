const prefix = "privacyguard:analysis:";

export function saveAnalysis(result) {
  const item = { ...result, id: crypto.randomUUID() };
  try {
    localStorage.setItem(prefix + item.id, JSON.stringify(item));
  } catch {
    return result;
  }
  return item;
}

export function getAnalysis(id) {
  const item = JSON.parse(localStorage.getItem(prefix + id));
  if (!item) throw Error("This analysis is missing from this browser.");
  return item;
}

export function listAnalyses() {
  return Object.keys(localStorage)
    .filter(key => key.startsWith(prefix))
    .map(key => JSON.parse(localStorage.getItem(key)))
    .filter(Boolean)
    .sort((a, b) => b.created.localeCompare(a.created));
}

export function deleteAnalysis(id) {
  localStorage.removeItem(prefix + id);
}
