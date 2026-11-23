package com.garage.repositoryintegrationservice.integrations.providers;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties;
import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.config.ProviderHttpClients;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.credentials.TokenResponses;
import com.garage.repositoryintegrationservice.integrations.files.ArchiveDownloads;
import com.garage.repositoryintegrationservice.integrations.files.ProviderFiles;
import com.garage.repositoryintegrationservice.integrations.files.RemoteFiles;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import java.io.OutputStream;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.util.UriComponentsBuilder;
import tools.jackson.core.JacksonException;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.json.JsonMapper;

@Component
class GitHubProvider implements RepositoryProvider {

  private static final String NAME = "github";
  private static final String AUTHORIZE_URL = "https://github.com/login/oauth/authorize";
  private static final String TOKEN_URL = "https://github.com/login/oauth/access_token";
  private static final String API_URL = "https://api.github.com";
  // Where GitHub's tarball redirect points; the only other host a download may be sent to.
  private static final String CODELOAD_HOST = "codeload.github.com";
  private static final int MAX_SHA_BODY = 1024;
  private static final Duration RESOLVE_BUDGET = Duration.ofSeconds(10);

  private static final JsonMapper JSON = JsonMapper.builder().build();

  private final ProviderSettings settings;
  private final RestClient http;
  // Never follows a redirect by itself: the tarball answers with one to a signed codeload URL.
  private final RestClient archiveHttp;

  @Autowired
  GitHubProvider(OAuthProviderProperties properties) {
    this(
        properties.integrations().get(NAME),
        ProviderHttpClients.create(),
        ProviderHttpClients.createNoRedirect());
  }

  GitHubProvider(ProviderSettings settings, RestClient http) {
    this(settings, http, http);
  }

  GitHubProvider(ProviderSettings settings, RestClient http, RestClient archiveHttp) {
    this.settings = settings;
    this.http = http;
    this.archiveHttp = archiveHttp;
  }

  @Override
  public String name() {
    return NAME;
  }

  @Override
  public URI authorizationUrl(String state) {
    return UriComponentsBuilder.fromUriString(AUTHORIZE_URL)
        .queryParam("client_id", settings.clientId())
        .queryParam("redirect_uri", settings.redirectUri())
        .queryParam("scope", settings.scopes())
        .queryParam("state", state)
        .build()
        .encode()
        .toUri();
  }

  @Override
  public RepositoryCredential exchangeCode(String code) {
    MultiValueMap<String, String> form = new LinkedMultiValueMap<>();
    form.add("client_id", settings.clientId());
    form.add("client_secret", settings.clientSecret());
    form.add("code", code);
    form.add("redirect_uri", settings.redirectUri());
    try {
      Map<String, Object> body =
          ProviderHttpClients.jsonBody(
              http.post()
                  .uri(TOKEN_URL)
                  .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                  .accept(MediaType.APPLICATION_JSON)
                  .body(form)
                  .retrieve());
      // GitHub reports a bad or reused code as HTTP 200 with an "error" field.
      return TokenResponses.toCredential(NAME, body, null);
    } catch (RestClientException exception) {
      throw new ProviderCommunicationException("GitHub token exchange failed", exception);
    }
  }

  @Override
  public RepositoryCredential refresh(RepositoryCredential credential) {
    return credential;
  }

  @Override
  public RemoteRepository fetchRepository(
      RepositoryCredential credential, String owner, String repo) {
    try {
      Map<String, Object> body =
          ProviderHttpClients.jsonBody(
              http.get()
                  .uri(API_URL + "/repos/{owner}/{repo}", owner, repo)
                  .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
                  .accept(MediaType.parseMediaType("application/vnd.github+json"))
                  .retrieve());
      if (body == null) {
        throw new ProviderCommunicationException("GitHub returned an empty response", null);
      }
      return new RemoteRepository(
          String.valueOf(body.get("name")),
          String.valueOf(body.get("html_url")),
          body.get("default_branch") instanceof String branch ? branch : null);
    } catch (HttpClientErrorException exception) {
      throw new InvalidRequestException("Repository not found or not accessible");
    } catch (RestClientException exception) {
      throw new ProviderCommunicationException("GitHub repository lookup failed", exception);
    }
  }

  @Override
  public RemoteFiles.Listing listFiles(
      RepositoryCredential credential,
      String repositoryUrl,
      String branch,
      RemoteFiles.Limits limits) {
    ProviderFiles.Coordinates repository = ProviderFiles.coordinates(repositoryUrl);
    URI uri =
        UriComponentsBuilder.fromUriString(API_URL)
            .pathSegment("repos", repository.owner(), repository.name(), "git", "trees", branch)
            .queryParam("recursive", "1")
            .build()
            .encode()
            .toUri();
    long deadline = ProviderFiles.deadline(limits);
    try {
      Map<String, Object> body =
          http.get()
              .uri(uri)
              .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
              .accept(MediaType.parseMediaType("application/vnd.github+json"))
              .exchange(
                  (request, response) -> {
                    try {
                      HttpStatusCode status = response.getStatusCode();
                      if (status.is4xxClientError()) {
                        throw ProviderFiles.rejection(status);
                      }
                      if (!status.is2xxSuccessful()) {
                        throw new ProviderCommunicationException("GitHub file list failed", null);
                      }
                      // Read under the time budget, then parse.
                      byte[] bytes =
                          ProviderFiles.readAll(
                              response.getBody(), ProviderFiles.MAX_LIST_BYTES, deadline);
                      return JSON.readValue(bytes, new TypeReference<Map<String, Object>>() {});
                    } finally {
                      // Not Spring's own close: it would drain a stalled body on this thread.
                      ProviderFiles.closeInBackground(response);
                    }
                  },
                  false);
      if (body == null || !(body.get("tree") instanceof List<?> tree)) {
        throw new ProviderCommunicationException("GitHub returned an empty file list", null);
      }
      List<RemoteFiles.Entry> files = new ArrayList<>();
      boolean truncated = Boolean.TRUE.equals(body.get("truncated"));
      for (Object item : tree) {
        if (item instanceof Map<?, ?> entry
            && "blob".equals(entry.get("type"))
            && entry.get("path") instanceof String path) {
          if (files.size() >= limits.maxFiles()) {
            truncated = true;
            break;
          }
          long size = entry.get("size") instanceof Number number ? number.longValue() : 0L;
          files.add(new RemoteFiles.Entry(path, size));
        }
      }
      return new RemoteFiles.Listing(files, truncated);
    } catch (RestClientException | JacksonException exception) {
      throw new ProviderCommunicationException("GitHub file list failed", exception);
    }
  }

  @Override
  public RemoteFiles.Content readFile(
      RepositoryCredential credential,
      String repositoryUrl,
      String branch,
      String path,
      RemoteFiles.Limits limits) {
    ProviderFiles.Coordinates repository = ProviderFiles.coordinates(repositoryUrl);
    URI uri =
        UriComponentsBuilder.fromUriString(API_URL)
            .pathSegment("repos", repository.owner(), repository.name(), "contents")
            .pathSegment(ProviderFiles.pathSegments(path))
            .queryParam("ref", branch)
            .build()
            .encode()
            .toUri();
    long deadline = ProviderFiles.deadline(limits);
    try {
      return http.get()
          .uri(uri)
          .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
          .accept(MediaType.parseMediaType("application/vnd.github.raw+json"))
          .exchange(
              (request, response) -> {
                try {
                  HttpStatusCode status = response.getStatusCode();
                  if (status.value() == 404) {
                    return RemoteFiles.Content.skipped(RemoteFiles.NOT_FOUND);
                  }
                  if (status.is4xxClientError()) {
                    throw ProviderFiles.rejection(status);
                  }
                  if (!status.is2xxSuccessful()) {
                    throw new ProviderCommunicationException("GitHub file read failed", null);
                  }
                  return ProviderFiles.readText(
                      response.getBody(),
                      response.getHeaders().getContentLength(),
                      limits,
                      deadline);
                } finally {
                  // Not Spring's own close: it would drain a stalled body on this thread.
                  ProviderFiles.closeInBackground(response);
                }
              },
              false);
    } catch (RestClientException exception) {
      throw new ProviderCommunicationException("GitHub file read failed", exception);
    }
  }

  @Override
  public String resolveRef(RepositoryCredential credential, String repositoryUrl, String ref) {
    ProviderFiles.Coordinates repository = ProviderFiles.coordinates(repositoryUrl);
    URI uri =
        UriComponentsBuilder.fromUriString(API_URL)
            .pathSegment(
                "repos",
                repository.owner(),
                repository.name(),
                "commits",
                ProviderFiles.requireSafeRef(ref))
            .build()
            .encode()
            .toUri();
    long deadline = System.nanoTime() + RESOLVE_BUDGET.toNanos();
    try {
      return http.get()
          .uri(uri)
          .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
          .accept(MediaType.parseMediaType("application/vnd.github.sha"))
          .exchange(
              (request, response) -> {
                try {
                  HttpStatusCode status = response.getStatusCode();
                  // GitHub answers 422 for a name that is not a branch, tag or commit.
                  if (status.value() == 404 || status.value() == 422) {
                    throw new RefNotFoundException();
                  }
                  if (status.is4xxClientError()) {
                    throw ProviderFiles.rejection(status);
                  }
                  if (!status.is2xxSuccessful()) {
                    throw new ProviderCommunicationException("GitHub ref lookup failed", null);
                  }
                  String sha =
                      new String(
                              ProviderFiles.readAll(response.getBody(), MAX_SHA_BODY, deadline),
                              StandardCharsets.UTF_8)
                          .trim();
                  return requireSha(sha);
                } finally {
                  ProviderFiles.closeInBackground(response);
                }
              },
              false);
    } catch (RestClientException exception) {
      throw new ProviderCommunicationException("GitHub ref lookup failed", exception);
    }
  }

  @Override
  public void downloadArchive(
      RepositoryCredential credential,
      String repositoryUrl,
      String commitSha,
      RemoteFiles.ArchiveLimits limits,
      OutputStream out) {
    ProviderFiles.Coordinates repository = ProviderFiles.coordinates(repositoryUrl);
    URI uri =
        UriComponentsBuilder.fromUriString(API_URL)
            .pathSegment(
                "repos",
                repository.owner(),
                repository.name(),
                "tarball",
                ProviderFiles.requireCommitSha(commitSha))
            .build()
            .encode()
            .toUri();
    ArchiveDownloads.download(
        archiveHttp,
        uri,
        credential.accessToken(),
        host -> host.equals(CODELOAD_HOST),
        limits,
        out);
  }

  private static String requireSha(String sha) {
    try {
      return ProviderFiles.requireCommitSha(sha);
    } catch (InvalidRequestException exception) {
      throw new ProviderCommunicationException("GitHub returned an unexpected commit id", null);
    }
  }
}
