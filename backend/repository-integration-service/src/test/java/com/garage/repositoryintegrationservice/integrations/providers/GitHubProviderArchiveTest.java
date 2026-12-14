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

class GitHubProviderArchiveTest {

  private static final String REPO_URL = "https://github.com/team-jawa/garage";
  private static final String SHA = "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d";
  private static final String TARBALL =
      "https://api.github.com/repos/team-jawa/garage/tarball/" + SHA;
  private static final String CODELOAD =
      "https://codeload.github.com/team-jawa/garage/legacy.tar.gz/" + SHA;
  private static final MediaType GZIP = MediaType.parseMediaType("application/gzip");
  private static final RepositoryCredential CREDENTIAL =
      new RepositoryCredential("github", "gho_token", null, null);
  private static final RemoteFiles.ArchiveLimits LIMITS =
      new RemoteFiles.ArchiveLimits(64, Duration.ofSeconds(5));

  private MockRestServiceServer server;
  private GitHubProvider provider;
  private final ByteArrayOutputStream out = new ByteArrayOutputStream();

  @BeforeEach
  void setUp() {
    RestClient.Builder builder = RestClient.builder();
    server = MockRestServiceServer.bindTo(builder).build();
    provider =
        new GitHubProvider(
            new ProviderSettings("id", "secret", "http://localhost/callback", "repo"),
            builder.build());
  }

  // --- resolveRef ---

  @Test
  void resolvesABranchToItsCommit() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/commits/main"))
        .andExpect(method(HttpMethod.GET))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer gho_token"))
        .andExpect(header(HttpHeaders.ACCEPT, "application/vnd.github.sha"))
        .andRespond(withSuccess(SHA + "\n", MediaType.TEXT_PLAIN));

    assertThat(provider.resolveRef(CREDENTIAL, REPO_URL, "main")).isEqualTo(SHA);
    server.verify();
  }

  @Test
  void anUnknownRefIsNotFound() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/commits/nope"))
        .andRespond(withStatus(HttpStatus.UNPROCESSABLE_ENTITY));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "nope"))
        .isInstanceOf(RefNotFoundException.class);
  }

  @Test
  void aMissingRepositoryIsNotFoundToo() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/commits/main"))
        .andRespond(withStatus(HttpStatus.NOT_FOUND));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(RefNotFoundException.class);
  }

  @Test
  void aRejectedTokenAsksTheUserToReconnect() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/commits/main"))
        .andRespond(withStatus(HttpStatus.UNAUTHORIZED));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
  }

  @Test
  void throttlingAndServerErrorsAreProviderFailures() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/commits/main"))
        .andRespond(withStatus(HttpStatus.TOO_MANY_REQUESTS));
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/commits/main"))
        .andRespond(withServerError());

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(ProviderCommunicationException.class);
    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void anAnswerThatIsNotACommitIdIsAProviderFailure() {
    server
        .expect(requestTo("https://api.github.com/repos/team-jawa/garage/commits/main"))
        .andRespond(withSuccess("<html>oops</html>", MediaType.TEXT_PLAIN));

    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "main"))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void anUnsafeRefIsRefusedWithoutCallingGitHub() {
    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "../x"))
        .isInstanceOf(InvalidRequestException.class);
    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, "a b"))
        .isInstanceOf(InvalidRequestException.class);
    assertThatThrownBy(() -> provider.resolveRef(CREDENTIAL, REPO_URL, ""))
        .isInstanceOf(InvalidRequestException.class);
    server.verify();
  }

  // --- downloadArchive ---

  @Test
  void followsTheRedirectWithoutSendingTheTokenToTheOtherHost() {
    byte[] archive = "tarball-bytes".getBytes(StandardCharsets.UTF_8);
    server
        .expect(requestTo(TARBALL))
        .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer gho_token"))
        .andRespond(withStatus(HttpStatus.FOUND).location(URI.create(CODELOAD)));
    server
        .expect(requestTo(CODELOAD))
        .andExpect(headerDoesNotExist(HttpHeaders.AUTHORIZATION))
        .andRespond(withSuccess(archive, GZIP));

    provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out);

    assertThat(out.toByteArray()).isEqualTo(archive);
    server.verify();
  }

  @Test
  void refusesARedirectToAnyOtherHost() {
    server
        .expect(requestTo(TARBALL))
        .andRespond(
            withStatus(HttpStatus.FOUND).location(URI.create("https://evil.example/archive.tgz")));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ProviderCommunicationException.class);
    assertThat(out.size()).isZero();
    server.verify();
  }

  @Test
  void refusesARedirectThatIsNotHttps() {
    server
        .expect(requestTo(TARBALL))
        .andRespond(
            withStatus(HttpStatus.FOUND)
                .location(URI.create("http://codeload.github.com/team-jawa/garage/x")));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void followsOnlyOneRedirect() {
    server
        .expect(requestTo(TARBALL))
        .andRespond(withStatus(HttpStatus.FOUND).location(URI.create(CODELOAD)));
    server
        .expect(requestTo(CODELOAD))
        .andRespond(withStatus(HttpStatus.FOUND).location(URI.create(CODELOAD + "2")));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void refusesAnArchiveWhoseDeclaredSizeIsOverTheLimitBeforeReadingIt() {
    server
        .expect(requestTo(TARBALL))
        .andRespond(withSuccess(new byte[8], GZIP).header(HttpHeaders.CONTENT_LENGTH, "1000000"));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ArchiveTooLargeException.class);
    assertThat(out.size()).isZero();
  }

  @Test
  void stopsAnArchiveThatGrowsPastTheLimit() {
    server.expect(requestTo(TARBALL)).andRespond(withSuccess(new byte[500], GZIP));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(ArchiveTooLargeException.class);
    assertThat(out.size()).isLessThanOrEqualTo(64);
  }

  @Test
  void aCommitThatIsGoneIsNotFound() {
    server.expect(requestTo(TARBALL)).andRespond(withStatus(HttpStatus.NOT_FOUND));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(RefNotFoundException.class);
  }

  @Test
  void aRejectedTokenOnDownloadAsksTheUserToReconnect() {
    server.expect(requestTo(TARBALL)).andRespond(withStatus(HttpStatus.FORBIDDEN));

    assertThatThrownBy(() -> provider.downloadArchive(CREDENTIAL, REPO_URL, SHA, LIMITS, out))
        .isInstanceOf(RepositoryCredentialUnavailableException.class);
  }

  @Test
  void aProviderErrorOnDownloadIsAProviderFailure() {
    server.expect(requestTo(TARBALL)).andRespond(withStatus(HttpStatus.BAD_GATEWAY));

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
