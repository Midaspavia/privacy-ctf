import { Routes } from '@angular/router';
import { ChallengePage } from './pages/challenge';
import { HomePage } from './pages/home';

export const routes: Routes = [
  { path: '', component: HomePage },
  { path: 'challenge/:id', component: ChallengePage },
  { path: '**', redirectTo: '' },
];
