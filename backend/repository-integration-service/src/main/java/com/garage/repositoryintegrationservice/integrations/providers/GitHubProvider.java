package com.garage.repositoryintegrationservice.integrations.providers;

import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties;
import com.garage.repositoryintegrationservice.integrations.config.OAuthProviderProperties.ProviderSettings;
import com.garage.repositoryintegrationservice.integrations.config.ProviderHttpClients;
import com.garage.repositoryintegrationservice.integrations.credentials.RepositoryCredential;
import com.garage.repositoryintegrationservice.integrations.credentials.TokenResponses;
import com.garage.repositoryintegrationservice.integrations.models.RemoteRepository;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import java.net.URI;
import java.util.Map;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.util.UriComponentsBuilder;

@Component
class GitHubProvider implements RepositoryProvider {

  private static final String NAME = "github";
  private static final String AUTHORIZE_URL = "https://github.com/login/oauth/authorize";
  private static final String TOKEN_URL = "https://github.com/login/oauth/access_token";
  private static final String API_URL = "https://api.github.com";

  private final ProviderSettings settings;
  private final RestClient http;

  @Autowired
  GitHubProvider(OAuthProviderProperties properties) {
    this(properties.integrations().get(NAME), ProviderHttpClients.create());
  }

  GitHubProvider(ProviderSettings settings, RestClient http) {
    this.settings = settings;
    this.http = http;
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
}
