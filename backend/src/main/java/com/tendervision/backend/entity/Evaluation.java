package com.tendervision.backend.entity;

import jakarta.persistence.*;

import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "evaluations")
public class Evaluation {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(
        name = "analysis_id",
        nullable = false,
        unique = true
    )
    private UUID analysisId;

    @Column(nullable = false)
    private String expediente;

    @Column(nullable = false)
    private String entidad;

    @Column(nullable = false)
    private String familia;

    @Column(nullable = false)
    private String proveedor;

    @Column(name = "pliego_filename")
    private String pliegoFilename;

    @Column(name = "oferta_filename")
    private String ofertaFilename;

    @Column(name = "total_results", nullable = false)
    private Integer totalResults;

    @Column(
        name = "created_at",
        nullable = false,
        updatable = false
    )
    private Instant createdAt;

    @JdbcTypeCode(SqlTypes.JSON)
    @Column(
        name = "response",
        columnDefinition = "jsonb",
        nullable = false
    )
    private String response;

    protected Evaluation() {
    }

    public Evaluation(
            UUID analysisId,
            String expediente,
            String entidad,
            String familia,
            String proveedor,
            String pliegoFilename,
            String ofertaFilename,
            Integer totalResults,
            String response
    ) {
        this.analysisId = analysisId;
        this.expediente = expediente;
        this.entidad = entidad;
        this.familia = familia;
        this.proveedor = proveedor;
        this.pliegoFilename = pliegoFilename;
        this.ofertaFilename = ofertaFilename;
        this.totalResults = totalResults;
        this.response = response;
        this.createdAt = Instant.now();
    }

    public Long getId() {
        return id;
    }

    public UUID getAnalysisId() {
        return analysisId;
    }

    public String getExpediente() {
        return expediente;
    }

    public String getEntidad() {
        return entidad;
    }

    public String getFamilia() {
        return familia;
    }

    public String getProveedor() {
        return proveedor;
    }

    public String getPliegoFilename() {
        return pliegoFilename;
    }

    public String getOfertaFilename() {
        return ofertaFilename;
    }

    public Integer getTotalResults() {
        return totalResults;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public String getResponse() {
        return response;
    }
}