import { Component, inject, output, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { ApiService } from './api.service';
import { errorText } from './errors';
import { SqlHelp } from './models';

/**
 * The SQL help next to the editor (pages/challenge.ts). All texts come from the backend
 * (GET /api/sql-help, backend/app/sql_help.py), so a new example needs no change here.
 * Every text is shown as text, never as HTML.
 */
@Component({
  selector: 'app-sql-help',
  styles: `
    .sql-help {
      border: 1px solid #ccc;
      background: #fafafa;
      padding: 0.5rem 0.8rem;
      max-height: 34rem;
      overflow: auto;
    }
    .head {
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    h3 {
      margin: 0;
      font-size: 0.8rem;
      letter-spacing: 0.08em;
      text-transform: uppercase;
    }
    .close {
      border: none;
      background: none;
      cursor: pointer;
    }
    .topics {
      display: flex;
      flex-wrap: wrap;
      gap: 0.3rem;
      margin: 0.5rem 0;
    }
    .topics button {
      border: 1px solid #bbb;
      border-radius: 999px;
      background: #fff;
      padding: 0.1rem 0.6rem;
      font-size: 0.85rem;
      cursor: pointer;
    }
    .topics button.open {
      background: var(--task-border);
      border-color: var(--task-border);
      color: #fff;
    }
    .example {
      display: grid;
      gap: 0.2rem;
      margin: 0.7rem 0;
    }
    .example-head {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 0.5rem;
    }
    pre {
      margin: 0;
      padding: 0.3rem 0.5rem;
      background: #fff;
      border: 1px solid #ddd;
      font-size: 0.85rem;
      /* long lines wrap, so the panel never needs a horizontal scrollbar */
      white-space: pre-wrap;
      overflow-wrap: anywhere;
    }
    .explanation {
      font-size: 0.85rem;
    }
    .mistakes {
      border-top: 1px solid #ddd;
      margin-top: 0.8rem;
      padding-top: 0.5rem;
    }
    .mistakes ul {
      margin: 0.3rem 0 0;
      padding-left: 1.1rem;
    }
    .mistakes li {
      margin: 0.5rem 0;
      font-size: 0.9rem;
    }
    .wrong {
      color: var(--hard-text);
    }
    .wrong::before {
      content: '✗ ';
    }
    .right {
      color: var(--easy-text);
    }
    .right::before {
      content: '✓ ';
    }
  `,
  template: `
    <aside class="sql-help" aria-label="SQL help">
      <div class="head">
        <h3>SQL help</h3>
        <button type="button" class="close" aria-label="Close the SQL help" (click)="closed.emit()">
          ✕
        </button>
      </div>

      @if (loadError()) {
        <p class="error">{{ loadError() }}</p>
      }

      @if (help(); as h) {
        <p class="muted">{{ h.intro }}</p>

        <!-- One button per goal. Only the examples of the open topic are shown. -->
        <div class="topics">
          @for (t of h.topics; track t.title) {
            <button
              type="button"
              [class.open]="$index === topic()"
              [attr.aria-pressed]="$index === topic()"
              (click)="topic.set($index)"
            >
              {{ t.title }}
            </button>
          }
        </div>

        @for (e of h.topics[topic()].examples; track e.title) {
          <div class="example">
            <div class="example-head">
              <strong>{{ e.title }}</strong>
              <button type="button" (click)="useExample.emit(e.sql)">Use</button>
            </div>
            <pre>{{ e.sql }}</pre>
            <span class="muted explanation">{{ e.explanation }}</span>
          </div>
        }

        <div class="mistakes">
          <strong>Common mistakes</strong>
          <ul>
            @for (m of h.mistakes; track m.problem) {
              <li>
                {{ m.problem }}
                <div class="wrong">
                  <code>{{ m.wrong }}</code>
                </div>
                <div class="right">
                  <code>{{ m.right }}</code>
                </div>
              </li>
            }
          </ul>
        </div>

        <p>
          <a [href]="h.moreUrl" target="_blank" rel="noopener noreferrer">{{ h.moreLabel }} ↗</a>
        </p>
      }
    </aside>
  `,
})
export class SqlHelpComponent {
  private readonly api = inject(ApiService);

  /** the SQL of the example the player wants in the editor */
  readonly useExample = output<string>();
  readonly closed = output<void>();

  readonly help = signal<SqlHelp | null>(null);
  readonly loadError = signal('');
  /** index of the open topic */
  readonly topic = signal(0);

  constructor() {
    void this.load();
  }

  private async load() {
    try {
      this.help.set(await firstValueFrom(this.api.sqlHelp()));
    } catch (e) {
      this.loadError.set(errorText(e));
    }
  }
}
