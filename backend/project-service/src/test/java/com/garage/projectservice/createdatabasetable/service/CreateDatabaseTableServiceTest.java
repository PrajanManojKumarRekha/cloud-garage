package com.garage.projectservice.createdatabasetable.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.createdatabasetable.dto.CreateDatabaseTableRequest;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.DatabaseTable;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.getproject.repository.GetProjectRepository;
import com.garage.projectservice.getprojectcontext.cache.ProjectContextCacheInvalidator;
import com.garage.projectservice.persistence.repository.DatabaseTableCrudRepository;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InOrder;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class CreateDatabaseTableServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectComponentCrudRepository componentRepository;

  @Mock private DatabaseTableCrudRepository databaseTableRepository;

  @Mock private ProjectContextCacheInvalidator cacheInvalidator;
  @InjectMocks private CreateDatabaseTableService service;

  @Test
  void createsTableAfterVerifyingProjectAndScopedDatabaseComponent() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(databaseComponent()));
    when(databaseTableRepository.save(any(DatabaseTable.class)))
        .thenAnswer(invocation -> invocation.getArgument(0));

    DatabaseTableResponse response =
        service.create(
            PROJECT_ID,
            COMPONENT_ID,
            OWNER_ID,
            new CreateDatabaseTableRequest(" Orders ", " public ", " Order data "));

    InOrder order = inOrder(getProjectRepository, componentRepository, databaseTableRepository);
    order
        .verify(getProjectRepository)
        .findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID);
    order.verify(componentRepository).findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID);
    ArgumentCaptor<DatabaseTable> tableCaptor = ArgumentCaptor.forClass(DatabaseTable.class);
    order.verify(databaseTableRepository).save(tableCaptor.capture());
    DatabaseTable saved = tableCaptor.getValue();
    assertThat(saved.getDatabaseComponentId()).isEqualTo(COMPONENT_ID);
    assertThat(saved.getTableName()).isEqualTo("Orders");
    assertThat(saved.getSchemaName()).isEqualTo("public");
    assertThat(saved.getDescription()).isEqualTo("Order data");
    assertThat(response.databaseComponentId()).isEqualTo(COMPONENT_ID);
    assertThat(response.tableName()).isEqualTo("Orders");
    assertThat(response.schemaName()).isEqualTo("public");
    assertThat(response.description()).isEqualTo("Order data");
    assertThat(response.columns()).isEmpty();
    assertThat(response.foreignKeys()).isEmpty();
    assertThat(response.indexes()).isEmpty();
  }

  @Test
  void rejectsMissingOrNonOwnedProjectBeforeComponentLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.create(
                    PROJECT_ID,
                    COMPONENT_ID,
                    OWNER_ID,
                    new CreateDatabaseTableRequest("Orders", null, null)))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
    verify(databaseTableRepository, never()).save(any());
  }

  @Test
  void rejectsComponentNotFoundInProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.create(
                    PROJECT_ID,
                    COMPONENT_ID,
                    OWNER_ID,
                    new CreateDatabaseTableRequest("Orders", null, null)))
        .isInstanceOf(ComponentNotFoundException.class);

    verify(databaseTableRepository, never()).save(any());
  }

  @Test
  void rejectsNonDatabaseComponent() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(
            Optional.of(
                new ProjectComponent(PROJECT_ID, null, "Orders", null, "service", null, null)));

    assertThatThrownBy(
            () ->
                service.create(
                    PROJECT_ID,
                    COMPONENT_ID,
                    OWNER_ID,
                    new CreateDatabaseTableRequest("Orders", null, null)))
        .isInstanceOf(InvalidRequestException.class);

    verify(databaseTableRepository, never()).save(any());
  }

  private static ProjectComponent databaseComponent() {
    ProjectComponent component =
        new ProjectComponent(PROJECT_ID, null, "Database", null, "database", null, null);
    ReflectionTestUtils.setField(component, "componentId", COMPONENT_ID);
    return component;
  }
}
