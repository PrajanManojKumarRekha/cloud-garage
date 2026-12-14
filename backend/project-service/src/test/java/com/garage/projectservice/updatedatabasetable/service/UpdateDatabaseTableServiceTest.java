package com.garage.projectservice.updatedatabasetable.service;

import static org.assertj.core.api.Assertions.assertThat;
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
import com.garage.projectservice.updatedatabasetable.dto.UpdateDatabaseTableRequest;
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
class UpdateDatabaseTableServiceTest {

  private static final UUID PROJECT_ID = UUID.randomUUID();
  private static final UUID OWNER_ID = UUID.randomUUID();
  private static final UUID COMPONENT_ID = UUID.randomUUID();
  private static final UUID TABLE_ID = UUID.randomUUID();

  @Mock private GetProjectRepository getProjectRepository;

  @Mock private ProjectComponentCrudRepository componentRepository;

  @Mock private DatabaseTableCrudRepository databaseTableRepository;

  @Mock private ProjectContextCacheInvalidator cacheInvalidator;
  @InjectMocks private UpdateDatabaseTableService service;

  private DatabaseTable table;

  @BeforeEach
  void setUp() {
    table = new DatabaseTable(COMPONENT_ID, "Orders", "public", "Order data");
    ReflectionTestUtils.setField(table, "databaseTableId", TABLE_ID);
  }

  @Test
  void updatesOnlyTableNameAndPreservesOtherFields() {
    stubValidDatabaseTable();
    UpdateDatabaseTableRequest request = new UpdateDatabaseTableRequest();
    request.setTableName("Customers");

    var response = service.update(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID, request);

    assertThat(response.tableName()).isEqualTo("Customers");
    assertThat(table.getSchemaName()).isEqualTo("public");
    assertThat(table.getDescription()).isEqualTo("Order data");
    verify(databaseTableRepository).save(table);
  }

  @Test
  void updatesOnlySchemaName() {
    stubValidDatabaseTable();
    UpdateDatabaseTableRequest request = new UpdateDatabaseTableRequest();
    request.setSchemaName("sales");

    service.update(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID, request);

    assertThat(table.getTableName()).isEqualTo("Orders");
    assertThat(table.getSchemaName()).isEqualTo("sales");
    assertThat(table.getDescription()).isEqualTo("Order data");
    verify(databaseTableRepository).save(table);
  }

  @Test
  void updatesOnlyDescription() {
    stubValidDatabaseTable();
    UpdateDatabaseTableRequest request = new UpdateDatabaseTableRequest();
    request.setDescription("Customer orders");

    service.update(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID, request);

    assertThat(table.getTableName()).isEqualTo("Orders");
    assertThat(table.getSchemaName()).isEqualTo("public");
    assertThat(table.getDescription()).isEqualTo("Customer orders");
    verify(databaseTableRepository).save(table);
  }

  @Test
  void updatesMultipleSuppliedFieldsAndReturnsNormalizedValues() {
    stubValidDatabaseTable();
    UpdateDatabaseTableRequest request = new UpdateDatabaseTableRequest();
    request.setTableName(" Customers ");
    request.setSchemaName(" sales ");
    request.setDescription(" Customer data ");

    var response = service.update(PROJECT_ID, COMPONENT_ID, TABLE_ID, OWNER_ID, request);

    assertThat(response.tableName()).isEqualTo("Customers");
    assertThat(response.schemaName()).isEqualTo("sales");
    assertThat(response.description()).isEqualTo("Customer data");
    assertThat(table.getDatabaseTableId()).isEqualTo(TABLE_ID);
    assertThat(table.getDatabaseComponentId()).isEqualTo(COMPONENT_ID);
    verify(databaseTableRepository).save(table);
  }

  @Test
  void rejectsMissingOrWrongOwnerProjectBeforeComponentLookup() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.update(
                    PROJECT_ID,
                    COMPONENT_ID,
                    TABLE_ID,
                    OWNER_ID,
                    requestWithTableName("Customers")))
        .isInstanceOf(ProjectNotFoundException.class);

    verify(componentRepository, never()).findByComponentIdAndProjectId(any(), any());
    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
    verify(databaseTableRepository, never()).save(any());
  }

  @Test
  void rejectsComponentNotFoundInProject() {
    stubOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.update(
                    PROJECT_ID,
                    COMPONENT_ID,
                    TABLE_ID,
                    OWNER_ID,
                    requestWithTableName("Customers")))
        .isInstanceOf(ComponentNotFoundException.class);

    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
    verify(databaseTableRepository, never()).save(any());
  }

  @Test
  void rejectsNonDatabaseComponent() {
    stubOwnedProject();
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(
            Optional.of(
                new ProjectComponent(PROJECT_ID, null, "Orders", null, "service", null, null)));

    assertThatThrownBy(
            () ->
                service.update(
                    PROJECT_ID,
                    COMPONENT_ID,
                    TABLE_ID,
                    OWNER_ID,
                    requestWithTableName("Customers")))
        .isInstanceOf(InvalidRequestException.class);

    verify(databaseTableRepository, never())
        .findByDatabaseTableIdAndDatabaseComponentId(any(), any());
    verify(databaseTableRepository, never()).save(any());
  }

  @Test
  void rejectsMissingOrCrossComponentTable() {
    stubOwnedProject();
    stubDatabaseComponent();
    when(databaseTableRepository.findByDatabaseTableIdAndDatabaseComponentId(
            TABLE_ID, COMPONENT_ID))
        .thenReturn(Optional.empty());

    assertThatThrownBy(
            () ->
                service.update(
                    PROJECT_ID,
                    COMPONENT_ID,
                    TABLE_ID,
                    OWNER_ID,
                    requestWithTableName("Customers")))
        .isInstanceOf(DatabaseTableNotFoundException.class);

    verify(databaseTableRepository, never()).save(any());
  }

  private void stubValidDatabaseTable() {
    stubOwnedProject();
    stubDatabaseComponent();
    when(databaseTableRepository.findByDatabaseTableIdAndDatabaseComponentId(
            TABLE_ID, COMPONENT_ID))
        .thenReturn(Optional.of(table));
    when(databaseTableRepository.save(table)).thenReturn(table);
  }

  private void stubOwnedProject() {
    when(getProjectRepository.findByProjectIdAndOwnerUserIdAndDeletedAtIsNull(PROJECT_ID, OWNER_ID))
        .thenReturn(
            Optional.of(
                new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES)));
  }

  private void stubDatabaseComponent() {
    ProjectComponent component =
        new ProjectComponent(PROJECT_ID, null, "Database", null, "database", null, null);
    ReflectionTestUtils.setField(component, "componentId", COMPONENT_ID);
    when(componentRepository.findByComponentIdAndProjectId(COMPONENT_ID, PROJECT_ID))
        .thenReturn(Optional.of(component));
  }

  private static UpdateDatabaseTableRequest requestWithTableName(String tableName) {
    UpdateDatabaseTableRequest request = new UpdateDatabaseTableRequest();
    request.setTableName(tableName);
    return request;
  }
}
