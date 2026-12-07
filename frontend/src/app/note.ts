import { Component, input } from '@angular/core';
import { NotePart } from './models';

/**
 * One note of the notebook. The backend sends it in parts; the highlighted parts are the values
 * worth remembering. Every part is shown as text, never as HTML.
 */
@Component({
  selector: 'app-note',
  template: `
    @for (part of parts(); track $index) {
      @if (part.highlight) {
        <mark class="highlight">{{ part.text }}</mark>
      } @else {
        <span>{{ part.text }}</span>
      }
    }
  `,
})
export class NoteComponent {
  readonly parts = input.required<NotePart[]>();
}
