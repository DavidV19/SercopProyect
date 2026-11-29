import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

import { AnalysisResponse } from '../models/analysis_resonpse';

@Injectable({
  providedIn: 'root'
})
export class AnalysisService {

  private readonly http = inject(HttpClient);

  analyze(
    expediente: string,
    entidad: string,
    familia: string,
    proveedor: string,
    pliego: File,
    oferta: File
  ): Observable<AnalysisResponse> {

    const formData = new FormData();

    formData.append('expediente', expediente);
    formData.append('entidad', entidad);
    formData.append('familia', familia);
    formData.append('proveedor', proveedor);
    formData.append('pliego', pliego);
    formData.append('oferta', oferta);

    return this.http.post<AnalysisResponse>(
      '/api/v1/ai/analyze',
      formData
    );
  }
}