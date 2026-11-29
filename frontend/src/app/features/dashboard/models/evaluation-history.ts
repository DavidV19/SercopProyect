export interface EvaluationHistory {

  id: number;
  analysis_id: string;

  expediente: string;
  entidad: string;
  familia: string;
  proveedor: string;

  pliego_filename: string;
  oferta_filename: string;

  created_at: string;
  total_results: number;

  summary: Record<string, number>;
}

export interface DashboardStats {

  total_evaluations: number;
  total_results: number;

  compliant: number;
  non_compliant: number;
  not_found: number;
  ambiguous: number;
  human_review: number;
}