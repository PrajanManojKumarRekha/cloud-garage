package com.garage.projectservice.listprojects.service;

import com.garage.projectservice.api.dto.PageResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.listprojects.repository.ListProjectsRepository;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ListProjectsService {

  private static final Map<String, String> SORT_FIELDS =
      Map.of("id", "projectId", "name", "name", "architectureType", "architectureType");
  private static final int MAX_PAGE_SIZE = 100;

  private final ListProjectsRepository repository;

  public ListProjectsService(ListProjectsRepository repository) {
    this.repository = repository;
  }

  @Transactional(readOnly = true)
  public PageResponse<ProjectResponse> list(
      UUID ownerUserId, int page, int size, String sortValue) {
    String[] sortParts = sortValue.split(",", -1);
    if (sortParts.length != 2) {
      throw new InvalidRequestException("sort must use the format field,direction");
    }
    String sortField = sortParts[0];
    String direction = sortParts[1];
    validate(page, size, sortField, direction);
    Sort.Direction sortDirection = Sort.Direction.fromString(direction);
    String entityField = SORT_FIELDS.get(sortField);
    Sort sort = Sort.by(sortDirection, entityField);
    if (!"projectId".equals(entityField)) {
      sort = sort.and(Sort.by(sortDirection, "projectId"));
    }
    Page<ProjectResponse> projects =
        repository
            .findAllByOwnerUserIdAndDeletedAtIsNull(ownerUserId, PageRequest.of(page, size, sort))
            .map(ProjectResponse::from);
    return PageResponse.from(projects);
  }

  private static void validate(int page, int size, String sortField, String direction) {
    if (page < 0) {
      throw new InvalidRequestException("page must be zero or greater");
    }
    if (size < 1 || size > MAX_PAGE_SIZE) {
      throw new InvalidRequestException("size must be between 1 and 100");
    }
    if (!SORT_FIELDS.containsKey(sortField)) {
      throw new InvalidRequestException(
          "sort field must be one of " + String.join(", ", SORT_FIELDS.keySet()));
    }
    if (!List.of("asc", "desc").contains(direction.toLowerCase())) {
      throw new InvalidRequestException("sort direction must be asc or desc");
    }
  }
}
