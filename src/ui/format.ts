/** Binary units, labelled explicitly. null/unknown is never shown as zero. */
export function formatBytes(bytes: number | null, unknown: string): string {
  if (bytes === null) return unknown;
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KiB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MiB`;
}

export function formatCount(n: number | null, unknown: string): string {
  return n === null ? unknown : n.toLocaleString();
}
