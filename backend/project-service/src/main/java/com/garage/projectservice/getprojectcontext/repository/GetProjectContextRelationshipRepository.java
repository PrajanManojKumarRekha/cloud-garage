package com.garage.projectservice.getprojectcontext.repository;

import com.garage.projectservice.domain.model.ComponentRelationship;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectContextRelationshipRepository
    extends JpaRepository<ComponentRelationship, UUID> {

  List<ComponentRelationship> findAllByProjectId(UUID projectId);
}
