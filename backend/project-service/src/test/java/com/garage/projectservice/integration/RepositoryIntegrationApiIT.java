package com.garage.projectservice.integration;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.api.dto.AuthorizationUrlResponse;
import com.garage.projectservice.api.dto.IntegrationResponse;
import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.integrations.credentials.CredentialStore;
import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.integrations.models.RemoteRepository;
import com.garage.projectservice.integrations.providers.RepositoryProvider;
import com.garage.projectservice.integrations.providers.RepositoryProviders;
import com.garage.projectservice.support.PostgresTestContainer;
import java.net.URI;
import java.sql.Timestamp;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.client.RestTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@AutoConfigureRestTestClient
class RepositoryIntegrationApiIT extends PostgresTestContainer {

  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID OTHER_USER_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");
  private static final RepositoryCredential TOKEN =
      new RepositoryCredential("github", "gho_test_token", null, null);

  @Autowired private RestTestClient restClient;

  @Autowired private CreateProjectRepository projects;

  @Autowired private JdbcTemplate jdbcTemplate;

  @Autowired private CredentialStore credentials;

  // Replaces the real registry so no request ever reaches GitHub.
  @MockitoBean private RepositoryProviders providers;

  private final RepositoryProvider github = mock(RepositoryProvider.class);

  private UUID projectId;

  @BeforeEach
  void setUp() {
    // No ON DELETE CASCADE in the schema: remove child rows before projects.
    jdbcTemplate.update("delete from code_repositories");
    jdbcTemplate.update("delete from project_integrations");
    jdbcTemplate.update("delete from oauth_states");
    projects.deleteAll();
    projectId =
        projects
            .saveAndFlush(
                new Project(OWNER_ID, "Cloud Garage", "Description", ArchitectureType.MONOLITH))
            .getProjectId();

    when(providers.get("github")).thenReturn(github);
    when(github.name()).thenReturn("github");
    when(github.authorizationUrl(anyString()))
        .thenAnswer(
            invocation ->
                URI.create("https://github.test/authorize?state=" + invocation.getArgument(0)));
  }

  @Test
  void connectsLinksListsAndDisconnectsARepository() {
    // 1. Authorize: a state row is stored and echoed in the provider URL.
    AuthorizationUrlResponse authorization =
        restClient
            .post()
            .uri("/api/1/projects/{projectId}/integrations/github/authorize", projectId)
            .header("X-User-Id", OWNER_ID.toString())
            .exchange()
            .expectStatus()
            .isOk()
            .expectBody(AuthorizationUrlResponse.class)
            .returnResult()
            .getResponseBody();
    String state =
        jdbcTemplate.queryForObject(
            "select state from oauth_states where project_id = ?", String.class, projectId);
    assertThat(authorization.authorizationUrl()).endsWith("state=" + state);

    // 2. Callback: state consumed, integration active, token stored outside the database.
    when(github.exchangeCode("one-time-code")).thenReturn(TOKEN);
    IntegrationResponse integration =
        callback(state)
            .expectStatus()
            .isOk()
            .expectBody(IntegrationResponse.class)
            .returnResult()
            .getResponseBody();
    assertThat(integration.status()).isEqualTo("active");
    assertThat(stateCount()).isZero();
    assertThat(credentials.find(integration.id())).contains(TOKEN);

    // 3. Replaying the same state is rejected.
    callback(state).expectStatus().isBadRequest();

    // 4. Link: the stored token is used to fetch the repository.
    when(github.fetchRepository(TOKEN, "octocat", "hello-world"))
        .thenReturn(
            new RemoteRepository("hello-world", "https://github.com/octocat/hello-world", "main"));
    link()
        .expectStatus()
        .isOk()
        .expectBody()
        .jsonPath("$.url")
        .isEqualTo("https://github.com/octocat/hello-world")
        .jsonPath("$.defaultBranch")
        .isEqualTo("main");
    assertThat(
            jdbcTemplate.queryForObject(
                "select name from code_repositories where project_id = ?", String.class, projectId))
        .isEqualTo("hello-world");

    // 5. List.
    restClient
        .get()
        .uri("/api/1/projects/{projectId}/integrations", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .exchange()
        .expectStatus()
        .isOk()
        .expectBody()
        .jsonPath("$.length()")
        .isEqualTo(1)
        .jsonPath("$[0].provider")
        .isEqualTo("github")
        .jsonPath("$[0].status")
        .isEqualTo("active");

    // 6. Disconnect: token deleted, integration kept as inactive.
    restClient
        .delete()
        .uri("/api/1/projects/{projectId}/integrations/github", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .exchange()
        .expectStatus()
        .isNoContent();
    assertThat(credentials.find(integration.id())).isEmpty();
    assertThat(
            jdbcTemplate.queryForObject(
                "select status from project_integrations where integration_id = ?",
                String.class,
                integration.id()))
        .isEqualTo("inactive");

    // 7. A disconnected integration can no longer link repositories.
    link().expectStatus().isNotFound();
  }

  @Test
  void hidesTheProjectFromOtherUsers() {
    restClient
        .post()
        .uri("/api/1/projects/{projectId}/integrations/github/authorize", projectId)
        .header("X-User-Id", OTHER_USER_ID.toString())
        .exchange()
        .expectStatus()
        .isNotFound();
    assertThat(stateCount()).isZero();
  }

  @Test
  void rejectsAnExpiredStateWithoutContactingTheProvider() {
    Instant past = Instant.now().minusSeconds(60);
    jdbcTemplate.update(
        "insert into oauth_states (state, project_id, owner_user_id, provider, expires_at)"
            + " values (?, ?, ?, 'github', ?)",
        "expired-state",
        projectId,
        OWNER_ID,
        Timestamp.from(past));

    callback("expired-state").expectStatus().isBadRequest();
    verify(github, never()).exchangeCode(any());
  }

  private RestTestClient.ResponseSpec callback(String state) {
    return restClient
        .post()
        .uri("/api/1/projects/{projectId}/integrations/github/callback", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .body("{\"code\":\"one-time-code\",\"state\":\"%s\"}".formatted(state))
        .exchange();
  }

  private RestTestClient.ResponseSpec link() {
    return restClient
        .put()
        .uri("/api/1/projects/{projectId}/integrations/github/repository", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .contentType(MediaType.APPLICATION_JSON)
        .body("{\"fullName\":\"octocat/hello-world\"}")
        .exchange();
  }

  private Integer stateCount() {
    return jdbcTemplate.queryForObject("select count(*) from oauth_states", Integer.class);
  }
}
