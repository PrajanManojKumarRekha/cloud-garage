package com.garage.repositoryintegrationservice.integrations.providers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withResourceNotFound;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import java.time.Duration;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class BitbucketProviderFilesTest {

  private static final String REPO_URL = "https://bitbucket.org/ws/app";
  private static final String ROOT =
      "https://api.bitbucket.org/2.0/repositories/ws/app/src/main/?max_depth=10&pagelen=100";
  private static final RepositoryCredential CREDENTIAL =
      new RepositoryCredential("bitbucket", "bb_token", null, null);
  private static final RemoteFiles.Limits LIMITS =
      new RemoteFiles.Limits(3, 50, Duration.ofSeconds(5));

  private MockRestServiceServer server;
  private BitbucketProvider provider;

  @BeforeEach
  void setUp() {
    RestClient.Builder builder = RestClient.builder();
    server = MockRestServiceServer.bindTo(builder).build();
    provider =
        new BitbucketProvider(
            new ProviderSettings("id", "secret", "http://localhost/callback", "repository"),
            builder.build());
  }

  @Test
  void listsOnlyFilesAndSkipsFoldersLinksAndSubmodules() {
    server
        .expect(requestTo(ROOT))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer bb_token"))
        .andRespond(
            withSuccess(
                "{\"values\":["
                    + "{\"path\":\"src\",\"type\":\"commit_directory\"},"
                    + "{\"path\":\"src/app.py\",\"type\":\"commit_file\",\"size\":120,\"attributes\":[]},"
                    + "{\"path\":\"link\",\"type\":\"commit_file\",\"size\":3,\"attributes\":[\"link\"]},"
                    + "{\"path\":\"mod\",\"type\":\"commit_file\",\"size\":40,\"attributes\":[\"subrepository\"]}"
                    + "]}",
                MediaType.APPLICATION_JSON));

    RemoteFiles.Listing listing = provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS);

    assertThat(listing.files()).containsExactly(new RemoteFiles.Entry("src/app.py", 120));
    assertThat(listing.truncated()).isFalse();
    server.verify();
  }

  @Test
  void followsNextPagesOnBitbucketsApiHost() {
    String page2 = "https://api.bitbucket.org/2.0/repositories/ws/app/src/main/?page=2";
    server
        .expect(requestTo(ROOT))
        .andRespond(
            withSuccess(
                "{\"values\":[{\"path\":\"a\",\"type\":\"commit_file\",\"size\":1}],\"next\":\""
                    + page2
                    + "\"}",
                MediaType.APPLICATION_JSON));
    server
        .expect(requestTo(page2))
        .andRespond(
            withSuccess(
                "{\"values\":[{\"path\":\"b\",\"type\":\"commit_file\",\"size\":2}]}",
                MediaType.APPLICATION_JSON));

    assertThat(provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS).files()).hasSize(2);
    server.verify();
  }

  @Test
  void neverFollowsANextLinkToAnotherHost() {
    server
        .expect(requestTo(ROOT))
        .andRespond(
            withSuccess(
                "{\"values\":[{\"path\":\"a\",\"type\":\"commit_file\",\"size\":1}],"
                    + "\"next\":\"https://evil.example/steal\"}",
                MediaType.APPLICATION_JSON));

    assertThat(provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS).files()).hasSize(1);
    server.verify();
  }

  @Test
  void stopsAtTheFileCountLimitAndSaysSo() {
    server
        .expect(requestTo(ROOT))
        .andRespond(
            withSuccess(
                "{\"values\":["
                    + "{\"path\":\"a\",\"type\":\"commit_file\",\"size\":1},"
                    + "{\"path\":\"b\",\"type\":\"commit_file\",\"size\":1},"
                    + "{\"path\":\"c\",\"type\":\"commit_file\",\"size\":1},"
                    + "{\"path\":\"d\",\"type\":\"commit_file\",\"size\":1}]}",
                MediaType.APPLICATION_JSON));

    RemoteFiles.Listing listing = provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS);

    assertThat(listing.files()).hasSize(3);
    assertThat(listing.truncated()).isTrue();
  }

  @Test
  void stopsListingWhenTheTimeBudgetIsSpent() {
    RemoteFiles.Limits noTime = new RemoteFiles.Limits(3, 50, Duration.ofNanos(-1));

    RemoteFiles.Listing listing = provider.listFiles(CREDENTIAL, REPO_URL, "main", noTime);

    assertThat(listing.files()).isEmpty();
    assertThat(listing.truncated()).isTrue();
    server.verify();
  }

  @Test
  void reportsAMissingRepositoryAndAnOutage() {
    server.expect(requestTo(ROOT)).andRespond(withResourceNotFound());
    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(InvalidRequestException.class);

    server.reset();
    server.expect(requestTo(ROOT)).andRespond(withStatus(HttpStatusCode.valueOf(555)));
    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void asksForAReconnectWhenBitbucketRejectsTheTokenWhileListing() {
    for (HttpStatus status : new HttpStatus[] {HttpStatus.UNAUTHORIZED, HttpStatus.FORBIDDEN}) {
      server.reset();
      server.expect(requestTo(ROOT)).andRespond(withStatus(status));

      assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
          .as(status.toString())
          .isInstanceOf(RepositoryCredentialUnavailableException.class)
          .hasMessageContaining("reconnect");
    }
  }

  @Test
  void asksForAReconnectWhenBitbucketRejectsTheTokenWhileReading() {
    for (HttpStatus status : new HttpStatus[] {HttpStatus.UNAUTHORIZED, HttpStatus.FORBIDDEN}) {
      server.reset();
      server
          .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/a.py"))
          .andRespond(withStatus(status));

      assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
          .as(status.toString())
          .isInstanceOf(RepositoryCredentialUnavailableException.class)
          .hasMessageContaining("reconnect");
    }
  }

  @Test
  void treatsBitbucketThrottlingAsAProviderFailure() {
    server.expect(requestTo(ROOT)).andRespond(withStatus(HttpStatus.TOO_MANY_REQUESTS));
    assertThatThrownBy(() -> provider.listFiles(CREDENTIAL, REPO_URL, "main", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);

    server.reset();
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/a.py"))
        .andRespond(withStatus(HttpStatus.TOO_MANY_REQUESTS));
    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void keepsOtherClientErrorsNeutral() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/a.py"))
        .andRespond(withStatus(HttpStatus.BAD_REQUEST));

    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
        .isInstanceOf(InvalidRequestException.class);
  }

  @Test
  void readsAFileAsRawText() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/src/app.py"))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer bb_token"))
        .andRespond(withSuccess("print('hi')\n", MediaType.TEXT_PLAIN));

    assertThat(provider.readFile(CREDENTIAL, REPO_URL, "main", "src/app.py", LIMITS).text())
        .isEqualTo("print('hi')\n");
    server.verify();
  }

  @Test
  void reportsAMissingFileWithoutFailing() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/gone.py"))
        .andRespond(withResourceNotFound());

    assertThat(provider.readFile(CREDENTIAL, REPO_URL, "main", "gone.py", LIMITS).skippedReason())
        .isEqualTo(RemoteFiles.NOT_FOUND);
  }

  @Test
  void treatsALfsRedirectAsNotSourceText() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/model.bin"))
        .andRespond(withStatus(HttpStatus.MOVED_PERMANENTLY));

    assertThat(provider.readFile(CREDENTIAL, REPO_URL, "main", "model.bin", LIMITS).skippedReason())
        .isEqualTo(RemoteFiles.BINARY);
  }

  @Test
  void skipsAFileOverTheSizeLimit() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/big.txt"))
        .andRespond(withSuccess("x".repeat(51), MediaType.TEXT_PLAIN));

    assertThat(provider.readFile(CREDENTIAL, REPO_URL, "main", "big.txt", LIMITS).skippedReason())
        .isEqualTo(RemoteFiles.TOO_LARGE);
  }

  @Test
  void reportsAnOutageWhenReading() {
    server
        .expect(requestTo("https://api.bitbucket.org/2.0/repositories/ws/app/src/main/a.py"))
        .andRespond(withServerError());

    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "a.py", LIMITS))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void neverCallsBitbucketForAnUnsafePath() {
    assertThatThrownBy(() -> provider.readFile(CREDENTIAL, REPO_URL, "main", "/etc/passwd", LIMITS))
        .isInstanceOf(InvalidRequestException.class);
    server.verify();
  }
}
