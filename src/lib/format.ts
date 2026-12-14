/** Small display helpers. Dates, reading time, slugs. */

const enDate = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'UTC',
  year: 'numeric',
  month: 'long',
  day: 'numeric',
});

/** 15 December 2026 */
export function formatDate(date: Date): string {
  return enDate.format(date);
}

/** 2026.12.15 for the ledgers and datelines */
export function formatDateDot(date: Date): string {
  return new Intl.DateTimeFormat('en-CA', {
    timeZone: 'UTC',
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
  })
    .format(date)
    .replace(/-/g, '.');
}

/** 2026.12 */
export function formatMonthDot(date: Date): string {
  return formatDateDot(date).slice(0, 7);
}

/** Dec 2026, for the masthead dateline */
export function formatMonthShort(date: Date): string {
  return new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', month: 'short', year: 'numeric' })
    .format(date)
    .toUpperCase();
}

export function pad2(value: number): string {
  return String(value).padStart(2, '0');
}

export function indexNumber(index: number): string {
  return pad2(index + 1);
}

export function isoDate(date: Date): string {
  return date.toISOString();
}

/** English prose runs about 230 words a minute. */
export function readingTime(body: string): number {
  const words = body.trim().split(/\s+/).length;
  return Math.max(1, Math.round(words / 230));
}

export function tagPath(tag: string): string {
  return `/tags/${tagSlug(tag)}/`;
}

export function tagSlug(tag: string): string {
  return tag
    .trim()
    .toLowerCase()
    .replace(/\s+/g, '-')
    .replace(/[/?#%&+.]/g, '');
}
