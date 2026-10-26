package com.garage.projectservice.getprojectcontext.repository;

import com.garage.projectservice.domain.model.Environment;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectContextEnvironmentRepository extends JpaRepository<Environment, UUID> {

  List<Environment> findAllByProjectId(UUID projectId);
}
