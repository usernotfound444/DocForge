import { it, expect } from "vitest";
import { clamp, file, pdf, groups, size } from "./model";
it("retains Unicode names", () =>
  expect(file("D:\\test\\文.pdf")).toBe("文.pdf"));
it("checks extensions", () => {
  expect(pdf("a.PDF")).toBe(true);
  expect(pdf("a.pdf.txt")).toBe(false);
});
it("bounds coordinates", () =>
  expect([-1, 0.4, 3].map((v) => clamp(v))).toEqual([0, 0.4, 1]));
it("formats binary sizes", () => expect(size(1048576)).toBe("1.00 MB"));
it("exposes eleven destinations", () => expect(groups.length).toBe(11));

import { movePage, orderFor } from "./model";
it("keeps the previous gesture when reordering", () => {
  const first = movePage([1, 2, 3, 4], 1, 3);
  expect(movePage(orderFor(first.join(","), 4), 4, 2)).toEqual([4, 2, 3, 1]);
});
it("keeps invalid page permutations out of the thumbnail list", () => {
  expect(orderFor("1,2,2", 3)).toEqual([1, 2, 3]);
});
