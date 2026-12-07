import { HttpInterceptorFn } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';

const KEY = 'privacy-ctf.game-code';

function randomCode(): string {
  return 'ctf-' + Math.random().toString(16).slice(2, 6);
}

/** The anonymous game code that identifies the player. */
@Injectable({ providedIn: 'root' })
export class Player {
  readonly code = signal(this.load());

  set(code: string) {
    this.code.set(code);
    try {
      localStorage.setItem(KEY, code);
    } catch {
      /* private mode: the code only lives for this page */
    }
  }

  private load(): string {
    try {
      const saved = localStorage.getItem(KEY);
      if (saved) return saved;
    } catch {
      /* ignore */
    }
    const code = randomCode();
    try {
      localStorage.setItem(KEY, code);
    } catch {
      /* ignore */
    }
    return code;
  }
}

/** Sends the game code with every API request. */
export const gameCodeInterceptor: HttpInterceptorFn = (req, next) => {
  if (!req.url.startsWith('/api/')) return next(req);
  const code = inject(Player).code();
  return next(req.clone({ setHeaders: { 'X-Game-Code': code } }));
};
