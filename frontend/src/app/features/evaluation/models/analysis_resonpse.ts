export interface AnalysisResult {
  expediente: string;
  offer_id: string;
  req_id: string;
  item: string;
  type: string;
  requisito: string;
  operator: string;
  value: string | number;
  unit: string;
  pred: string;
  final: string;
  confidence: number;
  normalization: string;
  evidence_text: string;
  evidence_doc: string;
  evidence_page: number | string;
  rule: string;
  supplier: string;
}

export interface AnalysisResponse {
  analysis_id: string;
  expediente: string;
  proveedor: string;
  total_results: number;
  summary: Record<string, number>;
  results: AnalysisResult[];
}