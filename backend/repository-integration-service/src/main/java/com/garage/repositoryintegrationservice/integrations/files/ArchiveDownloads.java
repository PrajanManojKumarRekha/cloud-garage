package com.garage.repositoryintegrationservice.integrations.files;

import com.garage.repositoryintegrationservice.shared.exceptions.ArchiveTooLargeException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RefNotFoundException;
import java.io.IOException;
import java.io.OutputStream;
import java.net.URI;
import java.util.Locale;
import java.util.function.Predicate;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.client.ClientHttpResponse;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

/**
 * Downloads a repository archive from a provider, following at most one redirect.
 *
 * <p>The client must not follow redirects itself. A redirect is only followed to a host the caller
 * allows, and the credential goes along only when that host is the one the download started on
 * (GitHub's redirect target is a signed URL on another host and must not receive it).
 */
public final class ArchiveDownloads {

  private static final int MAX_REDIRECTS = 1;

  private ArchiveDownloads() {}

  /**
   * Writes the archive at `start` to `out`.
   *
   * @throws RefNotFoundException when the provider answers 404
   * @throws ArchiveTooLargeException when the archive is larger than `limits` allow
   */
  public static void download(
      RestClient http,
      URI start,
      String bearer,
      Predicate<String> redirectHostAllowed,
      RemoteFiles.ArchiveLimits limits,
      OutputStream out) {
    long deadline = System.nanoTime() + limits.timeBudget().toNanos();
    URI current = start;
    boolean sendCredential = true;
    for (int hop = 0; ; hop++) {
      URI from = current;
      boolean withCredential = sendCredential;
      URI next;
      try {
        next =
            http.get()
                .uri(from)
                .headers(
                    headers -> {
                      if (withCredential) {
                        headers.setBearerAuth(bearer);
                      }
                    })
                .exchange(
                    (request, response) -> {
                      try {
                        return handle(from, response, limits, deadline, out);
                      } finally {
                        // Not Spring's own close: it would drain a stalled body on this thread.
                        ProviderFiles.closeInBackground(response);
                      }
                    },
                    false);
      } catch (RestClientException exception) {
        throw new ProviderCommunicationException("The repository download failed", exception);
      }
      if (next == null) {
        return;
      }
      if (hop >= MAX_REDIRECTS) {
        throw new ProviderCommunicationException(
            "The repository download was redirected too many times", null);
      }
      requireAllowed(next, redirectHostAllowed);
      sendCredential = next.getHost().equalsIgnoreCase(start.getHost());
      current = next;
    }
  }

  /** The redirect target, or null once the body has been copied. */
  private static URI handle(
      URI from,
      ClientHttpResponse response,
      RemoteFiles.ArchiveLimits limits,
      long deadline,
      OutputStream out)
      throws IOException {
    HttpStatusCode status = response.getStatusCode();
    if (status.is3xxRedirection()) {
      String location = response.getHeaders().getFirst(HttpHeaders.LOCATION);
      if (location == null || location.isBlank()) {
        throw new ProviderCommunicationException("The repository download had no address", null);
      }
      try {
        return from.resolve(location);
      } catch (IllegalArgumentException exception) {
        throw new ProviderCommunicationException("The repository download had a bad address", null);
      }
    }
    if (status.value() == 404) {
      throw new RefNotFoundException();
    }
    if (status.is4xxClientError()) {
      throw ProviderFiles.rejection(status);
    }
    if (!status.is2xxSuccessful()) {
      throw new ProviderCommunicationException("The repository download failed", null);
    }
    if (response.getHeaders().getContentLength() > limits.maxBytes()) {
      throw new ArchiveTooLargeException(limits.maxBytes());
    }
    ProviderFiles.copyWithin(response.getBody(), out, limits.maxBytes(), deadline);
    return null;
  }

  private static void requireAllowed(URI target, Predicate<String> hostAllowed) {
    if (!"https".equalsIgnoreCase(target.getScheme())
        || target.getHost() == null
        || !hostAllowed.test(target.getHost().toLowerCase(Locale.ROOT))) {
      throw new ProviderCommunicationException(
          "The repository download was redirected to an unexpected address", null);
    }
  }
}
