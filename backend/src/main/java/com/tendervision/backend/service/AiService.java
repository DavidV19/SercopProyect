package com.tendervision.backend.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.http.MediaType;

@Service
public class AiService {

    private final RestClient restClient;

    public AiService(
        @Value("${tendervision.ai.url}") String aiUrl
    ) {
        this.restClient = RestClient.builder()
                .baseUrl(aiUrl)
                .build();
    }

    public String checkHealth() {

        return restClient.get()
                .uri("/api/v1/health")
                .retrieve()
                .body(String.class);
    }

    public String analyzeDemo() {

        return restClient.post()
                .uri("/api/v1/analyze/demo")
                .retrieve()
                .body(String.class);
    }

    public String analyze(
            String expediente,
            String entidad,
            String familia,
            String proveedor,
            MultipartFile pliego,
            MultipartFile oferta
    ) {

        MultiValueMap<String, Object> body =
                new LinkedMultiValueMap<>();

        body.add("expediente", expediente);
        body.add("entidad", entidad);
        body.add("familia", familia);
        body.add("proveedor", proveedor);

        body.add("pliego", pliego.getResource());
        body.add("oferta", oferta.getResource());

        return restClient.post()
                .uri("/api/v1/analyze")
                .contentType(MediaType.MULTIPART_FORM_DATA)
                .body(body)
                .retrieve()
                .body(String.class);
    }
}