import { HttpErrorResponse } from '@angular/common/http';
import { ApiError } from './models';

/** The message of a failed API call (the backend sends {"error": "..."}). */
export function errorText(e: unknown): string {
  if (e instanceof HttpErrorResponse) {
    const body = e.error as ApiError | null;
    if (body && typeof body.error === 'string') return body.error;
    return e.status === 0 ? 'The server cannot be reached.' : e.message;
  }
  return String(e);
}
