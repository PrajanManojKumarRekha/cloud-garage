package com.garage.repositoryintegrationservice.integrations.config;

import java.time.Duration;
import java.util.Map;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestClient;

/**
 * HTTP client shared by provider implementations, with timeouts so a slow provider cannot hang a
 * request.
 */
public final class ProviderHttpClients {

  private static final Duration CONNECT_TIMEOUT = Duration.ofSeconds(5);
  private static final Duration READ_TIMEOUT = Duration.ofSeconds(10);

  private ProviderHttpClients() {}

  public static RestClient create() {
    SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
    factory.setConnectTimeout(CONNECT_TIMEOUT);
    factory.setReadTimeout(READ_TIMEOUT);
    return RestClient.builder().requestFactory(factory).build();
  }

  /** Reads a JSON object response as a map. */
  @SuppressWarnings("unchecked")
  public static Map<String, Object> jsonBody(RestClient.ResponseSpec response) {
    return response.body(Map.class);
  }
}
