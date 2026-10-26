package com.garage.projectservice.getprojectcontext.repository;

import com.garage.projectservice.domain.model.DatabaseTable;
import java.util.Collection;
import java.util.List;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface GetProjectContextDatabaseTableRepository
    extends JpaRepository<DatabaseTable, UUID> {

  List<DatabaseTable> findAllByDatabaseComponentIdIn(Collection<UUID> databaseComponentIds);
}
