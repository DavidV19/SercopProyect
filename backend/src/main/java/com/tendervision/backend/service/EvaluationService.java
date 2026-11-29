package com.tendervision.backend.service;

import com.tendervision.backend.entity.Evaluation;
import com.tendervision.backend.repository.EvaluationRepository;

import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

import java.util.UUID;
import java.util.List;
import java.util.Map;
import java.util.LinkedHashMap;

@Service
public class EvaluationService {

    private final EvaluationRepository repository;
    private final ObjectMapper objectMapper;

    public EvaluationService(
            EvaluationRepository repository,
            ObjectMapper objectMapper
    ) {
        this.repository = repository;
        this.objectMapper = objectMapper;
    }

    // Guardar una evaluación

    public Evaluation saveEvaluation(
            String expediente,
            String entidad,
            String familia,
            String proveedor,
            String pliegoFilename,
            String ofertaFilename,
            String response
    ) {

        JsonNode json = objectMapper.readTree(response);

        UUID analysisId = UUID.fromString(
            json.path("analysis_id").asText()
        );

        int totalResults =
            json.path("total_results").asInt();

        Evaluation evaluation = new Evaluation(
            analysisId,
            expediente,
            entidad,
            familia,
            proveedor,
            pliegoFilename,
            ofertaFilename,
            totalResults,
            response
        );

        return repository.save(evaluation);
    }

    // Consultar historial de evaluaciones

    public List<Map<String, Object>> getHistory() {

        return repository.findAllByOrderByCreatedAtDesc()
                .stream()
                .map(this::toSummary)
                .toList();
    }

    // Recuperar una evaluación específica

    public Evaluation getEvaluation(Long id) {

        return repository.findById(id)
                .orElseThrow(() ->
                    new ResponseStatusException(
                        HttpStatus.NOT_FOUND,
                        "Evaluación no encontrada"
                    )
                );
    }

    // Obtener el resultado completo de la IA

    public String getResult(Long id) {

        return getEvaluation(id).getResponse();
    }

    // Generar resumen para el historial

    private Map<String, Object> toSummary(
            Evaluation evaluation
    ) {

        JsonNode json = objectMapper.readTree(
            evaluation.getResponse()
        );

        Map<String, Object> summary =
            new LinkedHashMap<>();

        summary.put("id", evaluation.getId());
        summary.put(
            "analysis_id",
            evaluation.getAnalysisId()
        );

        summary.put(
            "expediente",
            evaluation.getExpediente()
        );

        summary.put(
            "entidad",
            evaluation.getEntidad()
        );

        summary.put(
            "familia",
            evaluation.getFamilia()
        );

        summary.put(
            "proveedor",
            evaluation.getProveedor()
        );

        summary.put(
            "pliego_filename",
            evaluation.getPliegoFilename()
        );

        summary.put(
            "oferta_filename",
            evaluation.getOfertaFilename()
        );

        summary.put(
            "created_at",
            evaluation.getCreatedAt()
        );

        summary.put(
            "total_results",
            evaluation.getTotalResults()
        );

        summary.put(
            "summary",
            json.path("summary")
        );

        return summary;
    }

    // Estadísticas generales del Dashboard

    public Map<String, Object> getStats() {

        List<Evaluation> evaluations =
            repository.findAll();

        long totalResults = 0;
        long compliant = 0;
        long nonCompliant = 0;
        long notFound = 0;
        long ambiguous = 0;
        long humanReview = 0;

        for (Evaluation evaluation : evaluations) {

            JsonNode json = objectMapper.readTree(
                evaluation.getResponse()
            );

            JsonNode summary = json.path("summary");

            totalResults += evaluation.getTotalResults();

            compliant += summary
                .path("COMPLIANT").asLong(0);

            nonCompliant += summary
                .path("NON_COMPLIANT").asLong(0);

            notFound += summary
                .path("NOT_FOUND").asLong(0);

            ambiguous += summary
                .path("AMBIGUOUS").asLong(0);

            humanReview += summary
                .path("HUMAN_REVIEW").asLong(0);
        }

        Map<String, Object> stats =
            new LinkedHashMap<>();

        stats.put(
            "total_evaluations",
            evaluations.size()
        );

        stats.put("total_results", totalResults);
        stats.put("compliant", compliant);
        stats.put("non_compliant", nonCompliant);
        stats.put("not_found", notFound);
        stats.put("ambiguous", ambiguous);
        stats.put("human_review", humanReview);

        return stats;
    }
}