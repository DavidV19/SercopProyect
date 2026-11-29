package com.tendervision.backend.controller;

import com.tendervision.backend.service.AiService;

import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.client.RestClientException;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/ai")
public class Aicontroller {

    private final AiService aiService;

    public Aicontroller(AiService aiService) {
        this.aiService = aiService;
    }

    @GetMapping(
        value = "/health",
        produces = MediaType.APPLICATION_JSON_VALUE
    )
    public String health() {
        return aiService.checkHealth();
    }

    @PostMapping(
        value = "/analyze/demo",
        produces = MediaType.APPLICATION_JSON_VALUE
    )
    public String analyzeDemo() {
        return aiService.analyzeDemo();
    }

    @PostMapping(
        value = "/analyze",
        consumes = MediaType.MULTIPART_FORM_DATA_VALUE,
        produces = MediaType.APPLICATION_JSON_VALUE
    )
    public ResponseEntity<?> analyze(

        @RequestParam("expediente") String expediente,
        @RequestParam("entidad") String entidad,
        @RequestParam("familia") String familia,
        @RequestParam("proveedor") String proveedor,
        @RequestParam("pliego") MultipartFile pliego,
        @RequestParam("oferta") MultipartFile oferta

    ) {

        if (pliego.isEmpty() || oferta.isEmpty()) {
            return ResponseEntity.badRequest().body(
                Map.of("message", "Debes cargar ambos documentos")
            );
        }

        if (!"application/pdf".equals(pliego.getContentType())
            || !"application/pdf".equals(oferta.getContentType())) {

            return ResponseEntity.badRequest().body(
                Map.of("message", "Los documentos deben ser PDF")
            );
        }

        try {

            String result = aiService.analyze(
                expediente,
                entidad,
                familia,
                proveedor,
                pliego,
                oferta
            );

            return ResponseEntity.ok()
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(result);

        } catch (RestClientException e) {

            return ResponseEntity.status(502).body(
                Map.of(
                    "message",
                    "Error al comunicarse con el motor de IA"
                )
            );
        }
    }
}