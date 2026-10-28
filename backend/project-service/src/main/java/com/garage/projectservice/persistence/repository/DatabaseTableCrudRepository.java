package com.garage.projectservice.persistence.repository;

import com.garage.projectservice.domain.model.DatabaseTable;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface DatabaseTableCrudRepository extends JpaRepository<DatabaseTable, UUID> {

  List<DatabaseTable> findAllByDatabaseComponentIdIn(Collection<UUID> databaseComponentIds);

  List<DatabaseTable> findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(
      UUID databaseComponentId);

  Optional<DatabaseTable> findByDatabaseTableIdAndDatabaseComponentId(
      UUID databaseTableId, UUID databaseComponentId);

  boolean existsByDatabaseComponentId(UUID databaseComponentId);
}
