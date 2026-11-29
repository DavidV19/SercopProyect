import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';

import {
  EvaluationHistory,
  DashboardStats
} from '../models/evaluation-history';

import {
  AnalysisResponse
} from '../../evaluation/models/analysis_resonpse';

@Injectable({
  providedIn: 'root'
})
export class EvaluationHistoryService {

  private readonly http = inject(HttpClient);

  private readonly apiUrl = '/api/v1/evaluations';

  getHistory() {

    return this.http.get<EvaluationHistory[]>(
      this.apiUrl
    );
  }

  getStats() {

    return this.http.get<DashboardStats>(
      `${this.apiUrl}/stats`
    );
  }

  getEvaluation(id: number) {

    return this.http.get<AnalysisResponse>(
      `${this.apiUrl}/${id}`
    );
  }
}