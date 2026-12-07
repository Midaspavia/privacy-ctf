import { Component, computed, input } from '@angular/core';

/** Articles that explain a privacy term, for players who want to read more. */
const ARTICLES: [RegExp, string][] = [
  [/^k-anonym/i, 'https://desfontain.es/blog/k-anonymity.html'],
  [/^l-divers/i, 'https://desfontain.es/blog/l-diversity.html'],
];
const TERM = /\b((?:k-anonym|l-divers)\w*)/gi;

/**
 * A text in which the terms k-anonymity and l-diversity (and k-anonymous, l-diverse) link to an
 * article. The text is split and shown as plain text, never as HTML.
 */
@Component({
  selector: 'app-linked-text',
  template: `
    @for (part of parts(); track $index) {
      @if (part.url) {
        <a [href]="part.url" target="_blank" rel="noopener">{{ part.text }}</a>
      } @else {
        <span>{{ part.text }}</span>
      }
    }
  `,
})
export class LinkedTextComponent {
  readonly text = input.required<string>();

  readonly parts = computed(() =>
    // split with a capture group: odd indices are the terms
    this.text()
      .split(TERM)
      .map((text, i) => ({
        text,
        url: i % 2 === 1 ? ARTICLES.find(([term]) => term.test(text))?.[1] : undefined,
      }))
      .filter((part) => part.text),
  );
}
