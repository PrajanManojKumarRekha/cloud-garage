package com.garage.projectservice.deletedatabasetable.service;

import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.DatabaseTableNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class DeleteDatabaseTableServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();
  private static final UUID TABLE_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectComponentCrudRepository componentRepository;

  @Mock private DatabaseTableCrudRepository databaseTableRepository;

  @Mock private ProjectContextCacheInvalidator cacheInvalidator;
  @InjectMocks private DeleteDatabaseTableService service;

  private DatabaseTable table;

  @BeforeEach
  void setUp() {
    table = new DatabaseTable(COMPONENT_ID, "Orders", "public", "Order data");
    ReflectionTestUtils.setField(table, "databaseTableId", TABLE_ID);
  }

  @Test
  void deletesOnlyTableFoundByTableAndComponentIds() {
    givenOwnedProject();
    givenDatabaseComponent();
    when(databaseTableRepository.findByDatabaseTableIdAndDatabaseComponentId(
            TABLE_ID, COMPONENT_ID))
        .thenReturn(Optional.of(table));

    service.delete(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID);

    verify(databaseTableRepository)
        .findByDatabaseTableIdAndDatabaseComponentId(TABLE_ID, COMPONENT_ID);
    verify(databaseTableRepository).delete(table);
    verify(componentRepository, never()).delete(any(ProjectComponent.class));
  }

  @Test
  void ownershipFailureShortCircuitsComponentAndTableLookups() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.delete(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
    verify(databaseTableRepository, never()).delete(any(DatabaseTable.class));
  }

  @Test
  void missingComponentThrowsNotFoundBeforeTableLookup() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.delete(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(ComponentNotFoundException.class);

    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
    verify(databaseTableRepository, never()).delete(any(DatabaseTable.class));
  }

  @Test
  void nonDatabaseComponentIsRejectedBeforeTableLookup() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(
            Optional.of(
                new ProjectComponent(PROJECT_ID, null, "Orders", null, "service", null, null)));

    assertThatThrownBy(() -> service.delete(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(InvalidRequestException.class);

    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
    verify(databaseTableRepository, never()).delete(any(DatabaseTable.class));
  }

  @Test
  void missingOrCrossComponentTableThrowsNotFoundWithoutDeleting() {
    givenOwnedProject();
    givenDatabaseComponent();
    when(databaseTableRepository.findByDatabaseTableIdAndDatabaseComponentId(
            TABLE_ID, COMPONENT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.delete(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(DatabaseTableNotFoundException.class);

    verify(databaseTableRepository, never()).delete(any(DatabaseTable.class));
  }

  private void givenOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
  }

  private void givenDatabaseComponent() {
    ProjectComponent component =
        new ProjectComponent(PROJECT_ID, null, "Database", null, "database", null, null);
    ReflectionTestUtils.setField(component, "componentId", COMPONENT_ID);
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(component));
  }
}
