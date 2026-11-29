package com.tendervision.backend.controller;

import com.tendervision.backend.service.EvaluationService;

import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/evaluations")
public class EvaluationController {

    private final EvaluationService evaluationService;

    public EvaluationController(
            EvaluationService evaluationService
    ) {
        this.evaluationService = evaluationService;
    }

    @GetMapping
    public List<Map<String, Object>> getHistory() {

        return evaluationService.getHistory();
    }

    @GetMapping("/stats")
    public Map<String, Object> getStats() {

        return evaluationService.getStats();
    }

    @GetMapping(
        value = "/{id}",
        produces = MediaType.APPLICATION_JSON_VALUE
    )
    public ResponseEntity<String> getEvaluation(
            @PathVariable Long id
    ) {

        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_JSON)
                .body(evaluationService.getResult(id));
    }
}