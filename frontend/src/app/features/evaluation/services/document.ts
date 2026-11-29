import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { DocumentResponse } from '../models/document-response';

@Injectable({
  providedIn: 'root'
})
export class DocumentService {

  private readonly http = inject(HttpClient);

  uploadDocument(file: File): Observable<DocumentResponse> {

    const formData = new FormData();

    formData.append('file', file);

    return this.http.post<DocumentResponse>(
      '/api/v1/documents/upload',
      formData
    );
  }
}