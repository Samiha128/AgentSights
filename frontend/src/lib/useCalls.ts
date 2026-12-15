"use client";

import { useCallback, useEffect, useState } from "react";
import { errorMessage, mapCall } from "./mappers";
import type { CallRow } from "./types";

/** Loads a list of calls from the API. A failure is SHOWN (with a retry), never hidden behind fake data. */
export function useCalls(fetcher: () => Promise<unknown[]>) {
  const [calls, setCalls] = useState<CallRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setCalls((await fetcher()).map(mapCall));
    } catch (err) {
      setError(errorMessage(err, "Could not load the calls."));
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return { calls, loading, error, reload: load };
}
