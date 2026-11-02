package com.garage.projectservice.api.controllers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.willThrow;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

import com.garage.projectservice.api.dto.ComponentRelationshipResponse;
import com.garage.projectservice.createcomponentrelationship.dto.CreateComponentRelationshipRequest;
import com.garage.projectservice.createcomponentrelationship.service.CreateComponentRelationshipService;
import com.garage.projectservice.deletecomponentrelationship.service.DeleteComponentRelationshipService;
import com.garage.projectservice.shared.exceptions.ComponentNotFoundException;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipAlreadyExistsException;
import com.garage.projectservice.shared.exceptions.ComponentRelationshipNotFoundException;
import com.garage.projectservice.shared.exceptions.InvalidRequestException;
import com.garage.projectservice.shared.exceptions.ProjectNotFoundException;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

@WebMvcTest(ComponentRelationshipController.class)
class ComponentRelationshipControllerWebMvcTest {

  private static final UUID PROJECT_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID SOURCE_ID = UUID.fromString("44444444-4444-4444-4444-444444444444");
  private static final UUID TARGET_ID = UUID.fromString("55555555-5555-5555-5555-555555555555");
  private static final UUID RELATIONSHIP_ID =
      UUID.fromString("66666666-6666-6666-6666-666666666666");
  private static final String BASE = "/api/1/projects/{projectId}/component-relationships";

  @Autowired private MockMvcTester mvc;

  @MockitoBean private CreateComponentRelationshipService createComponentRelationshipService;

  @MockitoBean private DeleteComponentRelationshipService deleteComponentRelationshipService;

  @Test
  void createsRelationshipAndReturnsGeneratedId() {
    given(createComponentRelationshipService.create(eq(PROJECT_ID), eq(OWNER_ID), any()))
        .willReturn(
            new ComponentRelationshipResponse(RELATIONSHIP_ID, SOURCE_ID, TARGET_ID, "CALLS"));

    assertThat(post(body(SOURCE_ID, TARGET_ID, "CALLS")))
        .hasStatus(HttpStatus.CREATED)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.id").isEqualTo(RELATIONSHIP_ID.toString());
              assertThat(body)
                  .extractingPath("$.sourceComponentId")
                  .isEqualTo(SOURCE_ID.toString());
              assertThat(body)
                  .extractingPath("$.targetComponentId")
                  .isEqualTo(TARGET_ID.toString());
              assertThat(body).extractingPath("$.relationshipType").isEqualTo("CALLS");
            });

    ArgumentCaptor<CreateComponentRelationshipRequest> captor =
        ArgumentCaptor.forClass(CreateComponentRelationshipRequest.class);
    verify(createComponentRelationshipService)
        .create(eq(PROJECT_ID), eq(OWNER_ID), captor.capture());
    assertThat(captor.getValue().sourceComponentId()).isEqualTo(SOURCE_ID);
    assertThat(captor.getValue().targetComponentId()).isEqualTo(TARGET_ID);
    assertThat(captor.getValue().relationshipType()).isEqualTo("CALLS");
  }

  @Test
  void rejectsUnsupportedRelationshipTypeBeforeCallingTheService() {
    assertThat(post(body(SOURCE_ID, TARGET_ID, "HTTP")))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .extractingPath("$.errors.relationshipType")
        .isNotNull();

    verifyNoInteractions(createComponentRelationshipService);
  }

  @Test
  void rejectsMissingComponentIdsBeforeCallingTheService() {
    assertThat(post("{\"relationshipType\": \"CALLS\"}"))
        .hasStatus(HttpStatus.BAD_REQUEST)
        .bodyJson()
        .satisfies(
            body -> {
              assertThat(body).extractingPath("$.errors.sourceComponentId").isNotNull();
              assertThat(body).extractingPath("$.errors.targetComponentId").isNotNull();
            });

    verifyNoInteractions(createComponentRelationshipService);
  }

  @Test
  void mapsDuplicateRelationshipToConflict() {
    given(createComponentRelationshipService.create(eq(PROJECT_ID), eq(OWNER_ID), any()))
        .willThrow(new ComponentRelationshipAlreadyExistsException(SOURCE_ID, TARGET_ID, "CALLS"));

    assertThat(post(body(SOURCE_ID, TARGET_ID, "CALLS")))
        .hasStatus(HttpStatus.CONFLICT)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component relationship already exists");
  }

  @Test
  void mapsSelfRelationshipToBadRequest() {
    given(createComponentRelationshipService.create(eq(PROJECT_ID), eq(OWNER_ID), any()))
        .willThrow(
            new InvalidRequestException("A component cannot have a relationship with itself"));

    assertThat(post(body(SOURCE_ID, SOURCE_ID, "CALLS"))).hasStatus(HttpStatus.BAD_REQUEST);
  }

  @Test
  void mapsUnknownOrCrossProjectComponentToNotFound() {
    given(createComponentRelationshipService.create(eq(PROJECT_ID), eq(OWNER_ID), any()))
        .willThrow(new ComponentNotFoundException(TARGET_ID));

    assertThat(post(body(SOURCE_ID, TARGET_ID, "CALLS")))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component not found");
  }

  @Test
  void mapsProjectNotOwnedByCallerToNotFound() {
    given(createComponentRelationshipService.create(eq(PROJECT_ID), eq(OWNER_ID), any()))
        .willThrow(new ProjectNotFoundException(PROJECT_ID));

    assertThat(post(body(SOURCE_ID, TARGET_ID, "CALLS"))).hasStatus(HttpStatus.NOT_FOUND);
  }

  @Test
  void requiresTheGatewayIdentityHeader() {
    assertThat(
            mvc.post()
                .uri(BASE, PROJECT_ID)
                .contentType(MediaType.APPLICATION_JSON)
                .content(body(SOURCE_ID, TARGET_ID, "CALLS")))
        .hasStatus(HttpStatus.BAD_REQUEST);

    verifyNoInteractions(createComponentRelationshipService);
  }

  @Test
  void deletesRelationshipWithNoContent() {
    assertThat(
            mvc.delete()
                .uri(BASE + "/{relationshipId}", PROJECT_ID, RELATIONSHIP_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NO_CONTENT);

    verify(deleteComponentRelationshipService).delete(PROJECT_ID, RELATIONSHIP_ID, OWNER_ID);
  }

  @Test
  void mapsMissingRelationshipOnDeleteToNotFound() {
    willThrow(new ComponentRelationshipNotFoundException(RELATIONSHIP_ID))
        .given(deleteComponentRelationshipService)
        .delete(PROJECT_ID, RELATIONSHIP_ID, OWNER_ID);

    assertThat(
            mvc.delete()
                .uri(BASE + "/{relationshipId}", PROJECT_ID, RELATIONSHIP_ID)
                .header("X-User-Id", OWNER_ID.toString()))
        .hasStatus(HttpStatus.NOT_FOUND)
        .bodyJson()
        .extractingPath("$.title")
        .isEqualTo("Component relationship not found");
  }

  private MockMvcTester.MockMvcRequestBuilder post(String content) {
    return mvc.post()
        .uri(BASE, PROJECT_ID)
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .content(content);
  }

  private static String body(UUID sourceComponentId, UUID targetComponentId, String type) {
    return """
        {
          "sourceComponentId": "%s",
          "targetComponentId": "%s",
          "relationshipType": "%s"
        }
        """
        .formatted(sourceComponentId, targetComponentId, type);
  }
}
