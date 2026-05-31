import { useState, useCallback } from "react";

export interface NavTarget {
  page: number;
  bbox?: number[];
}

export function usePdfNavigation() {
  const [target, setTarget] = useState<NavTarget | null>(null);
  const navigate = useCallback((page: number, bbox?: number[]) => {
    setTarget({ page, bbox });
  }, []);
  return { target, navigate, clearTarget: () => setTarget(null) };
}
