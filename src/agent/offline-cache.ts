// Helpers for the offline model's files in the browser cache: download progress and clean-up.
// Concept: on-device AI is mostly a download problem. Report it honestly and don't leave stale files.

type ProgressInfo = { status: string; file?: string; loaded?: number; total?: number };

// Transformers.js reports each file separately; the page wants one number for the whole download.
export function progressReporter(post: (message: object) => void) {
  const files = new Map<string, { loaded: number; total: number }>();
  return (info: ProgressInfo) => {
    if (info.status !== 'progress' || !info.file) return;
    files.set(info.file, { loaded: info.loaded ?? 0, total: info.total ?? 0 });
    let loaded = 0;
    let total = 0;
    files.forEach((f) => ((loaded += f.loaded), (total += f.total)));
    post({ type: 'progress', loaded, total });
  };
}

// Delete cached model files other than `keep`, such as the GPU copy after a fallback or an older download.
export async function pruneModelFiles(keep: string) {
  const cache = await caches.open('transformers-cache');
  const stale = (await cache.keys()).filter((r) => /\/model[\w]*\.onnx/.test(r.url) && !r.url.includes(`/${keep}`));
  await Promise.all(stale.map((request) => cache.delete(request)));
}
