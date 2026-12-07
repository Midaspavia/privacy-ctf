import { Component, effect, inject, input, signal, untracked } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { ApiService } from '../api.service';
import { errorText } from '../errors';
import { Challenge, QueryResponse } from '../models';
import { LinkedTextComponent } from '../linked-text';
import { NoteComponent } from '../note';
import { Player } from '../player';
import { ShopComponent } from '../shop/shop';
import { SqlHelpComponent } from '../sql-help';

@Component({
  selector: 'app-challenge',
  imports: [
    FormsModule,
    RouterLink,
    LinkedTextComponent,
    NoteComponent,
    ShopComponent,
    SqlHelpComponent,
  ],
  template: `
    <p><a routerLink="/">← All storylines</a></p>

    @if (loadError()) {
      <p class="error">{{ loadError() }}</p>
    }

    @if (challenge(); as c) {
      <h1>
        {{ c.title }}
        <span class="difficulty" [attr.data-level]="c.difficulty">{{ c.difficulty }}</span>
      </h1>
      <p class="muted">{{ c.storylineTitle }}</p>

      <!-- The task comes first and stands out, so the player knows at once what to find. -->
      <section class="task">
        <h2>Your task</h2>
        <p class="task-text">{{ c.task }}</p>
        <p>Answer at the bottom of the page: {{ c.answerLabel }}</p>
      </section>

      <section>
        <p><app-linked-text [text]="c.story" /></p>
        <dl>
          @for (f of c.facts; track f.label) {
            <dt>{{ f.label }}</dt>
            <dd>
              {{ f.value }}
              @if (f.notebook) {
                <span class="from-notebook">Notebook</span>
              }
            </dd>
          }
        </dl>
        @if (c.rules.length > 0) {
          <p><strong>Rules</strong></p>
          <ul>
            @for (r of c.rules; track $index) {
              <li>{{ r }}</li>
            }
          </ul>
        }
      </section>

      @if (c.hasShop) {
        <app-shop [challengeId]="c.id" (bought)="rerun()" />
      }

      <!-- Notebook right above the SQL editor, so the player sees it while writing queries. -->
      <aside class="notebook">
        <h2>Your notebook</h2>
        @if (c.notebook.length > 0) {
          <ol>
            @for (entry of c.notebook; track entry.challengeId) {
              <li><app-note [parts]="entry.noteParts" /></li>
            }
          </ol>
        }
        <h3 class="my-notes-label"><label for="my-notes">My notes</label></h3>
        <textarea
          id="my-notes"
          rows="4"
          placeholder="Write down anything you want to remember for this storyline."
          [ngModel]="myNotes()"
          (ngModelChange)="saveNotes($event)"
        ></textarea>
      </aside>

      <section>
        <h2>SQL</h2>
        <!-- The schema stays beside the editor, so the player does not scroll up while writing SQL. -->
        <div class="workspace">
          <aside class="schema">
            <h3>Tables</h3>
            @for (t of c.tables; track t.name) {
              <details open>
                <summary>
                  <code>{{ t.name }}</code>
                </summary>
                <table>
                  <thead>
                    <tr>
                      <th>column</th>
                      <th>type</th>
                      <th>note</th>
                    </tr>
                  </thead>
                  <tbody>
                    @for (col of t.columns; track col.name) {
                      <tr>
                        <td>
                          <code>{{ col.name }}</code>
                        </td>
                        <td>{{ col.type }}</td>
                        <td>{{ col.note ?? '' }}</td>
                      </tr>
                    }
                  </tbody>
                </table>
              </details>
            }
            <h3>History</h3>
            @if (history().length === 0) {
              <p class="muted">Queries that ran without an error show up here.</p>
            } @else {
              <p class="muted">Click a query to load it into the editor.</p>
              <ol class="history">
                @for (h of history(); track h) {
                  <li>
                    <button type="button" [title]="h" (click)="activeQuery.sql.set(h)">
                      <code>{{ h }}</code>
                    </button>
                  </li>
                }
              </ol>
            }
          </aside>
          <!-- Editor and result on the left, the SQL help on the right when open (below on a phone). -->
          <div class="editor" [class.with-help]="showHelp()">
            <div>
              <!-- Two query boxes, each with its own result, so the player can keep one query and try another. -->
              @for (q of queries; track $index) {
                <div class="query-box">
                  <textarea
                    rows="9"
                    spellcheck="false"
                    [attr.aria-label]="'SQL query ' + ($index + 1)"
                    [ngModel]="q.sql()"
                    (ngModelChange)="q.sql.set($event)"
                    (focus)="activeQuery = q"
                    (keydown.control.enter)="run(q)"
                  ></textarea>
                  <p class="editor-buttons">
                    <button (click)="run(q)" [disabled]="q.running()">Run query</button>
                    <span class="muted">or Ctrl+Enter</span>
                    <button type="button" (click)="q.sql.set(challenge()!.starterSql)">
                      Reset query
                    </button>
                    @if ($first) {
                      <button
                        type="button"
                        class="toggle-help"
                        [attr.aria-expanded]="showHelp()"
                        (click)="showHelp.set(!showHelp())"
                      >
                        {{ showHelp() ? 'Hide SQL help' : 'SQL help' }}
                      </button>
                    }
                  </p>
                  @if (q.error()) {
                    <p class="error">{{ q.error() }}</p>
                  }
                  @if (q.result(); as r) {
                    @if (r.message) {
                      <p>{{ r.message }}</p>
                    }
                    @for (part of r.results; track $index) {
                      @if (r.results.length > 1) {
                        <pre class="statement">{{ part.sql }}</pre>
                      }
                      <p class="muted">
                        {{ part.rowCount }} row(s)
                        @if (part.truncated) {
                          (more rows exist, only the first {{ part.rowCount }} are shown)
                        }
                      </p>
                      <div class="scroll">
                        <table>
                          <thead>
                            <tr>
                              @for (col of part.columns; track $index) {
                                <th>{{ col }}</th>
                              }
                            </tr>
                          </thead>
                          <tbody>
                            @for (row of part.rows; track $index) {
                              <tr>
                                @for (v of row; track $index) {
                                  <td>{{ v === null ? 'NULL' : v }}</td>
                                }
                              </tr>
                            }
                          </tbody>
                        </table>
                      </div>
                    }
                  }
                </div>
              }
            </div>
            @if (showHelp()) {
              <app-sql-help
                (useExample)="activeQuery.sql.set($event)"
                (closed)="showHelp.set(false)"
              />
            }
          </div>
        </div>
      </section>

      <section>
        <h2>Answer</h2>
        <!-- The task again, so the player does not have to scroll back up. -->
        <p class="task-repeat"><strong>Task:</strong> {{ c.task }}</p>
        <label>
          {{ c.answerLabel }}
          <input
            name="answer"
            [(ngModel)]="answer"
            [placeholder]="c.placeholder"
            (keydown.enter)="submit()"
          />
        </label>
        <button (click)="submit()">Submit answer</button>
        @if (feedback()) {
          <p [class]="feedbackOk() ? 'ok' : 'error'">{{ feedback() }}</p>
        }
        <p class="muted">
          Wrong answers: {{ c.wrongAnswers }}. Hint 1 unlocks after 3 wrong answers, hint 2 after 5.
          From then on, you wait 5 minutes after every wrong answer.
        </p>
        @for (h of c.hints; track $index) {
          <p class="hint">
            <strong>Hint {{ $index + 1 }}</strong
            >{{
              '
' + h
            }}
          </p>
        }
      </section>

      @if (c.solution; as s) {
        <section class="box">
          <h2 class="ok">Solved ✓</h2>
          <div class="notebook">
            <h3>Saved to your notebook</h3>
            <p><app-note [parts]="s.noteParts" /></p>
          </div>
          <h3>Explanation</h3>
          <p><app-linked-text [text]="s.why" /></p>
          <h3>Protection: <app-linked-text [text]="s.preventTitle" /></h3>
          <p><app-linked-text [text]="s.preventText" /></p>
          @if (s.finale; as f) {
            <h3>{{ f.headline }}</h3>
            <p><app-linked-text [text]="f.summary" /></p>
            <p><app-linked-text [text]="f.lesson" /></p>
          }
          <!-- Next on the left and highlighted, reset on the right and plain, so nobody resets by habit. -->
          <p class="solved-actions">
            @if (s.nextChallengeId) {
              <a class="primary" [routerLink]="['/challenge', s.nextChallengeId]"
                >Next challenge →</a
              >
            } @else {
              <a class="primary" routerLink="/">Back to all storylines</a>
            }
            <button type="button" (click)="resetChallenge()">Reset this challenge</button>
          </p>
          @if (resetError()) {
            <p class="error">{{ resetError() }}</p>
          }
        </section>
      }
    }
  `,
})
export class ChallengePage {
  private readonly api = inject(ApiService);
  private readonly player = inject(Player);

  /** bound from the route parameter :id */
  readonly id = input.required<string>();

  readonly challenge = signal<Challenge | null>(null);
  readonly loadError = signal('');

  readonly showHelp = signal(false);
  readonly queries = [new QueryBox(), new QueryBox()];
  /** the box an example from the SQL help goes into: the one the player last clicked into */
  activeQuery = this.queries[0];

  readonly answer = signal('');
  readonly feedback = signal('');
  readonly feedbackOk = signal(false);
  readonly resetError = signal('');

  /** the player's own notes, kept in this browser per game code and storyline */
  readonly myNotes = signal('');
  /** queries that ran without an error, newest first, kept in this browser per challenge */
  readonly history = signal<string[]>([]);

  constructor() {
    effect(() => {
      const id = this.id();
      untracked(() => void this.load(id));
    });
  }

  private async load(id: string) {
    this.challenge.set(null);
    this.loadError.set('');
    this.answer.set('');
    this.feedback.set('');
    try {
      const c = await firstValueFrom(this.api.challenge(id));
      if (this.id() !== id) return;
      this.challenge.set(c);
      for (const q of this.queries) q.reset(c.starterSql);
      this.myNotes.set(this.readNotes());
      this.history.set(this.readHistory());
    } catch (e) {
      if (this.id() === id) this.loadError.set(errorText(e));
    }
  }

  private notesKey() {
    return `privacy-ctf.notes.${this.player.code()}.${this.challenge()?.storylineId}`;
  }

  private readNotes(): string {
    try {
      return localStorage.getItem(this.notesKey()) ?? '';
    } catch {
      return ''; // private mode: no saved notes
    }
  }

  saveNotes(text: string) {
    this.myNotes.set(text);
    try {
      localStorage.setItem(this.notesKey(), text);
    } catch {
      /* private mode: the notes only live for this page */
    }
  }

  private historyKey() {
    return `privacy-ctf.history.${this.player.code()}.${this.challenge()?.id}`;
  }

  private readHistory(): string[] {
    try {
      return JSON.parse(localStorage.getItem(this.historyKey()) ?? '[]');
    } catch {
      return []; // private mode or a broken entry: start empty
    }
  }

  /** The newest query goes on top; a repeated query moves up instead of showing twice. */
  private remember(sql: string) {
    const text = sql.trim();
    // shortcut: keeps the last 30 queries, raise it if players miss older ones
    const history = [text, ...this.history().filter((h) => h !== text)].slice(0, 30);
    this.history.set(history);
    try {
      localStorage.setItem(this.historyKey(), JSON.stringify(history));
    } catch {
      /* private mode: the history only lives for this page */
    }
  }

  async run(q: QueryBox) {
    const c = this.challenge();
    if (!c || q.running()) return;
    q.running.set(true);
    q.error.set('');
    try {
      const sql = q.sql();
      q.result.set(await firstValueFrom(this.api.runQuery(c.id, sql)));
      this.remember(sql);
    } catch (e) {
      q.result.set(null);
      q.error.set(errorText(e));
    } finally {
      q.running.set(false);
    }
  }

  /** After a purchase in the shop: run the queries again, so new sales show at once. */
  rerun() {
    for (const q of this.queries) if (q.result()) void this.run(q);
  }

  async submit() {
    const c = this.challenge();
    if (!c) return;
    try {
      const r = await firstValueFrom(this.api.submitAnswer(c.id, this.answer()));
      this.feedbackOk.set(r.correct);
      this.feedback.set(
        r.correct ? 'Correct!' : `Not correct yet (wrong answers: ${r.wrongAnswers}).`,
      );
      this.challenge.set({
        ...c,
        status: r.correct ? 'solved' : c.status,
        wrongAnswers: r.wrongAnswers,
        hints: r.hints,
        solution: r.solution ?? c.solution,
      });
    } catch (e) {
      this.feedbackOk.set(false);
      this.feedback.set(errorText(e));
    }
  }

  /** Forgets this challenge and the later ones of the storyline, then shows it fresh. */
  async resetChallenge() {
    const c = this.challenge();
    const msg =
      'Reset this challenge? The later challenges of this storyline are reset too, ' +
      'and your webshop purchases in them are deleted.';
    if (!c || !confirm(msg)) return;
    this.resetError.set('');
    try {
      await firstValueFrom(this.api.resetChallenge(c.id));
      await this.load(c.id);
    } catch (e) {
      this.resetError.set(errorText(e));
    }
  }
}

/** One SQL input with its own result. */
class QueryBox {
  readonly sql = signal('');
  readonly running = signal(false);
  readonly result = signal<QueryResponse | null>(null);
  readonly error = signal('');

  reset(starterSql: string) {
    this.sql.set(starterSql);
    this.result.set(null);
    this.error.set('');
  }
}
