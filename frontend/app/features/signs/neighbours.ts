export interface Neighbours<T> {
  previous: T | undefined;
  next: T | undefined;
  /** Position in the list from 0, or -1 when the item isn't in it. */
  index: number;
}

/** The items before and after ``slug`` in ``items``. The list doesn't wrap around. */
export function neighbours<T extends { slug: string }>(
  items: readonly T[],
  slug: string,
): Neighbours<T> {
  const index = items.findIndex((item) => item.slug === slug);
  if (index === -1) return { previous: undefined, next: undefined, index };
  return {
    previous: index > 0 ? items[index - 1] : undefined,
    next: index < items.length - 1 ? items[index + 1] : undefined,
    index,
  };
}
