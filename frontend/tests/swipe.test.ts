import { describe, expect, it } from "vitest";

import { isSideways, SWIPE_DISTANCE, swipeDirection } from "~/features/signs/swipe";

describe("swipe gestures", () => {
  it("reads left as next and right as previous", () => {
    expect(swipeDirection(-SWIPE_DISTANCE, 0)).toBe("next");
    expect(swipeDirection(SWIPE_DISTANCE + 30, 10)).toBe("previous");
  });

  it("ignores short or mostly vertical movements", () => {
    expect(swipeDirection(-(SWIPE_DISTANCE - 1), 0)).toBeNull();
    expect(swipeDirection(-80, 60)).toBeNull();
    expect(swipeDirection(0, -200)).toBeNull();
  });

  it("calls a movement sideways only when it is clearly wider than tall", () => {
    expect(isSideways(30, 10)).toBe(true);
    expect(isSideways(15, 10)).toBe(false);
  });
});
