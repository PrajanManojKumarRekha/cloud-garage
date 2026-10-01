package com.garage.projectservice.listprojects.repository;

import com.garage.projectservice.domain.model.Project;
import java.util.UUID;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ListProjectsRepository extends JpaRepository<Project, UUID> {

  Page<Project> findAllByOwnerUserIdAndDeletedAtIsNull(UUID ownerUserId, Pageable pageable);
}
