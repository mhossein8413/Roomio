// همه صفحه‌های یک فهرست صفحه‌بندی‌شده را می‌گیرد.
export async function fetchAllPages<T>(
  fetchPage: (page: number) => Promise<{ items: T[]; count: number }>,
): Promise<T[]> {
  const all: T[] = [];

  for (let page = 1; ; page++) {
    const { items, count } = await fetchPage(page);
    all.push(...items);
    if (items.length === 0 || all.length >= count) return all;
  }
}

export function errorMessage(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback;
}
