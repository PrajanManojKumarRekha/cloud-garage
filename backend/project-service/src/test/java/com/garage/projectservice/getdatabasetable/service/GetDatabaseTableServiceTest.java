package com.garage.projectservice.getdatabasetable.service;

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
import com.garage.projectservice.shared.exceptions.DatabaseTableNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class GetDatabaseTableServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();
  private static final UUID TABLE_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectComponentCrudRepository componentRepository;

  @Mock private DatabaseTableCrudRepository databaseTableRepository;

  @InjectMocks private GetDatabaseTableService service;

  @Test
  void getsTableScopedToOwnedDatabaseComponent() {
    givenOwnedProject();
    givenDatabaseComponent();
    when(databaseTableRepository.findByDatabaseTableIdAndDatabaseComponentId(
            TABLE_ID, COMPONENT_ID))
        .thenReturn(Optional.of(new DatabaseTable(COMPONENT_ID, "Orders", "sales", "Order data")));

    DatabaseTableResponse response = service.get(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID);

    assertThat(response.databaseComponentId()).isEqualTo(COMPONENT_ID);
    assertThat(response.tableName()).isEqualTo("Orders");
    assertThat(response.schemaName()).isEqualTo("sales");
    assertThat(response.description()).isEqualTo("Order data");
    verify(databaseTableRepository)
        .findByDatabaseTableIdAndDatabaseComponentId(TABLE_ID, COMPONENT_ID);
  }

  @Test
  void rejectsMissingOrCrossComponentTable() {
    givenOwnedProject();
    givenDatabaseComponent();
    when(databaseTableRepository.findByDatabaseTableIdAndDatabaseComponentId(
            TABLE_ID, COMPONENT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(DatabaseTableNotFoundException.class);
  }

  @Test
  void rejectsMissingOrWrongOwnerProjectBeforeComponentLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
  }

  @Test
  void rejectsMissingComponent() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(() -> service.get(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(ComponentNotFoundException.class);
    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
  }

  @Test
  void rejectsNonDatabaseComponent() {
    givenOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(persistedComponent("service")));

    assertThatThrownBy(() -> service.get(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID))
        .isInstanceOf(InvalidRequestException.class);
    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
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
