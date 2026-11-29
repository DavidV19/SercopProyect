package com.tendervision.backend.repository;

import com.tendervision.backend.entity.Evaluation;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface EvaluationRepository
        extends JpaRepository<Evaluation, Long> {

    List<Evaluation> findAllByOrderByCreatedAtDesc();

}