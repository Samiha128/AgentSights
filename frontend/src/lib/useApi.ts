"use client";

import { useCallback, useEffect, useState } from "react";
import { errorMessage } from "./mappers";

/**
 * Runs an async loader once and tracks loading / error / data. A failure is SHOWN (with `reload`), never replaced by
 * fake data: demo numbers hid real bugs. The loader is read through a ref-free closure on purpose: pass a stable function.
 */
export function useApi<T>(loader: () => Promise<T>, failureText = "Could not load this page.") {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const reload = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setData(await loader());
    } catch (err) {
      setError(errorMessage(err, failureText));
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  return { data, loading, error, reload };
}
