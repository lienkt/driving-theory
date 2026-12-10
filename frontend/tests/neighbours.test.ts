import { describe, expect, it } from "vitest";

import { neighbours } from "~/features/signs/neighbours";

const items = [{ slug: "a" }, { slug: "b" }, { slug: "c" }];

describe("neighbours", () => {
  it("gives the items before and after", () => {
    expect(neighbours(items, "b")).toEqual({ previous: items[0], next: items[2], index: 1 });
  });

  it("doesn't wrap around at either end", () => {
    expect(neighbours(items, "a")).toEqual({ previous: undefined, next: items[1], index: 0 });
    expect(neighbours(items, "c")).toEqual({ previous: items[1], next: undefined, index: 2 });
  });

  it("gives nothing for an item that isn't in the list", () => {
    expect(neighbours(items, "z")).toEqual({ previous: undefined, next: undefined, index: -1 });
  });
});
