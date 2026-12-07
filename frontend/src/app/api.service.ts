import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import {
  AnswerResponse,
  Captcha,
  Challenge,
  NotebookEntry,
  QueryResponse,
  SessionInfo,
  Shop,
  SqlHelp,
  Storyline,
} from './models';

/** One method per endpoint. All game logic lives behind these calls. */
@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  startSession(code: string) {
    return this.http.post<SessionInfo>('/api/session', { code });
  }

  storylines() {
    return this.http.get<Storyline[]>('/api/storylines');
  }

  challenge(id: string) {
    return this.http.get<Challenge>(`/api/challenges/${id}`);
  }

  runQuery(id: string, sql: string) {
    return this.http.post<QueryResponse>(`/api/challenges/${id}/query`, { sql });
  }

  submitAnswer(id: string, answer: string) {
    return this.http.post<AnswerResponse>(`/api/challenges/${id}/answer`, { answer });
  }

  notebook() {
    return this.http.get<NotebookEntry[]>('/api/notebook');
  }

  resetProgress() {
    return this.http.delete<void>('/api/progress');
  }

  /** resets a solved challenge and the later ones of its storyline */
  resetChallenge(id: string) {
    return this.http.delete<void>(`/api/challenges/${id}/progress`);
  }

  sqlHelp() {
    return this.http.get<SqlHelp>('/api/sql-help');
  }

  // -- webshop of a challenge --

  shop(id: string) {
    return this.http.get<Shop>(`/api/challenges/${id}/shop`);
  }

  /** buys the whole cart at once, all or nothing */
  checkout(id: string, items: { productId: string; quantity: number }[]) {
    return this.http.post<Shop>(`/api/challenges/${id}/shop/checkout`, { items });
  }

  captcha(id: string) {
    return this.http.get<Captcha>(`/api/challenges/${id}/shop/captcha`);
  }

  topUp(id: string, captchaId: string, solution: string) {
    return this.http.post<Shop>(`/api/challenges/${id}/shop/topup`, { captchaId, solution });
  }
}
