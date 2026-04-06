import { useEffect, DependencyList } from "react";

/**
 * Executa `effect` `delay` ms apos a ultima mudanca em `deps`.
 * O cleanup retornado pelo effect e executado antes da proxima chamada
 * (util para abortar requisicoes em voo via AbortController).
 */
export function useDebouncedEffect(
  effect: () => void | (() => void),
  deps: DependencyList,
  delay: number
) {
  useEffect(() => {
    let cleanup: void | (() => void);
    const handle = setTimeout(() => {
      cleanup = effect();
    }, delay);
    return () => {
      clearTimeout(handle);
      if (typeof cleanup === "function") cleanup();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, delay]);
}
