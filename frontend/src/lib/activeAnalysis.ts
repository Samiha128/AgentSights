const STORAGE_KEY = "agentsights:analysis-active";
const MAX_AGE_MS = 30 * 60 * 1000;

interface ActiveAnalysisRecord {
  startedAt: number;
}

function getStorage(): Storage | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function startAnalysis(): void {
  const storage = getStorage();
  if (!storage) return;

  const record: ActiveAnalysisRecord = { startedAt: Date.now() };
  try {
    storage.setItem(STORAGE_KEY, JSON.stringify(record));
  } catch {
    // Storage can be unavailable in private mode or when the quota is full.
  }
}

export function finishAnalysis(): void {
  const storage = getStorage();
  if (!storage) return;

  try {
    storage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore storage failures.
  }
}

export function isAnalysisInProgress(): boolean {
  const storage = getStorage();
  if (!storage) return false;

  try {
    const raw = storage.getItem(STORAGE_KEY);
    if (!raw) return false;

    const parsed = JSON.parse(raw) as Partial<ActiveAnalysisRecord>;
    if (typeof parsed.startedAt !== "number") {
      storage.removeItem(STORAGE_KEY);
      return false;
    }

    // Files live in memory only, so a very old flag is stale after a reload.
    if (Date.now() - parsed.startedAt > MAX_AGE_MS) {
      storage.removeItem(STORAGE_KEY);
      return false;
    }

    return true;
  } catch {
    return false;
  }
}
