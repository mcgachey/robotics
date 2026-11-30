import { ApiError } from './api';

/** Hand a file to the browser's normal download handling. */
export function saveFile(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  // Revoking at once can cancel the download before the browser has read it.
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

/** Fetch a file from the server and save it. Throws ApiError, so failures can be shown in the page. */
export async function downloadFile(path: string, filename: string): Promise<void> {
  let res: Response;
  let blob: Blob;
  try {
    res = await fetch(path, { credentials: 'same-origin' });
    blob = await res.blob();
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check your network connection.');
  }
  if (!res.ok) throw new ApiError(res.status, `The server returned an error (${res.status}).`);
  saveFile(blob, filename);
}
