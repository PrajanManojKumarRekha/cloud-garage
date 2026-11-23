package com.garage.repositoryintegrationservice.integrations.files;

import com.garage.repositoryintegrationservice.shared.exceptions.ArchiveTooLargeException;
import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.URI;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.regex.Pattern;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.client.ClientHttpResponse;

/** Checks and download helpers shared by the providers' file reading. */
public final class ProviderFiles {

  private static final Pattern NAME_PART = Pattern.compile("[A-Za-z0-9._-]+");
  private static final int MAX_PATH_CHARS = 300;
  private static final int MAX_REF_CHARS = 255;
  private static final Pattern COMMIT_SHA = Pattern.compile("[0-9a-f]{40}");
  private static final int ARCHIVE_CHUNK = 64 * 1024;

  /** GitHub caps a recursive tree at 7 MB; a little more room means we never cut a valid answer. */
  public static final int MAX_LIST_BYTES = 8 * 1024 * 1024;

  private static final int CHUNK = 8 * 1024;

  // Every blocking read of a provider body runs here, so the caller can stop waiting the moment
  // the time budget runs out instead of when the stream or the HTTP client's read timeout says so.
  private static final ExecutorService READS = Executors.newVirtualThreadPerTaskExecutor();

  private ProviderFiles() {}

  /**
   * What a 4xx answer from the hosting provider means for a file call. A rejected token (401, 403)
   * is a connection the user must renew; throttling (429) is the provider failing for now; anything
   * else, such as a 404 for a private repository the token cannot see, stays neutral.
   */
  public static RuntimeException rejection(HttpStatusCode status) {
    int code = status.value();
    if (code == 401 || code == 403) {
      return new RepositoryCredentialUnavailableException(
          "The hosting provider rejected the stored credential; reconnect the repository");
    }
    if (code == 429) {
      return new ProviderCommunicationException("The hosting provider is limiting requests", null);
    }
    return new InvalidRequestException("Repository not found or not accessible");
  }

  /** The two parts of a repository address: owner (or workspace) and repository name. */
  public record Coordinates(String owner, String name) {}

  /**
   * Reads owner and name from a stored repository URL such as https://github.com/team/app. Only
   * these two parts are used; the host always comes from the provider, never from the stored URL.
   */
  public static Coordinates coordinates(String repositoryUrl) {
    String path;
    try {
      path = URI.create(repositoryUrl).getPath();
    } catch (IllegalArgumentException | NullPointerException exception) {
      throw new InvalidRequestException("The repository address cannot be used");
    }
    String[] parts = path == null ? new String[0] : path.replaceAll("^/+|/+$", "").split("/");
    if (parts.length != 2) {
      throw new InvalidRequestException("The repository address cannot be used");
    }
    String name =
        parts[1].endsWith(".git") ? parts[1].substring(0, parts[1].length() - 4) : parts[1];
    for (String part : new String[] {parts[0], name}) {
      if (!NAME_PART.matcher(part).matches() || part.equals(".") || part.equals("..")) {
        throw new InvalidRequestException("The repository address cannot be used");
      }
    }
    return new Coordinates(parts[0], name);
  }

  /**
   * Rejects paths that are empty, long, absolute, contain "..", backslashes or control characters.
   */
  public static String[] pathSegments(String path) {
    if (path == null
        || path.isBlank()
        || path.length() > MAX_PATH_CHARS
        || path.startsWith("/")
        || path.contains("\\")
        || path.chars().anyMatch(Character::isISOControl)) {
      throw new InvalidRequestException("The file path is not valid");
    }
    String[] segments = path.split("/", -1);
    for (String segment : segments) {
      if (segment.isEmpty() || segment.equals(".") || segment.equals("..")) {
        throw new InvalidRequestException("The file path is not valid");
      }
    }
    return segments;
  }

  /** A branch, tag or commit name that is safe to put in a provider URL. */
  public static String requireSafeRef(String ref) {
    if (ref == null
        || ref.isBlank()
        || ref.length() > MAX_REF_CHARS
        || ref.startsWith("-")
        || ref.contains("..")
        || ref.contains("\\")
        || ref.chars().anyMatch(c -> Character.isISOControl(c) || Character.isWhitespace(c))) {
      throw new InvalidRequestException("The ref is not valid");
    }
    return ref;
  }

  /** A full, lower-case, 40-character commit id. */
  public static String requireCommitSha(String sha) {
    if (sha == null || !COMMIT_SHA.matcher(sha).matches()) {
      throw new InvalidRequestException("The commit id is not valid");
    }
    return sha;
  }

  public static long deadline(RemoteFiles.Limits limits) {
    return System.nanoTime() + limits.timeBudget().toNanos();
  }

  public static boolean expired(long deadline) {
    return System.nanoTime() - deadline > 0;
  }

  /**
   * Reads a whole response body, failing if it is larger than `maxBytes` or the time budget runs
   * out. For answers the caller cannot use in part (a file list), so there is no partial result.
   */
  public static byte[] readAll(InputStream body, int maxBytes, long deadline) throws IOException {
    ByteArrayOutputStream bytes = new ByteArrayOutputStream();
    byte[] buffer = new byte[CHUNK];
    int read;
    while ((read = readWithin(body, buffer, deadline, "Reading the file list took too long"))
        != -1) {
      if (bytes.size() + read > maxBytes) {
        throw new ProviderCommunicationException("The file list was larger than expected", null);
      }
      bytes.write(buffer, 0, read);
    }
    return bytes.toByteArray();
  }

  /**
   * Reads at most `maxBytes` of a download and turns it into text. Stops as soon as the file is
   * known to be too big or the time budget has run out, so a huge or slow file is never held.
   */
  public static RemoteFiles.Content readText(
      InputStream body, long declaredLength, RemoteFiles.Limits limits, long deadline)
      throws IOException {
    if (declaredLength > limits.maxFileBytes()) {
      return RemoteFiles.Content.skipped(RemoteFiles.TOO_LARGE);
    }
    ByteArrayOutputStream bytes = new ByteArrayOutputStream();
    byte[] buffer = new byte[CHUNK];
    int read;
    while ((read = readWithin(body, buffer, deadline, "Reading the file took too long")) != -1) {
      if (bytes.size() + read > limits.maxFileBytes()) {
        return RemoteFiles.Content.skipped(RemoteFiles.TOO_LARGE);
      }
      bytes.write(buffer, 0, read);
    }
    byte[] data = bytes.toByteArray();
    for (byte value : data) {
      if (value == 0) {
        return RemoteFiles.Content.skipped(RemoteFiles.BINARY);
      }
    }
    try {
      return RemoteFiles.Content.text(
          StandardCharsets.UTF_8
              .newDecoder()
              .onMalformedInput(CodingErrorAction.REPORT)
              .onUnmappableCharacter(CodingErrorAction.REPORT)
              .decode(ByteBuffer.wrap(data))
              .toString());
    } catch (CharacterCodingException exception) {
      return RemoteFiles.Content.skipped(RemoteFiles.BINARY);
    }
  }

  /**
   * Copies a download to `out`, stopping with ArchiveTooLargeException the moment more than
   * `maxBytes` have arrived, or with ProviderCommunicationException when the time budget runs out.
   * Returns the number of bytes copied.
   */
  public static long copyWithin(InputStream body, OutputStream out, long maxBytes, long deadline)
      throws IOException {
    byte[] buffer = new byte[ARCHIVE_CHUNK];
    long total = 0;
    int read;
    while ((read = readWithin(body, buffer, deadline, "Downloading the archive took too long"))
        != -1) {
      total += read;
      if (total > maxBytes) {
        throw new ArchiveTooLargeException(maxBytes);
      }
      out.write(buffer, 0, read);
    }
    return total;
  }

  /**
   * One read of the body that waits no longer than the time left. The deadline is checked after
   * every read, the end of the stream included, so a body that ends late is still too slow.
   */
  private static int readWithin(InputStream body, byte[] buffer, long deadline, String tooSlow)
      throws IOException {
    long remaining = deadline - System.nanoTime();
    if (remaining <= 0) {
      throw new ProviderCommunicationException(tooSlow, null);
    }
    Future<Integer> pending = READS.submit(() -> body.read(buffer));
    try {
      int read = pending.get(remaining, TimeUnit.NANOSECONDS);
      if (expired(deadline)) {
        throw new ProviderCommunicationException(tooSlow, null);
      }
      return read;
    } catch (TimeoutException exception) {
      // Interrupting a virtual thread blocked on a socket read closes that socket, so the stalled
      // connection is dropped rather than left for Spring to drain.
      pending.cancel(true);
      throw new ProviderCommunicationException(tooSlow, null);
    } catch (InterruptedException exception) {
      pending.cancel(true);
      Thread.currentThread().interrupt();
      throw new ProviderCommunicationException(tooSlow, null);
    } catch (ExecutionException exception) {
      Throwable cause = exception.getCause();
      if (cause instanceof IOException io) {
        throw io;
      }
      if (cause instanceof RuntimeException runtime) {
        throw runtime;
      }
      throw new IOException(cause);
    }
  }

  /**
   * Closes a provider response off the caller's thread. Spring's close first reads whatever is left
   * of the body, which on a stalled connection would hold the caller until the HTTP client's own
   * 10-second read timeout, past the time budget a timed-out read just enforced.
   */
  public static void closeInBackground(ClientHttpResponse response) {
    Thread.startVirtualThread(response::close);
  }
}
