package com.garage.projectservice.getprojectcontext.repository;

import com.garage.projectservice.domain.model.ProjectComponent;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectContextComponentRepository
    extends JpaRepository<ProjectComponent, UUID> {

  List<ProjectComponent> findAllByProjectId(UUID projectId);
}
