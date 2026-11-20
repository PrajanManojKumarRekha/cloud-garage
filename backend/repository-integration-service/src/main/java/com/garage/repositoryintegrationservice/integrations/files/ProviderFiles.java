package com.garage.repositoryintegrationservice.integrations.files;

import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import com.garage.repositoryintegrationservice.shared.exceptions.RepositoryCredentialUnavailableException;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.URI;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.util.regex.Pattern;
import org.springframework.http.HttpStatusCode;

/** Checks and download helpers shared by the providers' file reading. */
public final class ProviderFiles {

  private static final Pattern NAME_PART = Pattern.compile("[A-Za-z0-9._-]+");
  private static final int MAX_PATH_CHARS = 300;

  /** GitHub caps a recursive tree at 7 MB; a little more room means we never cut a valid answer. */
  public static final int MAX_LIST_BYTES = 8 * 1024 * 1024;

  private static final int CHUNK = 8 * 1024;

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
    while ((read = body.read(buffer)) != -1) {
      if (expired(deadline)) {
        throw new ProviderCommunicationException("Reading the file list took too long", null);
      }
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
    while ((read = body.read(buffer)) != -1) {
      if (expired(deadline)) {
        throw new ProviderCommunicationException("Reading the file took too long", null);
      }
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
}
