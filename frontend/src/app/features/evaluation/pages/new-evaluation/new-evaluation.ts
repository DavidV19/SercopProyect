import {
  Component,
  inject,
  signal,
  computed
} from '@angular/core';

import { FormsModule } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';

import { AnalysisService } from '../../services/analysis';
import { AnalysisResponse } from '../../models/analysis_resonpse';

import {
  EvaluationHistoryService
} from '../../../dashboard/services/evaluation-history';

@Component({
  selector: 'app-new-evaluation',
  imports: [
    FormsModule,
    RouterLink
  ],
  templateUrl: './new-evaluation.html',
  styleUrl: './new-evaluation.scss'
})
export class NewEvaluation {

  // Servicios

  private readonly route = inject(ActivatedRoute);

  private readonly historyService =
    inject(EvaluationHistoryService);

  private readonly analysisService =
    inject(AnalysisService);

  // Modo historial

  protected readonly historyMode = signal(false);

  // Datos del expediente

  protected expediente = '';
  protected entidad = '';
  protected familia = '';
  protected proveedor = '';

  // Navegación por etapas

  protected readonly currentStep = signal(1);

  protected readonly steps = [
    {
      number: 1,
      label: 'Datos del expediente'
    },
    {
      number: 2,
      label: 'Carga documental'
    },
    {
      number: 3,
      label: 'Resultados'
    }
  ];

  // Documentos seleccionados

  protected readonly pliego = signal<File | null>(null);
  protected readonly oferta = signal<File | null>(null);

  // Estado de la aplicación

  protected readonly loading = signal(false);
  protected readonly error = signal('');

  protected readonly result =
    signal<AnalysisResponse | null>(null);

  // Filtros de resultados

  protected readonly filter = signal('ALL');

  protected readonly filteredResults = computed(() => {

    const results = this.result()?.results ?? [];

    if (this.filter() === 'ALL') {
      return results;
    }

    return results.filter(
      row => row.final === this.filter()
    );
  });

  // Constructor

  constructor() {

    const id = this.route.snapshot.paramMap.get('id');

    if (id !== null) {

      this.historyMode.set(true);
      this.currentStep.set(3);

      const evaluationId = Number(id);

      if (
        !Number.isSafeInteger(evaluationId) ||
        evaluationId <= 0
      ) {
        this.error.set('Identificador de evaluación inválido');
        return;
      }

      this.loadSavedEvaluation(evaluationId);
    }
  }

  // Recuperar una evaluación almacenada en PostgreSQL

  private loadSavedEvaluation(id: number): void {

    this.loading.set(true);
    this.error.set('');
    this.result.set(null);
    this.currentStep.set(3);

    this.historyService.getEvaluation(id).subscribe({

      next: response => {

        this.result.set(response);
        this.filter.set('ALL');
        this.loading.set(false);
      },

      error: err => {

        this.error.set(
          err.status === 404
            ? 'Evaluación no encontrada'
            : 'No se pudo recuperar la evaluación'
        );

        this.loading.set(false);
      }

    });
  }

  // Avanzar a la siguiente etapa

  protected nextStep(): void {

    if (this.loading() || this.historyMode()) {
      return;
    }

    if (this.currentStep() === 1) {

      if (
        !this.expediente.trim() ||
        !this.entidad.trim() ||
        !this.familia.trim() ||
        !this.proveedor.trim()
      ) {
        this.error.set('Completa todos los campos');
        return;
      }

      this.error.set('');
      this.currentStep.set(2);
    }
  }

  // Regresar a la etapa anterior

  protected previousStep(): void {

    if (this.loading() || this.historyMode()) {
      return;
    }

    if (this.currentStep() > 1) {

      this.error.set('');

      this.currentStep.update(
        step => step - 1
      );
    }
  }

  // Seleccionar y validar documentos PDF

  protected selectFile(
    event: Event,
    type: 'pliego' | 'oferta'
  ): void {

    if (this.loading() || this.historyMode()) {
      return;
    }

    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];

    const target = type === 'pliego'
      ? this.pliego
      : this.oferta;

    target.set(null);
    this.error.set('');
    this.result.set(null);

    if (!file) {
      return;
    }

    if (file.type !== 'application/pdf') {
      this.error.set('Solo se permiten archivos PDF');
      input.value = '';
      return;
    }

    if (file.size > 25 * 1024 * 1024) {
      this.error.set('El archivo supera los 25 MB');
      input.value = '';
      return;
    }

    if (file.size === 0) {
      this.error.set('El archivo está vacío');
      input.value = '';
      return;
    }

    target.set(file);
  }

  // Ejecutar el motor de inteligencia artificial

  protected analyze(): void {

    if (this.loading() || this.historyMode()) {
      return;
    }

    const pliego = this.pliego();
    const oferta = this.oferta();

    if (
      !this.expediente.trim() ||
      !this.entidad.trim() ||
      !this.familia.trim() ||
      !this.proveedor.trim()
    ) {
      this.error.set('Completa todos los campos');
      this.currentStep.set(1);
      return;
    }

    if (!pliego || !oferta) {
      this.error.set('Debes cargar ambos documentos');
      return;
    }

    this.loading.set(true);
    this.error.set('');
    this.result.set(null);
    this.filter.set('ALL');

    this.analysisService.analyze(
      this.expediente.trim(),
      this.entidad.trim(),
      this.familia.trim(),
      this.proveedor.trim(),
      pliego,
      oferta
    ).subscribe({

      next: response => {

        this.result.set(response);
        this.loading.set(false);

        this.currentStep.set(3);
      },

      error: err => {

        this.error.set(
          err.error?.message ||
          'No se pudo ejecutar el análisis'
        );

        this.loading.set(false);
      }

    });
  }

  // Traducir los estados del motor de IA

  protected statusLabel(status: string): string {

    const labels: Record<string, string> = {
      COMPLIANT: 'Cumple',
      NON_COMPLIANT: 'No cumple',
      NOT_FOUND: 'No encontrado',
      AMBIGUOUS: 'Ambiguo',
      HUMAN_REVIEW: 'Revisión humana'
    };

    return labels[status] ?? status;
  }
}