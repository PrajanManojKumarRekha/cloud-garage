package com.garage.projectservice.createproject.service;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatIllegalArgumentException;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.createproject.dto.CreateProjectRequest;
import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

@ExtendWith(MockitoExtension.class)
class CreateProjectServiceTest {

  @Mock private CreateProjectRepository repository;

  @InjectMocks private CreateProjectService service;

  @Test
  void createsAndPersistsProject() {
    UUID ownerId = UUID.randomUUID();
    CreateProjectRequest request =
        new CreateProjectRequest(" Cloud Garage ", " Description ", " MICROSERVICES ");
    given(repository.save(any(Project.class))).willAnswer(invocation -> invocation.getArgument(0));

    var response = service.create(ownerId, request);

    ArgumentCaptor<Project> projectCaptor = ArgumentCaptor.forClass(Project.class);
    verify(repository).save(projectCaptor.capture());
    Project saved = projectCaptor.getValue();
    assertThat(saved.getOwnerUserId()).isEqualTo(ownerId);
    assertThat(saved.getName()).isEqualTo("Cloud Garage");
    assertThat(saved.getDescription()).isEqualTo("Description");
    assertThat(saved.getArchitectureType()).isEqualTo(ArchitectureType.MICROSERVICES);
    assertThat(response.name()).isEqualTo("Cloud Garage");
    assertThat(response.architectureType()).isEqualTo("microservices");
  }

  @Test
  void rejectsInvalidArchitectureBeforeSaving() {
    CreateProjectRequest request = new CreateProjectRequest("Garage", "Description", "invalid");

    assertThatIllegalArgumentException()
        .isThrownBy(() -> service.create(UUID.randomUUID(), request));

    verify(repository, never()).save(any());
  }
}
