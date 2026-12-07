import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { ApiService } from '../api.service';
import { errorText } from '../errors';
import { NotebookEntry, Storyline } from '../models';
import { NoteComponent } from '../note';
import { Player } from '../player';

@Component({
  selector: 'app-home',
  imports: [FormsModule, RouterLink, NoteComponent],
  template: `
    <h1>Privacy CTF</h1>
    <p>
      Re-identify people in “anonymised” datasets with SQL. Pick a storyline and solve its
      challenges in order.
    </p>

    <section>
      <label>
        Game code
        <input [(ngModel)]="code" name="code" size="14" />
      </label>
      <button (click)="useCode()">Use this code</button>
      <p class="muted">Your code identifies you and your progress. It contains no personal data.</p>
    </section>

    @if (error()) {
      <p class="error">{{ error() }}</p>
    }

    @for (s of storylines(); track s.id) {
      <section>
        <h2>
          {{ s.title }} <small class="muted">{{ s.difficulty }}</small>
        </h2>
        <p>{{ s.blurb }}</p>
        <ol>
          @for (c of s.challenges; track c.id) {
            <li>
              <span class="challenge-row">
                @if (c.status === 'locked') {
                  <span>{{ c.title }}</span>
                } @else {
                  <a [routerLink]="['/challenge', c.id]">{{ c.title }}</a>
                }
                <span class="difficulty" [attr.data-level]="c.difficulty">{{ c.difficulty }}</span>
                @if (c.status === 'locked') {
                  <span class="muted">(locked)</span>
                } @else if (c.status === 'solved') {
                  <span class="ok">✓ solved</span>
                }
              </span>
            </li>
          }
        </ol>
      </section>
    }

    <section>
      <h2>Notebook</h2>
      @if (notebook().length === 0) {
        <p class="muted">Nothing yet. Solved challenges add a note here.</p>
      } @else {
        <div class="notebook">
          <ul>
            @for (n of notebook(); track n.challengeId) {
              <li>
                <strong class="note-title">{{ n.title }}:</strong>
                <app-note [parts]="n.noteParts" />
              </li>
            }
          </ul>
        </div>
      }
    </section>

    <button (click)="reset()">Reset my progress</button>
  `,
})
export class HomePage implements OnInit {
  private readonly api = inject(ApiService);
  private readonly player = inject(Player);

  readonly code = signal(this.player.code());
  readonly storylines = signal<Storyline[]>([]);
  readonly notebook = signal<NotebookEntry[]>([]);
  readonly error = signal('');

  ngOnInit() {
    void this.load();
  }

  async useCode() {
    const code = this.code().trim();
    if (!code) return;
    this.player.set(code);
    await this.load();
  }

  async reset() {
    const msg =
      'Reset your progress? All solved challenges, wrong answers and webshop purchases ' +
      'of every storyline are deleted.';
    if (!confirm(msg)) return;
    try {
      await firstValueFrom(this.api.resetProgress());
      await this.load();
    } catch (e) {
      this.error.set(errorText(e));
    }
  }

  private async load() {
    this.error.set('');
    try {
      await firstValueFrom(this.api.startSession(this.player.code()));
      this.storylines.set(await firstValueFrom(this.api.storylines()));
      this.notebook.set(await firstValueFrom(this.api.notebook()));
    } catch (e) {
      this.error.set(errorText(e));
    }
  }
}
