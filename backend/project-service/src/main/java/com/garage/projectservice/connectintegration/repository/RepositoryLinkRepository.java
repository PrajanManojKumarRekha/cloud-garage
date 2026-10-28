package com.garage.projectservice.connectintegration.repository;

import com.garage.projectservice.domain.model.CodeRepository;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface RepositoryLinkRepository extends JpaRepository<CodeRepository, UUID> {

  Optional<CodeRepository> findFirstByProjectIdAndProvider(UUID projectId, String provider);
}
