import { Routes } from '@angular/router';

import {
  MainLayout
} from './layouts/main-layout/main-layout';

import {
  NewEvaluation
} from './features/evaluation/pages/new-evaluation/new-evaluation';

import {
  Dashboard
} from './features/dashboard/pages/dashboard/dashboard';

export const routes: Routes = [

  {
    path: '',
    component: MainLayout,

    children: [

      {
        path: '',
        redirectTo: 'dashboard',
        pathMatch: 'full'
      },

      {
        path: 'dashboard',
        component: Dashboard
      },

      {
        path: 'history',
        redirectTo: 'dashboard',
        pathMatch: 'full'
      },

      {
        path: 'evaluations/new',
        component: NewEvaluation
      },

      {
        path: 'evaluations/:id',
        component: NewEvaluation
      }

    ]
  },

  {
    path: '**',
    redirectTo: 'dashboard'
  }

];