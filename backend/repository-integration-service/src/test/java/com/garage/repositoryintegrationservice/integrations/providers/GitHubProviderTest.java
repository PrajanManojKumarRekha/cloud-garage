package com.garage.repositoryintegrationservice.integrations.providers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withResourceNotFound;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import java.net.URI;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class GitHubProviderTest {

  private static final ProviderSettings SETTINGS =
      new ProviderSettings(
          "client-id",
          "client-secret",
          "http://localhost:4200/integrations/callback/github",
          "repo");

  private MockRestServiceServer server;
  private GitHubProvider provider;

  @BeforeEach
  void setUp() {
    RestClient.Builder builder = RestClient.builder();
    server = MockRestServiceServer.bindTo(builder).build();
    provider = new GitHubProvider(SETTINGS, builder.build());
  }

  @Test
  void buildsAuthorizationUrlWithClientIdScopeAndState() {
    URI url = provider.authorizationUrl("state-123");

    assertThat(url.getHost()).isEqualTo("github.com");
    assertThat(url.toString())
        .contains("client_id=client-id")
        .contains("scope=repo")
        .contains("state=state-123")
        .doesNotContain("client-secret");
  }

  @Test
  void exchangesCodeForAccessToken() {
    server
        .expect(requestTo("https://github.com/login/oauth/access_token"))
        .andExpect(method(HttpMethod.POST))
        .andExpect(
            content().formDataContains(Map.of("code", "abc", "client_secret", "client-secret")))
        .andRespond(withSuccess("{\"access_token\":\"gho_token\"}", MediaType.APPLICATION_JSON));

    RepositoryCredential credential = provider.exchangeCode("abc");

    assertThat(credential.provider()).isEqualTo("github");
    assertThat(credential.accessToken()).isEqualTo("gho_token");
    assertThat(credential.expiresAt()).isNull();
    server.verify();
  }

  @Test
  void rejectsBadCodeReportedAsSuccess() {
    server
        .expect(requestTo("https://github.com/login/oauth/access_token"))
        .andRespond(
            withSuccess("{\"error\":\"bad_verification_code\"}", MediaType.APPLICATION_JSON));

    assertThatThrownBy(() -> provider.exchangeCode("used"))
        .isInstanceOf(InvalidRequestException.class);
  }

  @Test
  void reportsGitHubOutageAsProviderFailure() {
    server
        .expect(requestTo("https://github.com/login/oauth/access_token"))
        .andRespond(withServerError());

    assertThatThrownBy(() -> provider.exchangeCode("abc"))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void refreshReturnsTheSameCredentialBecauseGitHubTokensDoNotExpire() {
    RepositoryCredential credential = new RepositoryCredential("github", "gho_token", null, null);

    assertThat(provider.refresh(credential)).isSameAs(credential);
  }

  @Test
  void fetchesRepositoryWithBearerToken() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage"))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer gho_token"))
        .andRespond(
            withSuccess(
                "{\"name\":\"garage\",\"html_url\":\"https://github.com/team-jawa/garage\","
                    + "\"default_branch\":\"develop\"}",
                MediaType.APPLICATION_JSON));

    RemoteRepository repository =
        provider.fetchRepository(
            new RepositoryCredential("github", "gho_token", null, null), "team-jawa", "garage");

    assertThat(repository.name()).isEqualTo("garage");
    assertThat(repository.url()).isEqualTo("https://github.com/team-jawa/garage");
    assertThat(repository.defaultBranch()).isEqualTo("develop");
    server.verify();
  }

  @Test
  void rejectsRepositoryThatDoesNotExist() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/missing"))
        .andRespond(withResourceNotFound());

    assertThatThrownBy(
            () ->
                provider.fetchRepository(
                    new RepositoryCredential("github", "gho_token", null, null),
                    "team-jawa",
                    "missing"))
        .isInstanceOf(InvalidRequestException.class);
  }
}
