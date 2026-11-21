package com.garage.repositoryintegrationservice.integrations.providers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withResourceNotFound;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.ProviderFiles;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import java.time.Duration;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class GitHubProviderFilesTest {

  private static final String REPO_URL = "https://github.com/team-jawa/garage";
  private static final RepositoryCredential CREDENTIAL =
      new RepositoryCredential("github", "gho_token", null, null);
  private static final RemoteFiles.Limits LIMITS =
      new RemoteFiles.Limits(2, 50, Duration.ofSeconds(5));

  private MockRestServiceServer server;
  private GitHubProvider provider;

  @BeforeEach
  void setUp() {
    RestClient.Builder builder = RestClient.builder();
    server = MockRestServiceServer.bindTo(builder).build();
    provider =
        new GitHubProvider(
            new ProviderSettings("id", "secret", "http://localhost/callback", "repo"),
            builder.build());
  }

  @Test
  void listsOnlyFilesWithTheirSizes() {
    server
        .expect(
            requestTo(
                "https://api.github.com/repos/team-jawa/garage/git/trees/develop?recursive=1"))
        .andExpect(method(HttpMethod.GET))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer gho_token"))
        .andRespond(
            withSuccess(
                "{\"truncated\":false,\"tree\":["
                    + "{\"path\":\"src\",\"type\":\"tree\"},"
                    + "{\"path\":\"src/app.py\",\"type\":\"blob\",\"size\":120},"
                    + "{\"path\":\"vendor/lib\",\"type\":\"commit\"}]}",
                MediaType.APPLICATION_JSON));

    RemoteFiles.Listing listing = provider.listFiles(CREDENTIAL, REPO_URL, "develop", LIMITS);

    assertThat(listing.files()).containsExactly(new RemoteFiles.Entry("src/app.py", 120));
    assertThat(listing.truncated()).isFalse();
    server.verify();
  }

  @Test
  void encodesBranchNamesThatContainSlashes() {
    server
        .expect(
            requestTo(
                "https://api.github.com/repos/team-jawa/garage/git/trees/feature%2Fx?recursive=1"))
        .andRespond(withSuccess("{\"tree\":[]}", MediaType.APPLICATION_JSON));

    assertThat(provider.listFiles(CREDENTIAL, REPO_URL, "feature/x", LIMITS).files()).isEmpty();
    server.verify();
  }

  @Test
  void stopsAtTheFileCountLimitAndSaysSo() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(
            withSuccess(
                "{\"tree\":[{\"path\":\"a\",\"type\":\"blob\",\"size\":1},"
                    + "{\"path\":\"b\",\"type\":\"blob\",\"size\":1},"
                    + "{\"path\":\"c\",\"type\":\"blob\",\"size\":1}]}",
                MediaType.APPLICATION_JSON));

    RemoteFiles.Listing listing = provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS);

    assertThat(listing.files()).hasSize(2);
    assertThat(listing.truncated()).isTrue();
  }

  @Test
  void passesOnGitHubsOwnTruncationFlag() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(withSuccess("{\"truncated\":true,\"tree\":[]}", MediaType.APPLICATION_JSON));

    assertThat(provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS).truncated()).isTrue();
  }

  @Test
  void reportsAMissingOrInaccessibleRepository() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(withResourceNotFound());

    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(InvalidRequestException.class);
  }

  @Test
  void failsAListingThatOutlastsTheTimeBudget() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(withSuccess("{\"tree\":[]}", MediaType.APPLICATION_JSON));
    RemoteFiles.Limits noTime = new RemoteFiles.Limits(2, 50, Duration.ofNanos(-1));

    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", noTime))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void failsAListingLargerThanGitHubsOwnCap() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(
            withSuccess("x".repeat(ProviderFiles.MAX_LIST_BYTES + 1), MediaType.APPLICATION_JSON));

    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void failsAListingThatIsNotJson() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(withSuccess("<html>not json</html>", MediaType.APPLICATION_JSON));

    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void reportsAGitHubOutageWhenListing() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(withServerError());

    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void readsAFileAsRawText() {
    server
        .expect(
            requestTo(
                "https://api.github.com/repos/team-jawa/garage/contents/src/app.py?ref=develop"))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer gho_token"))
        .andExpect(header(HttpHeaders.ACCEPT, "application/vnd.github.raw+json"))
        .andRespond(withSuccess("print('hi')\n", MediaType.TEXT_PLAIN));

    RemoteFiles.Content content =
        provider.readFile(CREDENTIAL, REPO_URL, "develop", "src/app.py", LIMITS);

    assertThat(content.text()).isEqualTo("print('hi')\n");
    server.verify();
  }

  @Test
  void reportsAMissingFileWithoutFailing() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/contents/gone.py?ref=main"))
        .andRespond(withResourceNotFound());

    assertThat(provider.readFile(CREDENTIAL, REPO_URL, "main", "gone.py", LIMITS).skippedReason())
        .isEqualTo(RemoteFiles.NOT_FOUND);
  }

  @Test
  void skipsAFileOverTheSizeLimit() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/contents/big.txt?ref=main"))
        .andRespond(withSuccess("x".repeat(51), MediaType.TEXT_PLAIN));

    assertThat(provider.readFile(CREDENTIAL, REPO_URL, "main", "big.txt", LIMITS).skippedReason())
        .isEqualTo(RemoteFiles.TOO_LARGE);
  }

  @Test
  void asksForAReconnectWhenGitHubRejectsTheTokenWhileReading() {
    for (HttpStatus status : new HttpStatus[] {HttpStatus.UNAUTHORIZED, HttpStatus.FORBIDDEN}) {
      server.reset();
      server
          .expect(requestTo("https://api.github.com/repos/team-jawa/garage/contents/a.py?ref=main"))
          .andRespond(withStatus(status));

      assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
          .as(status.toString())
          .isInstanceOf(RepositoryCredentialUnavailableException.class)
          .hasMessageContaining("reconnect");
    }
  }

  @Test
  void asksForAReconnectWhenGitHubRejectsTheTokenWhileListing() {
    for (HttpStatus status : new HttpStatus[] {HttpStatus.UNAUTHORIZED, HttpStatus.FORBIDDEN}) {
      server.reset();
      server
          .expect(
              requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
          .andRespond(withStatus(status));

      assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
          .as(status.toString())
          .isInstanceOf(RepositoryCredentialUnavailableException.class)
          .hasMessageContaining("reconnect");
    }
  }

  @Test
  void treatsGitHubThrottlingAsAProviderFailure() {
    server
        .expect(
            requestTo("https://api.github.com/repos/team-jawa/garage/git/trees/main?recursive=1"))
        .andRespond(withStatus(HttpStatus.TOO_MANY_REQUESTS));
    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);

    server.reset();
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/contents/a.py?ref=main"))
        .andRespond(withStatus(HttpStatus.TOO_MANY_REQUESTS));
    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void keepsOtherClientErrorsNeutral() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/contents/a.py?ref=main"))
        .andRespond(withStatus(HttpStatus.BAD_REQUEST));

    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
        .isInstanceOf(InvalidRequestException.class);
  }

  @Test
  void reportsAGitHubOutageWhenReading() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/contents/a.py?ref=main"))
        .andRespond(withServerError());

    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void neverCallsGitHubForAnUnsafePath() {
    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "../secret", LIMITS))
        .isInstanceOf(InvalidRequestException.class);
    server.verify();
  }
}
