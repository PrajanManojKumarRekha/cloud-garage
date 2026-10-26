package com.garage.projectservice.getprojectcontext.repository;

import com.garage.projectservice.domain.model.CodeRepository;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectContextCodeRepository extends JpaRepository<CodeRepository, UUID> {

  List<CodeRepository> findAllByProjectId(UUID projectId);
}
