package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.CodeRepository;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface RepositoryLinkRepository
    extends JpaRepository<CodeRepository, UUID>, RepositoryLinkStore {}
