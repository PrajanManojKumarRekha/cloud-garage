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
class BitbucketProvider implements RepositoryProvider {

  private static final String NAME = "bitbucket";
  private static final String AUTHORIZE_URL = "https://bitbucket.org/site/oauth2/authorize";
  private static final String TOKEN_URL = "https://bitbucket.org/site/oauth2/access_token";
  private static final String API_URL = "https://api.bitbucket.org/2.0";

  private final ProviderSettings settings;
  private final RestClient http;

  @Autowired
  BitbucketProvider(OAuthProviderProperties properties) {
    this(properties.integrations().get(NAME), ProviderHttpClients.create());
  }

  BitbucketProvider(ProviderSettings settings, RestClient http) {
    this.settings = settings;
    this.http = http;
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
