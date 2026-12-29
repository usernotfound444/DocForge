export type Switch = { current: boolean };
export type Recovery = { operation: string; files: string[]; batch: boolean };

// Deliberately whitelist only source paths and the operation, never options.
export function checkpoint(
  operation: string,
  pending: Set<string[]>,
  batch: boolean,
): Recovery {
  return { operation, files: [...pending].flat(), batch };
}
export async function drain(
  jobs: string[][],
  workers: number,
  stop: Switch,
  pause: Switch,
  execute: (paths: string[]) => Promise<void>,
) {
  let next = 0;
  const worker = async () => {
    while (next < jobs.length && !stop.current) {
      while (pause.current && !stop.current)
        await new Promise((r) => setTimeout(r, 150));
      if (stop.current || next >= jobs.length) return;
      await execute(jobs[next++]);
    }
  };
  await Promise.all(
    Array.from({ length: Math.min(3, Math.max(1, workers)) }, worker),
  );
}
