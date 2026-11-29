import {
  Component,
  inject,
  signal,
  computed,
  OnInit
} from '@angular/core';

import { FormsModule } from '@angular/forms';
import { DatePipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { forkJoin } from 'rxjs';

import {
  EvaluationHistoryService
} from '../../services/evaluation-history';

import {
  EvaluationHistory,
  DashboardStats
} from '../../models/evaluation-history';

@Component({
  selector: 'app-dashboard',
  imports: [
    FormsModule,
    DatePipe,
    RouterLink
  ],
  templateUrl: './dashboard.html',
  styleUrl: './dashboard.scss'
})
export class Dashboard implements OnInit {

  private readonly historyService =
    inject(EvaluationHistoryService);

  protected readonly loading = signal(false);
  protected readonly error = signal('');

  protected readonly history =
    signal<EvaluationHistory[]>([]);

  protected readonly stats =
    signal<DashboardStats | null>(null);

  protected readonly search = signal('');

  // Filtrar el historial

  protected readonly filteredHistory = computed(() => {

    const query = this.search().trim().toLowerCase();

    return this.history().filter(evaluation =>

      evaluation.expediente.toLowerCase().includes(query) ||

      evaluation.entidad.toLowerCase().includes(query) ||

      evaluation.proveedor.toLowerCase().includes(query) ||

      evaluation.familia.toLowerCase().includes(query)

    );
  });

  // Distribución de resultados

  protected readonly distribution = computed(() => {

    const stats = this.stats();

    return [
      {
        label: 'Cumple',
        value: stats?.compliant ?? 0,
        color: '#20a67a'
      },
      {
        label: 'No cumple',
        value: stats?.non_compliant ?? 0,
        color: '#d9534f'
      },
      {
        label: 'No encontrado',
        value: stats?.not_found ?? 0,
        color: '#e6a23c'
      },
      {
        label: 'Ambiguos',
        value: stats?.ambiguous ?? 0,
        color: '#6941c6'
      },
      {
        label: 'Revisión humana',
        value: stats?.human_review ?? 0,
        color: '#175fa8'
      }
    ];
  });

  // Generar gráfico circular dinámico

  protected readonly chartBackground = computed(() => {

    const distribution = this.distribution();

    const total = distribution.reduce(
      (sum, item) => sum + item.value,
      0
    );

    if (!total) {
      return '#dce6ef';
    }

    let position = 0;

    const segments = distribution.map(item => {

      const start = position;

      position += (item.value / total) * 100;

      return `${item.color} ${start}% ${position}%`;
    });

    return `conic-gradient(${segments.join(', ')})`;
  });

  ngOnInit(): void {

    this.loadDashboard();
  }

  protected loadDashboard(): void {

    this.loading.set(true);
    this.error.set('');

    forkJoin({

      history: this.historyService.getHistory(),

      stats: this.historyService.getStats()

    }).subscribe({

      next: response => {

        this.history.set(response.history);
        this.stats.set(response.stats);

        this.loading.set(false);
      },

      error: () => {

        this.error.set(
          'No se pudo cargar el Dashboard'
        );

        this.loading.set(false);
      }

    });
  }
}