import { expect, it } from "vitest";
import { checkpoint, drain } from "./queue";
it("stops after the active file", async () => {
  const stop = { current: false },
    seen: string[] = [];
  await drain([["a"], ["b"]], 1, stop, { current: false }, async ([file]) => {
    seen.push(file);
    stop.current = true;
  });
  expect(seen).toEqual(["a"]);
});
it("holds pending jobs while paused and cancels safely", async () => {
  const stop = { current: false },
    pause = { current: true };
  const run = drain([["a"]], 2, stop, pause, async () => {
    throw Error("unexpected execution");
  });
  stop.current = true;
  await run;
});
it("checkpoints unfinished files without credentials", () => {
  const a = ["a"],
    b = ["b"],
    pending = new Set([a, b]);
  pending.delete(a);
  expect(checkpoint("Protect", pending, true)).toEqual({
    operation: "Protect",
    files: ["b"],
    batch: true,
  });
});
it("consumes each queued input once with a concurrency limit", async () => {
  const seen: string[] = [],
    jobs = Array.from({ length: 11 }, (_, i) => [String(i)]);
  let active = 0,
    peak = 0;
  await drain(
    jobs,
    9,
    { current: false },
    { current: false },
    async ([path]) => {
      peak = Math.max(++active, peak);
      await Promise.resolve();
      seen.push(path);
      active--;
    },
  );
  expect(peak).toBe(3);
  expect(new Set(seen).size).toBe(11);
});
