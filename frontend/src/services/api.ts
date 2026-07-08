/**
 * Central Axios instance. Base URL comes from VITE_API_BASE_URL, defaulting
 * to the local FastAPI dev server.
 */
import axios from 'axios';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1',
  timeout: 90_000, // LLM round-trips can be slow
  headers: { 'Content-Type': 'application/json' },
});

/** Extracts a human-readable message from any Axios/API error. */
export function extractErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) {
      // FastAPI 422 validation errors
      return detail.map((d: { msg: string }) => d.msg).join('; ');
    }
    if (error.code === 'ECONNABORTED') return 'The request timed out. Please try again.';
    if (!error.response) return 'Cannot reach the server. Is the backend running?';
    return `Request failed (${error.response.status}).`;
  }
  return 'An unexpected error occurred.';
}
