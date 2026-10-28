package com.garage.projectservice.listdatabasetables.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class ListDatabaseTablesServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectComponentCrudRepository componentRepository;

  @Mock private DatabaseTableCrudRepository databaseTableRepository;

  @InjectMocks private ListDatabaseTablesService service;

  @Test
  void listsOnlyScopedTablesInRepositoryOrder() {
    givenOwnedProject();
    givenDatabaseComponent();
    when(databaseTableRepository.findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(
            COMPONENT_ID))
        .thenReturn(
            List.of(
                new DatabaseTable(COMPONENT_ID, "Customers", "public", "Customer data"),
                new DatabaseTable(COMPONENT_ID, "Orders", "sales", "Order data")));

    List<DatabaseTableResponse> response = service.list(PROJECT_ID, COMPONENT_ID, OWNER_ID);

    assertThat(response)
        .extracting(DatabaseTableResponse::databaseComponentId)
        .containsOnly(COMPONENT_ID);
    assertThat(response)
        .extracting(DatabaseTableResponse::tableName)
        .containsExactly("Customers", "Orders");
    verify(databaseTableRepository)
        .findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(COMPONENT_ID);
  }

  @Test
  void returnsEmptyListWhenComponentHasNoTables() {
    givenOwnedProject();
    givenDatabaseComponent();
    when(databaseTableRepository.findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(
            COMPONENT_ID))
        .thenReturn(List.of());

    assertThat(service.list(PROJECT_ID, COMPONENT_ID, OWNER_ID)).isEmpty();
  }

  @Test
  void rejectsMissingOrWrongOwnerProjectBeforeComponentLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.list(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
    verify(databaseTableRepository, never())
        .findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(any());
  }

  @Test
  void rejectsMissingComponent() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.list(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(ComponentNotFoundException.class);
    verify(databaseTableRepository, never())
        .findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(any());
  }

  @Test
  void rejectsNonDatabaseComponent() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(persistedComponent("service")));

    assertThatThrownBy(() -> service.list(PROJECT_ID, COMPONENT_ID, OWNER_ID))
        .isInstanceOf(InvalidRequestException.class);
    verify(databaseTableRepository, never())
        .findAllByDatabaseComponentIdOrderByTableNameAscDatabaseTableIdAsc(any());
  }

  private void givenOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
  }

  private void givenDatabaseComponent() {
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(persistedComponent("database")));
  }

  private static ProjectComponent persistedComponent(String componentType) {
    ProjectComponent component =
        new ProjectComponent(PROJECT_ID, null, "Database", null, componentType, null, null);
    ReflectionTestUtils.setField(component, "componentId", COMPONENT_ID);
    return component;
  }
}
