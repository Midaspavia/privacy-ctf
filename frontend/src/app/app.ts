import { Component } from '@angular/core';
import { RouterLink, RouterOutlet } from '@angular/router';

@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink],
  template: `
    <header>
      <a routerLink="/">Privacy CTF</a>
    </header>
    <main>
      <router-outlet />
    </main>
  `,
})
export class App {}
