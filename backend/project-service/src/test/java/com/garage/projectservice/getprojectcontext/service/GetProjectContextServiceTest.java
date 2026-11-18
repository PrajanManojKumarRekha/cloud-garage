package com.garage.projectservice.getprojectcontext.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.canaccessproject.repository.CanAccessProjectRepository;
import com.garage.projectservice.getprojectcontext.metrics.ProjectContextMetrics;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.List;
import java.util.UUID;
import java.util.function.Supplier;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class GetProjectContextServiceTest {

  @Mock private CanAccessProjectRepository accessRepository;

  @Mock private GetProjectContextCacheService cacheService;

  @Mock private ProjectContextMetrics metrics;

  @InjectMocks private GetProjectContextService service;

  @BeforeEach
  void metricsPassThrough() {
    lenient()
        .when(metrics.recordGet(any()))
        .thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
    lenient()
        .when(metrics.recordProjectLookup(any()))
        .thenAnswer(invocation -> invokeSupplier(invocation.getArgument(0)));
  }

  private static Object invokeSupplier(Object argument) {
    return ((Supplier<?>) argument).get();
  }

  @Test
  void authorizesOwnerBeforeLoadingContext() {
    UUID projectId = UUID.randomUUID();
    UUID ownerUserId = UUID.randomUUID();
    ProjectContextResponse context = context(projectId);
    given(
            accessRepository.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
                projectId, ownerUserId))
        .willReturn(true);
    given(cacheService.load(projectId)).willReturn(context);

    assertThat(service.get(projectId, ownerUserId)).isSameAs(context);

    var order = inOrder(accessRepository, cacheService);
    order
        .verify(accessRepository)
        .existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(projectId, ownerUserId);
    order.verify(cacheService).load(projectId);
  }

  @Test
  void neverConsultsLoaderOrCacheWhenProjectIsNotOwned() {
    UUID projectId = UUID.randomUUID();
    UUID otherUserId = UUID.randomUUID();
    given(
            accessRepository.existsByProjectIdAndOwnerUserIdAndDeletedAtIsNull(
                projectId, otherUserId))
        .willReturn(false);

    assertThatThrownBy(() -> service.get(projectId, otherUserId))
        .isInstanceOf(ProjectNotFoundException.class)
        .hasMessageContaining(projectId.toString());
    verify(cacheService, never()).load(any());
  }

  private static ProjectContextResponse context(UUID projectId) {
    return new ProjectContextResponse(
        new ProjectResponse(projectId, "Cloud Garage", "Project description", "monolith"),
        List.of(),
        List.of(),
        List.of(),
        List.of());
  }
}
