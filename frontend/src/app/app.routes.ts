import { Routes } from '@angular/router';

import { MainLayout } from './layouts/main-layout/main-layout';

import { NewEvaluation } from './features/evaluation/pages/new-evaluation/new-evaluation';

export const routes: Routes = [

  {
    path: '',
    component: MainLayout,

    children: [

      {
        path: '',
        redirectTo: 'evaluations/new',
        pathMatch: 'full'
      },

      {
        path: 'evaluations/new',
        component: NewEvaluation
      }

    ]
  }

];