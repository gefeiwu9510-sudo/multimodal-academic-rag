import { useState, useCallback } from "react";

export interface NavTarget {
  page: number;
  bbox?: number[];
  excerpt?: string;
  seq: number;
}

export function usePdfNavigation() {
  const [target, setTarget] = useState<NavTarget | null>(null);
  const navigate = useCallback((page: number, bbox?: number[], excerpt?: string) => {
    setTarget({ page, bbox, excerpt, seq: Date.now() });
  }, []);
  return { target, navigate, clearTarget: () => setTarget(null) };
}
