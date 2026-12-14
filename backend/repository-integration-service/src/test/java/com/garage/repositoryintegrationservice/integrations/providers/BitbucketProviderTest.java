package com.garage.repositoryintegrationservice.integrations.providers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.content;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withBadRequest;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withResourceNotFound;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Base64;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class BitbucketProviderTest {

  private static final String TOKEN_URL = "https://bitbucket.org/site/oauth2/access_token";
  private static final ProviderSettings SETTINGS =
      new ProviderSettings(
          "consumer-key",
          "consumer-secret",
          "http://localhost:4200/integrations/callback/bitbucket",
          "repository");
  private static final String BASIC_AUTH =
      "Basic "
          + Base64.getEncoder()
              .encodeToString("consumer-key:consumer-secret".getBytes(StandardCharsets.UTF_8));

  private MockRestServiceServer server;
  private BitbucketProvider provider;

  @BeforeEach
  void setUp() {
    RestClient.Builder builder = RestClient.builder();
    server = MockRestServiceServer.bindTo(builder).build();
    provider = new BitbucketProvider(SETTINGS, builder.build());
  }

  @Test
  void buildsAuthorizationUrlWithClientIdAndState() {
    URI url = provider.authorizationUrl("state-123");

    assertThat(url.getHost()).isEqualTo("bitbucket.org");
    assertThat(url.toString())
        .contains("client_id=consumer-key")
        .contains("response_type=code")
        .contains("state=state-123")
        .doesNotContain("consumer-secret");
  }

  @Test
  void exchangesCodeUsingBasicAuth() {
    server
        .expect(requestTo(TOKEN_URL))
        .andExpect(method(HttpMethod.POST))
        .andExpect(header(HttpHeaders.AUTHORIZATION, BASIC_AUTH))
        .andExpect(
            content().formDataContains(Map.of("grant_type", "authorization_code", "code", "abc")))
        .andRespond(
            withSuccess(
                "{\"access_token\":\"a1\",\"refresh_token\":\"r1\",\"expires_in\":7200}",
                MediaType.APPLICATION_JSON));

    RepositoryCredential credential = provider.exchangeCode("abc");

    assertThat(credential.provider()).isEqualTo("bitbucket");
    assertThat(credential.accessToken()).isEqualTo("a1");
    assertThat(credential.refreshToken()).isEqualTo("r1");
    assertThat(credential.expiresAt()).isAfter(Instant.now());
    server.verify();
  }

  @Test
  void refreshesAnExpiredToken() {
    server
        .expect(requestTo(TOKEN_URL))
        .andExpect(header(HttpHeaders.AUTHORIZATION, BASIC_AUTH))
        .andExpect(
            content()
                .formDataContains(Map.of("grant_type", "refresh_token", "refresh_token", "r1")))
        .andRespond(
            withSuccess(
                "{\"access_token\":\"a2\",\"expires_in\":7200}", MediaType.APPLICATION_JSON));

    RepositoryCredential refreshed =
        provider.refresh(
            new RepositoryCredential("bitbucket", "a1", "r1", Instant.now().minusSeconds(1)));

    assertThat(refreshed.accessToken()).isEqualTo("a2");
    assertThat(refreshed.refreshToken()).isEqualTo("r1");
    server.verify();
  }

  @Test
  void refusesToRefreshWithoutRefreshToken() {
    assertThatThrownBy(
            () ->
                provider.refresh(new RepositoryCredential("bitbucket", "a1", null, Instant.now())))
        .isInstanceOf(InvalidRequestException.class);
  }

  @Test
  void rejectsInvalidCode() {
    server.expect(requestTo(TOKEN_URL)).andRespond(withBadRequest());

    assertThatThrownBy(() -> provider.exchangeCode("bad"))
        .isInstanceOf(InvalidRequestException.class);
  }

  @Test
  void fetchesRepositoryFromNestedFields() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/team-jawa/garage"))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer a1"))
        .andRespond(
            withSuccess(
                "{\"name\":\"garage\",\"mainbranch\":{\"name\":\"develop\"},"
                    + "\"links\":{\"html\":{\"href\":\"https://bitbucket.org/team-jawa/garage\"}}}",
                MediaType.APPLICATION_JSON));

    RemoteRepository repository =
        provider.fetchRepository(
            new RepositoryCredential("bitbucket", "a1", "r1", null), "team-jawa", "garage");

    assertThat(repository.name()).isEqualTo("garage");
    assertThat(repository.url()).isEqualTo("https://bitbucket.org/team-jawa/garage");
    assertThat(repository.defaultBranch()).isEqualTo("develop");
    server.verify();
  }

  @Test
  void rejectsRepositoryThatDoesNotExist() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/team-jawa/missing"))
        .andRespond(withResourceNotFound());

    assertThatThrownBy(
            () ->
                provider.fetchRepository(
                    new RepositoryCredential("bitbucket", "a1", "r1", null),
                    "team-jawa",
                    "missing"))
        .isInstanceOf(InvalidRequestException.class);
  }
}
