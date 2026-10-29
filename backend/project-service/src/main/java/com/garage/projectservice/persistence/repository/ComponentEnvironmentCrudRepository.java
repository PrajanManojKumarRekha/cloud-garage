package com.garage.projectservice.persistence.repository;

import com.garage.projectservice.domain.model.ComponentEnvironment;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ComponentEnvironmentCrudRepository
    extends JpaRepository<ComponentEnvironment, UUID> {

  boolean existsByComponentId(UUID componentId);
}
