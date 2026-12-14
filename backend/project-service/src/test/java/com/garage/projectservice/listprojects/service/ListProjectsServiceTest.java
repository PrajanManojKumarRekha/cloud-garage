package com.garage.projectservice.listprojects.service;

import static com.garage.projectservice.support.ProjectFixtures.project;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

import com.garage.projectservice.listprojects.repository.ListProjectsRepository;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import java.util.List;
import java.util.UUID;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;

@ExtendWith(MockitoExtension.class)
class ListProjectsServiceTest {

  private static final UUID OWNER_USER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");

  @Mock private ListProjectsRepository repository;

  @InjectMocks private ListProjectsService service;

  @Test
  void listsProjectsUsingIdSort() {
    given(repository.findAllByOwnerUserIdAndDeletedAtIsNull(any(), any()))
        .willAnswer(
            invocation ->
                new PageImpl<>(List.of(project(UUID.randomUUID())), invocation.getArgument(1), 1));

    var response = service.list(OWNER_USER_ID, 0, 20, "id,asc");

    ArgumentCaptor<Pageable> pageableCaptor = ArgumentCaptor.forClass(Pageable.class);
    verify(repository)
        .findAllByOwnerUserIdAndDeletedAtIsNull(
            org.mockito.ArgumentMatchers.eq(OWNER_USER_ID), pageableCaptor.capture());
    Pageable pageable = pageableCaptor.getValue();
    assertThat(pageable.getPageNumber()).isZero();
    assertThat(pageable.getPageSize()).isEqualTo(20);
    assertThat(pageable.getSort().stream().map(Sort.Order::getProperty))
        .containsExactly("projectId");
    assertThat(response.totalElements()).isEqualTo(1);
    assertThat(response.content()).hasSize(1);
  }

  @ParameterizedTest
  @MethodSource("stableSorts")
  void addsProjectIdAsStableSecondarySort(String sortValue, Sort.Direction direction) {
    given(repository.findAllByOwnerUserIdAndDeletedAtIsNull(any(), any()))
        .willAnswer(invocation -> new PageImpl<>(List.of(), invocation.getArgument(1), 0));

    service.list(OWNER_USER_ID, 2, 10, sortValue);

    ArgumentCaptor<Pageable> pageableCaptor = ArgumentCaptor.forClass(Pageable.class);
    verify(repository)
        .findAllByOwnerUserIdAndDeletedAtIsNull(
            org.mockito.ArgumentMatchers.eq(OWNER_USER_ID), pageableCaptor.capture());
    assertThat(pageableCaptor.getValue().getSort().stream())
        .extracting(Sort.Order::getProperty, Sort.Order::getDirection)
        .containsExactly(
            org.assertj.core.groups.Tuple.tuple(sortValue.split(",")[0], direction),
            org.assertj.core.groups.Tuple.tuple("projectId", direction));
  }

  @ParameterizedTest
  @MethodSource("invalidRequests")
  void rejectsInvalidPagingAndSort(int page, int size, String sortValue, String expectedMessage) {
    assertThatThrownBy(() -> service.list(OWNER_USER_ID, page, size, sortValue))
        .isInstanceOf(InvalidRequestException.class)
        .hasMessage(expectedMessage);
    verifyNoInteractions(repository);
  }

  @Test
  void rejectsUnsupportedSortField() {
    assertThatThrownBy(() -> service.list(OWNER_USER_ID, 0, 20, "createdAt,asc"))
        .isInstanceOf(InvalidRequestException.class)
        .hasMessageStartingWith("sort field must be one of ")
        .hasMessageContaining("id", "name", "architectureType");
    verifyNoInteractions(repository);
  }

  private static Stream<Arguments> stableSorts() {
    return Stream.of(
        Arguments.of("name,desc", Sort.Direction.DESC),
        Arguments.of("architectureType,DESC", Sort.Direction.DESC));
  }

  private static Stream<Arguments> invalidRequests() {
    return Stream.of(
        Arguments.of(-1, 20, "id,asc", "page must be zero or greater"),
        Arguments.of(0, 0, "id,asc", "size must be between 1 and 100"),
        Arguments.of(0, 101, "id,asc", "size must be between 1 and 100"),
        Arguments.of(0, 20, "name", "sort must use the format field,direction"),
        Arguments.of(0, 20, "name,asc,extra", "sort must use the format field,direction"),
        Arguments.of(0, 20, "name,sideways", "sort direction must be asc or desc"));
  }
}
