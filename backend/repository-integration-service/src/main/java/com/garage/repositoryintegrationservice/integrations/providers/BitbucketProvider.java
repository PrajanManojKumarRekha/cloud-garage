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
class BitbucketProvider implements RepositoryProvider {

  private static final String NAME = "bitbucket";
  private static final String AUTHORIZE_URL = "https://bitbucket.org/site/oauth2/authorize";
  private static final String TOKEN_URL = "https://bitbucket.org/site/oauth2/access_token";
  private static final String API_URL = "https://api.bitbucket.org/2.0";
  // Archives are served from the website host, not the API host.
  private static final String WEB_HOST = "bitbucket.org";
  private static final String WEB_URL = "https://" + WEB_HOST;
  private static final int MAX_COMMIT_BODY = 256 * 1024;
  private static final Duration RESOLVE_BUDGET = Duration.ofSeconds(10);
  private static final JsonMapper JSON = JsonMapper.builder().build();
  private static final TypeReference<Map<String, Object>> MAP = new TypeReference<>() {};
  // Bitbucket answers 555 if max_depth is too large, so the listing walks a bounded depth.
  private static final int LIST_DEPTH = 10;
  private static final int LIST_PAGE_SIZE = 100;

  private final ProviderSettings settings;
  private final RestClient http;
  // Never follows a redirect by itself, so the token can be withheld from another host.
  private final RestClient archiveHttp;

  @Autowired
  BitbucketProvider(OAuthProviderProperties properties) {
    this(
        properties.integrations().get(NAME),
        ProviderHttpClients.create(),
        ProviderHttpClients.createNoRedirect());
  }

  BitbucketProvider(ProviderSettings settings, RestClient http) {
    this(settings, http, http);
  }

  BitbucketProvider(ProviderSettings settings, RestClient http, RestClient archiveHttp) {
    this.settings = settings;
    this.http = http;
    this.archiveHttp = archiveHttp;
  }

  @Override
  public String name() {
    return NAME;
  }

  // Bitbucket takes the callback URL and permissions from the OAuth consumer's settings.
  @Override
  public URI authorizationUrl(String state) {
    return UriComponentsBuilder.fromUriString(AUTHORIZE_URL)
        .queryParam("client_id", settings.clientId())
        .queryParam("response_type", "code")
        .queryParam("state", state)
        .build()
        .encode()
        .toUri();
  }

  @Override
  public RepositoryCredential exchangeCode(String code) {
    MultiValueMap<String, String> form = new LinkedMultiValueMap<>();
    form.add("grant_type", "authorization_code");
    form.add("code", code);
    return requestToken(form, null);
  }

  @Override
  public RepositoryCredential refresh(RepositoryCredential credential) {
    if (credential.refreshToken() == null) {
      throw new InvalidRequestException("The connection has expired; reconnect the repository");
    }
    MultiValueMap<String, String> form = new LinkedMultiValueMap<>();
    form.add("grant_type", "refresh_token");
    form.add("refresh_token", credential.refreshToken());
    return requestToken(form, credential.refreshToken());
  }

  @Override
  public RemoteRepository fetchRepository(
      RepositoryCredential credential, String workspace, String slug) {
    try {
      Map<String, Object> body =
          ProviderHttpClients.jsonBody(
              http.get()
                  .uri(API_URL + "/repositories/{workspace}/{slug}", workspace, slug)
                  .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
                  .accept(MediaType.APPLICATION_JSON)
                  .retrieve());
      String url = body == null ? null : nested(body, "links", "html", "href");
      if (url == null) {
        throw new ProviderCommunicationException("Bitbucket response had no repository link", null);
      }
      return new RemoteRepository(
          String.valueOf(body.get("name")), url, nested(body, "mainbranch", "name"));
    } catch (HttpClientErrorException exception) {
      throw new InvalidRequestException("Repository not found or not accessible");
    } catch (RestClientException exception) {
      throw new ProviderCommunicationException("Bitbucket repository lookup failed", exception);
    }
  }

  @Override
  public RemoteFiles.Listing listFiles(
      RepositoryCredential credential,
      String repositoryUrl,
      String branch,
      RemoteFiles.Limits limits) {
    ProviderFiles.Coordinates repository = ProviderFiles.coordinates(repositoryUrl);
    // The trailing empty segment gives the trailing slash Bitbucket needs for the root folder.
    URI next =
        UriComponentsBuilder.fromUriString(API_URL)
            .pathSegment("repositories", repository.owner(), repository.name(), "src", branch)
            .path("/")
            .queryParam("max_depth", LIST_DEPTH)
            .queryParam("pagelen", LIST_PAGE_SIZE)
            .build()
            .encode()
            .toUri();
    long deadline = ProviderFiles.deadline(limits);
    List<RemoteFiles.Entry> files = new ArrayList<>();
    boolean truncated = false;
    try {
      while (next != null) {
        if (ProviderFiles.expired(deadline)) {
          truncated = true;
          break;
        }
        Map<String, Object> body =
            ProviderHttpClients.jsonBody(
                http.get()
                    .uri(next)
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
                    .accept(MediaType.APPLICATION_JSON)
                    .retrieve());
        if (body == null || !(body.get("values") instanceof List<?> values)) {
          throw new ProviderCommunicationException("Bitbucket returned an empty file list", null);
        }
        for (Object item : values) {
          if (item instanceof Map<?, ?> entry
              && "commit_file".equals(entry.get("type"))
              && entry.get("path") instanceof String path
              && !isLinkOrSubrepository(entry.get("attributes"))) {
            if (files.size() >= limits.maxFiles()) {
              return new RemoteFiles.Listing(files, true);
            }
            long size = entry.get("size") instanceof Number number ? number.longValue() : 0L;
            files.add(new RemoteFiles.Entry(path, size));
          }
        }
        next = followableNext(body.get("next"));
      }
      return new RemoteFiles.Listing(files, truncated);
    } catch (HttpClientErrorException exception) {
      throw ProviderFiles.rejection(exception.getStatusCode());
    } catch (RestClientException exception) {
      throw new ProviderCommunicationException("Bitbucket file list failed", exception);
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
            .pathSegment("repositories", repository.owner(), repository.name(), "src", branch)
            .pathSegment(ProviderFiles.pathSegments(path))
            .build()
            .encode()
            .toUri();
    long deadline = ProviderFiles.deadline(limits);
    try {
      return http.get()
          .uri(uri)
          .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
          .exchange(
              (request, response) -> {
                try {
                  HttpStatusCode status = response.getStatusCode();
                  if (status.value() == 404) {
                    return RemoteFiles.Content.skipped(RemoteFiles.NOT_FOUND);
                  }
                  if (status.is3xxRedirection()) {
                    // Bitbucket redirects Git LFS files to another host; they are not source text.
                    return RemoteFiles.Content.skipped(RemoteFiles.BINARY);
                  }
                  if (status.is4xxClientError()) {
                    throw ProviderFiles.rejection(status);
                  }
                  if (!status.is2xxSuccessful()) {
                    throw new ProviderCommunicationException("Bitbucket file read failed", null);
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
      throw new ProviderCommunicationException("Bitbucket file read failed", exception);
    }
  }

  @Override
  public String resolveRef(RepositoryCredential credential, String repositoryUrl, String ref) {
    ProviderFiles.Coordinates repository = ProviderFiles.coordinates(repositoryUrl);
    // One call answers for a branch, a tag or a commit id: the newest commit reachable from it.
    URI uri =
        UriComponentsBuilder.fromUriString(API_URL)
            .pathSegment(
                "repositories",
                repository.owner(),
                repository.name(),
                "commits",
                ProviderFiles.requireSafeRef(ref))
            .queryParam("pagelen", 1)
            .build()
            .encode()
            .toUri();
    long deadline = System.nanoTime() + RESOLVE_BUDGET.toNanos();
    try {
      return http.get()
          .uri(uri)
          .header(HttpHeaders.AUTHORIZATION, "Bearer " + credential.accessToken())
          .accept(MediaType.APPLICATION_JSON)
          .exchange(
              (request, response) -> {
                try {
                  HttpStatusCode status = response.getStatusCode();
                  if (status.value() == 404) {
                    throw new RefNotFoundException();
                  }
                  if (status.is4xxClientError()) {
                    throw ProviderFiles.rejection(status);
                  }
                  if (!status.is2xxSuccessful()) {
                    throw new ProviderCommunicationException("Bitbucket ref lookup failed", null);
                  }
                  byte[] bytes =
                      ProviderFiles.readAll(response.getBody(), MAX_COMMIT_BODY, deadline);
                  return firstCommitHash(JSON.readValue(bytes, MAP));
                } finally {
                  ProviderFiles.closeInBackground(response);
                }
              },
              false);
    } catch (RestClientException | JacksonException exception) {
      throw new ProviderCommunicationException("Bitbucket ref lookup failed", exception);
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
        UriComponentsBuilder.fromUriString(WEB_URL)
            .pathSegment(
                repository.owner(),
                repository.name(),
                "get",
                ProviderFiles.requireCommitSha(commitSha) + ".tar.gz")
            .build()
            .encode()
            .toUri();
    ArchiveDownloads.download(
        archiveHttp,
        uri,
        credential.accessToken(),
        host -> host.equals(WEB_HOST) || host.endsWith("." + WEB_HOST),
        limits,
        out);
  }

  private static String firstCommitHash(Map<String, Object> body) {
    if (body != null
        && body.get("values") instanceof List<?> values
        && !values.isEmpty()
        && values.get(0) instanceof Map<?, ?> commit
        && commit.get("hash") instanceof String hash) {
      try {
        return ProviderFiles.requireCommitSha(hash);
      } catch (InvalidRequestException exception) {
        throw new ProviderCommunicationException(
            "Bitbucket returned an unexpected commit id", null);
      }
    }
    // A ref with no commits behind it is, for our purposes, not there.
    throw new RefNotFoundException();
  }

  /** Symbolic links and submodules are listed as files but their content is not source code. */
  private static boolean isLinkOrSubrepository(Object attributes) {
    return attributes instanceof List<?> list
        && (list.contains("link") || list.contains("subrepository"));
  }

  /** Only follows a next-page link that stays on Bitbucket's API host. */
  private static URI followableNext(Object next) {
    if (next instanceof String link && link.startsWith(API_URL + "/")) {
      return URI.create(link);
    }
    return null;
  }

  private RepositoryCredential requestToken(
      MultiValueMap<String, String> form, String fallbackRefreshToken) {
    try {
      Map<String, Object> body =
          ProviderHttpClients.jsonBody(
              http.post()
                  .uri(TOKEN_URL)
                  .headers(
                      headers -> headers.setBasicAuth(settings.clientId(), settings.clientSecret()))
                  .contentType(MediaType.APPLICATION_FORM_URLENCODED)
                  .accept(MediaType.APPLICATION_JSON)
                  .body(form)
                  .retrieve());
      return TokenResponses.toCredential(NAME, body, fallbackRefreshToken);
    } catch (HttpClientErrorException exception) {
      throw new InvalidRequestException("Bitbucket rejected the authorization request");
    } catch (RestClientException exception) {
      throw new ProviderCommunicationException("Bitbucket token request failed", exception);
    }
  }

  /** Walks nested JSON objects, e.g. links -> html -> href; returns null if any step is missing. */
  private static String nested(Map<String, Object> root, String... path) {
    Object current = root;
    for (String key : path) {
      if (!(current instanceof Map<?, ?> map)) {
        return null;
      }
      current = map.get(key);
    }
    return current instanceof String value ? value : null;
  }
}
