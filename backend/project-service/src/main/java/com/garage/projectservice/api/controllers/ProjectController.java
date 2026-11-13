package com.garage.projectservice.api.controllers;

import com.garage.projectservice.api.dto.DatabaseTableResponse;
import com.garage.projectservice.api.dto.PageResponse;
import com.garage.projectservice.api.dto.ProjectComponentResponse;
import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.api.dto.ProjectDetailsResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createcomponent.dto.CreateProjectComponentRequest;
import com.garage.projectservice.createcomponent.service.CreateProjectComponentService;
import com.garage.projectservice.createdatabasetable.dto.CreateDatabaseTableRequest;
import com.garage.projectservice.createdatabasetable.service.CreateDatabaseTableService;
import com.garage.projectservice.createproject.dto.CreateProjectRequest;
import com.garage.projectservice.createproject.service.CreateProjectService;
import com.garage.projectservice.deletedatabasetable.service.DeleteDatabaseTableService;
import com.garage.projectservice.deleteproject.service.DeleteProjectService;
import com.garage.projectservice.deleteprojectcomponent.service.DeleteProjectComponentService;
import com.garage.projectservice.getdatabasetable.service.GetDatabaseTableService;
import com.garage.projectservice.getproject.service.GetProjectService;
import com.garage.projectservice.getprojectcomponent.service.GetProjectComponentService;
import com.garage.projectservice.getprojectcontext.service.GetProjectContextService;
import com.garage.projectservice.getprojectdetails.service.GetProjectDetailsService;
import com.garage.projectservice.listdatabasetables.service.ListDatabaseTablesService;
import com.garage.projectservice.listprojectcomponents.service.ListProjectComponentsService;
import com.garage.projectservice.listprojects.service.ListProjectsService;
import com.garage.projectservice.updatedatabasetable.dto.UpdateDatabaseTableRequest;
import com.garage.projectservice.updatedatabasetable.service.UpdateDatabaseTableService;
import com.garage.projectservice.updateproject.dto.UpdateProjectRequest;
import com.garage.projectservice.updateproject.service.UpdateProjectService;
import com.garage.projectservice.updateprojectcomponent.dto.UpdateProjectComponentRequest;
import com.garage.projectservice.updateprojectcomponent.service.UpdateProjectComponentService;
import jakarta.validation.Valid;
import java.util.List;
import java.util.UUID;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PatchMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/{version}/projects")
public class ProjectController {

  private final CreateProjectService createProjectService;
  private final CreateProjectComponentService createProjectComponentService;
  private final CreateDatabaseTableService createDatabaseTableService;
  private final ListDatabaseTablesService listDatabaseTablesService;
  private final GetDatabaseTableService getDatabaseTableService;
  private final ListProjectComponentsService listProjectComponentsService;
  private final GetProjectComponentService getProjectComponentService;
  private final GetProjectService getProjectService;
  private final GetProjectContextService getProjectContextService;
  private final GetProjectDetailsService getProjectDetailsService;
  private final ListProjectsService listProjectsService;
  private final UpdateProjectService updateProjectService;
  private final UpdateProjectComponentService updateProjectComponentService;
  private final UpdateDatabaseTableService updateDatabaseTableService;
  private final DeleteDatabaseTableService deleteDatabaseTableService;
  private final DeleteProjectComponentService deleteProjectComponentService;
  private final DeleteProjectService deleteProjectService;

  public ProjectController(
      CreateProjectService createProjectService,
      CreateProjectComponentService createProjectComponentService,
      CreateDatabaseTableService createDatabaseTableService,
      ListDatabaseTablesService listDatabaseTablesService,
      GetDatabaseTableService getDatabaseTableService,
      ListProjectComponentsService listProjectComponentsService,
      GetProjectComponentService getProjectComponentService,
      GetProjectService getProjectService,
      GetProjectContextService getProjectContextService,
      GetProjectDetailsService getProjectDetailsService,
      ListProjectsService listProjectsService,
      UpdateProjectService updateProjectService,
      UpdateProjectComponentService updateProjectComponentService,
      UpdateDatabaseTableService updateDatabaseTableService,
      DeleteDatabaseTableService deleteDatabaseTableService,
      DeleteProjectComponentService deleteProjectComponentService,
      DeleteProjectService deleteProjectService) {
    this.createProjectService = createProjectService;
    this.createProjectComponentService = createProjectComponentService;
    this.createDatabaseTableService = createDatabaseTableService;
    this.listDatabaseTablesService = listDatabaseTablesService;
    this.getDatabaseTableService = getDatabaseTableService;
    this.listProjectComponentsService = listProjectComponentsService;
    this.getProjectComponentService = getProjectComponentService;
    this.getProjectService = getProjectService;
    this.getProjectContextService = getProjectContextService;
    this.getProjectDetailsService = getProjectDetailsService;
    this.listProjectsService = listProjectsService;
    this.updateProjectService = updateProjectService;
    this.updateProjectComponentService = updateProjectComponentService;
    this.updateDatabaseTableService = updateDatabaseTableService;
    this.deleteDatabaseTableService = deleteDatabaseTableService;
    this.deleteProjectComponentService = deleteProjectComponentService;
    this.deleteProjectService = deleteProjectService;
  }

  @PostMapping(version = "1")
  ResponseEntity<ProjectResponse> create(
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody CreateProjectRequest request) {
    return ResponseEntity.status(HttpStatus.CREATED)
        .body(createProjectService.create(ownerUserId, request));
  }

  @PostMapping(value = "/{projectId}/components", version = "1")
  ResponseEntity<ProjectComponentResponse> createComponent(
      @PathVariable UUID projectId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody CreateProjectComponentRequest request) {
    return ResponseEntity.status(HttpStatus.CREATED)
        .body(createProjectComponentService.create(projectId, ownerUserId, request));
  }

  @PostMapping(value = "/{projectId}/components/{componentId}/database-tables", version = "1")
  ResponseEntity<DatabaseTableResponse> createDatabaseTable(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody CreateDatabaseTableRequest request) {
    return ResponseEntity.status(HttpStatus.CREATED)
        .body(createDatabaseTableService.create(projectId, componentId, ownerUserId, request));
  }

  @GetMapping(value = "/{projectId}/components/{componentId}/database-tables", version = "1")
  List<DatabaseTableResponse> listDatabaseTables(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    return listDatabaseTablesService.list(projectId, componentId, ownerUserId);
  }

  @GetMapping(
      value = "/{projectId}/components/{componentId}/database-tables/{databaseTableId}",
      version = "1")
  DatabaseTableResponse getDatabaseTable(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @PathVariable UUID databaseTableId,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    return getDatabaseTableService.get(projectId, componentId, databaseTableId, ownerUserId);
  }

  @PatchMapping(
      value = "/{projectId}/components/{componentId}/database-tables/{databaseTableId}",
      version = "1")
  DatabaseTableResponse updateDatabaseTable(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @PathVariable UUID databaseTableId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody UpdateDatabaseTableRequest request) {
    return updateDatabaseTableService.update(
        projectId, componentId, databaseTableId, ownerUserId, request);
  }

  @DeleteMapping(
      value = "/{projectId}/components/{componentId}/database-tables/{databaseTableId}",
      version = "1")
  ResponseEntity<Void> deleteDatabaseTable(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @PathVariable UUID databaseTableId,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    deleteDatabaseTableService.delete(projectId, componentId, databaseTableId, ownerUserId);
    return ResponseEntity.noContent().build();
  }

  @GetMapping(value = "/{projectId}/components", version = "1")
  List<ProjectComponentResponse> listComponents(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return listProjectComponentsService.list(projectId, ownerUserId);
  }

  @GetMapping(value = "/{projectId}/components/{componentId}", version = "1")
  ProjectComponentResponse getComponent(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    return getProjectComponentService.get(projectId, componentId, ownerUserId);
  }

  @PatchMapping(value = "/{projectId}/components/{componentId}", version = "1")
  ProjectComponentResponse updateComponent(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody UpdateProjectComponentRequest request) {
    return updateProjectComponentService.update(projectId, componentId, ownerUserId, request);
  }

  @DeleteMapping(value = "/{projectId}/components/{componentId}", version = "1")
  ResponseEntity<Void> deleteComponent(
      @PathVariable UUID projectId,
      @PathVariable UUID componentId,
      @RequestHeader("X-User-Id") UUID ownerUserId) {
    deleteProjectComponentService.delete(projectId, componentId, ownerUserId);
    return ResponseEntity.noContent().build();
  }

  @GetMapping(value = "/{projectId}", version = "1")
  ProjectResponse get(@PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return getProjectService.get(projectId, ownerUserId);
  }

  @GetMapping(value = "/{projectId}/context", version = "1")
  ProjectContextResponse getContext(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return getProjectContextService.get(projectId, ownerUserId);
  }

  @GetMapping(value = "/{projectId}/details", version = "1")
  ProjectDetailsResponse getDetails(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    return getProjectDetailsService.get(projectId, ownerUserId);
  }

  @GetMapping(version = "1")
  PageResponse<ProjectResponse> list(
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @RequestParam(defaultValue = "0") int page,
      @RequestParam(defaultValue = "20") int size,
      @RequestParam(defaultValue = "id,asc") String sort) {
    return listProjectsService.list(ownerUserId, page, size, sort);
  }

  @PatchMapping(value = "/{projectId}", version = "1")
  ProjectResponse update(
      @PathVariable UUID projectId,
      @RequestHeader("X-User-Id") UUID ownerUserId,
      @Valid @RequestBody UpdateProjectRequest request) {
    return updateProjectService.update(projectId, ownerUserId, request);
  }

  @DeleteMapping(value = "/{projectId}", version = "1")
  ResponseEntity<Void> delete(
      @PathVariable UUID projectId, @RequestHeader("X-User-Id") UUID ownerUserId) {
    deleteProjectService.delete(projectId, ownerUserId);
    return ResponseEntity.noContent().build();
  }
}
