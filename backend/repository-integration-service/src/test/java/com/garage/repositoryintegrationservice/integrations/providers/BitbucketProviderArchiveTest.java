package com.garage.repositoryintegrationservice.integrations.providers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.headerDoesNotExist;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withServerError;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.shared.exceptions.ArchiveTooLargeException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import java.io.ByteArrayOutputStream;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;

class BitbucketProviderArchiveTest {

  private static final String REPO_URL = "https://bitbucket.org/ws/app";
  private static final String SHA = "24266f66df3988c2a9a99ccc9b6efc0d4b14f873";
  private static final String COMMITS =
      "https://api.bitbucket.org/2.0/repositories/ws/app/commits/";
  private static final String ARCHIVE = "https://bitbucket.org/ws/app/get/" + SHA + ".tar.gz";
  private static final MediaType GZIP = MediaType.parseMediaType("application/gzip");
  private static final RepositoryCredential CREDENTIAL =
      new RepositoryCredential("bitbucket", "bb_token", null, null);
  private static final RemoteFiles.ArchiveLimits LIMITS =
      new RemoteFiles.ArchiveLimits(64, Duration.ofSeconds(5));

  private MockRestServiceServer server;
  private BitbucketProvider provider;
  private final ByteArrayOutputStream out = new ByteArrayOutputStream();

  @BeforeEach
  void setUp() {
    RestClient.Builder builder = RestClient.builder();
    server = MockRestServiceServer.bindTo(builder).build();
    provider =
        new BitbucketProvider(
            new ProviderSettings("id", "secret", "http://localhost/callback", "repository"),
            builder.build());
  }

  // --- resolveRef ---

  @Test
  void resolvesABranchTagOrCommitToTheNewestCommitBehindIt() {
    server
        .expect(requestTo(COMMITS + "main?pagelen=1"))
        .andExpect(method(HttpMethod.GET))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer bb_token"))
        .andRespond(
            withSuccess(
                "{\"values\":[{\"hash\":\"" + SHA + "\",\"type\":\"commit\"}]}",
                MediaType.APPLICATION_JSON));

    assertThat(provider.resolveRef(CREDENTIAL, REPO_URL, "main")).isEqualTo(SHA);
    server.verify();
  }

  @Test
  void anUnknownRefIsNotFound() {
    server
        .expect(requestTo(COMMITS + "nope?pagelen=1"))
        .andRespond(withStatus(HttpStatus.NOT_FOUND));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "nope"))
        .isInstanceOf(RefNotFoundException.class);
  }

  @Test
  void aRefWithNoCommitsIsNotFound() {
    server
        .expect(requestTo(COMMITS + "main?pagelen=1"))
        .andRespond(withSuccess("{\"values\":[]}", MediaType.APPLICATION_JSON));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(RefNotFoundException.class);
  }

  @Test
  void aRejectedTokenAsksTheUserToReconnect() {
    server
        .expect(requestTo(COMMITS + "main?pagelen=1"))
        .andRespond(withStatus(HttpStatus.FORBIDDEN));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
  }

  @Test
  void throttlingAndServerErrorsAreProviderFailures() {
    server
        .expect(requestTo(COMMITS + "main?pagelen=1"))
        .andRespond(withStatus(HttpStatus.TOO_MANY_REQUESTS));
    server.expect(requestTo(COMMITS + "main?pagelen=1")).andRespond(withServerError());

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(ProviderCommunicationException.class);
    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void aHashThatIsNotACommitIdIsAProviderFailure() {
    server
        .expect(requestTo(COMMITS + "main?pagelen=1"))
        .andRespond(withSuccess("{\"values\":[{\"hash\":\"abc\"}]}", MediaType.APPLICATION_JSON));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void anUnsafeRefIsRefusedWithoutCallingBitbucket() {
    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "a..b"))
        .isInstanceOf(InvalidRequestException.class);
    server.verify();
  }

  // --- downloadArchive ---

  @Test
  void downloadsTheArchiveAtTheCommitWithTheToken() {
    byte[] archive = "tarball-bytes".getBytes(StandardCharsets.UTF_8);
    server
        .expect(requestTo(ARCHIVE))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer bb_token"))
        .andRespond(withSuccess(archive, GZIP));

    provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out);

    assertThat(out.toByteArray()).isEqualTo(archive);
    server.verify();
  }

  @Test
  void followsARedirectWithinBitbucketWithoutSendingTheTokenToAnotherHost() {
    byte[] archive = "cdn-bytes".getBytes(StandardCharsets.UTF_8);
    String cdn = "https://downloads.bitbucket.org/ws/app/" + SHA + ".tar.gz";
    server
        .expect(requestTo(ARCHIVE))
        .andRespond(withStatus(HttpStatus.FOUND).location(URI.create(cdn)));
    server
        .expect(requestTo(cdn))
        .andExpect(headerDoesNotExist(HttpHeaders.AUTHORIZATION))
        .andRespond(withSuccess(archive, GZIP));

    provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out);

    assertThat(out.toByteArray()).isEqualTo(archive);
    server.verify();
  }

  @Test
  void keepsTheTokenOnARedirectThatStaysOnTheSameHost() {
    String elsewhere = "https://bitbucket.org/ws/app/get/other.tar.gz";
    server
        .expect(requestTo(ARCHIVE))
        .andRespond(withStatus(HttpStatus.FOUND).location(URI.create(elsewhere)));
    server
        .expect(requestTo(elsewhere))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer bb_token"))
        .andRespond(withSuccess(new byte[4], GZIP));

    provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out);

    assertThat(out.size()).isEqualTo(4);
  }

  @Test
  void refusesARedirectToAnyOtherHost() {
    server
        .expect(requestTo(ARCHIVE))
        .andRespond(
            withStatus(HttpStatus.FOUND)
                .location(URI.create("https://notbitbucket.org/archive.tgz")));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ProviderCommunicationException.class);
    assertThat(out.size()).isZero();
  }

  @Test
  void refusesAnArchiveWhoseDeclaredSizeIsOverTheLimitBeforeReadingIt() {
    server
        .expect(requestTo(ARCHIVE))
        .andRespond(withSuccess(new byte[8], GZIP).header(HttpHeaders.CONTENT_LENGTH, "1000000"));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ArchiveTooLargeException.class);
    assertThat(out.size()).isZero();
  }

  @Test
  void stopsAnArchiveThatGrowsPastTheLimit() {
    server.expect(requestTo(ARCHIVE)).andRespond(withSuccess(new byte[500], GZIP));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ArchiveTooLargeException.class);
    assertThat(out.size()).isLessThanOrEqualTo(64);
  }

  @Test
  void aCommitThatIsGoneIsNotFound() {
    server.expect(requestTo(ARCHIVE)).andRespond(withStatus(HttpStatus.NOT_FOUND));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(RefNotFoundException.class);
  }

  @Test
  void aRejectedTokenOnDownloadAsksTheUserToReconnect() {
    server.expect(requestTo(ARCHIVE)).andRespond(withStatus(HttpStatus.UNAUTHORIZED));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
  }

  @Test
  void aProviderErrorOnDownloadIsAProviderFailure() {
    server.expect(requestTo(ARCHIVE)).andRespond(withServerError());

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void onlyAFullCommitIdCanBeDownloaded() {
    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, "main", LIMITS, out))
        .isInstanceOf(InvalidRequestException.class);
    server.verify();
  }
}
