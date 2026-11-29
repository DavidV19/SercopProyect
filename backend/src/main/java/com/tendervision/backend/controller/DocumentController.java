package com.tendervision.backend.controller;

import java.util.Map;

import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/v1/documents")
public class DocumentController {

    @PostMapping("/upload")
    public ResponseEntity<?> uploadDocument(
            @RequestParam("file") MultipartFile file) {

        if (file.isEmpty()) {
            return ResponseEntity.badRequest().body(
                Map.of("message", "El archivo está vacío")
            );
        }

        if (!"application/pdf".equals(file.getContentType())) {
            return ResponseEntity.badRequest().body(
                Map.of("message", "Solo se permiten archivos PDF")
            );
        }

        return ResponseEntity.ok(
            Map.of(
                "message", "Documento recibido correctamente",
                "filename", file.getOriginalFilename(),
                "size", file.getSize(),
                "contentType", file.getContentType()
            )
        );
    }
}