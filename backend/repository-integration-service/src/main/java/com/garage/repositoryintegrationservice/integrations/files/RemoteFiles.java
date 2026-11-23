package com.garage.repositoryintegrationservice.integrations.files;

import java.time.Duration;
import java.util.List;

/** Shapes and limits for reading a repository's files from a provider. */
public final class RemoteFiles {

  public static final String NOT_FOUND = "not_found";
  public static final String TOO_LARGE = "too_large";
  public static final String BINARY = "binary";
  public static final String TIME_LIMIT = "time_limit";
  public static final String RESPONSE_LIMIT = "response_limit";
  public static final String PROVIDER_ERROR = "provider_error";

  private RemoteFiles() {}

  /**
   * Throws InvalidRequestException unless `path` is a relative path that stays inside the
   * repository.
   */
  public static void requireSafePath(String path) {
    ProviderFiles.pathSegments(path);
  }

  /** One file in a repository; `path` is relative to the repository root. */
  public record Entry(String path, long size) {}

  /** The files found, and whether more exist than were returned. */
  public record Listing(List<Entry> files, boolean truncated) {}

  /** A file's text, or the reason it was left out. Exactly one of the two is set. */
  public record Content(String text, String skippedReason) {

    public static Content text(String text) {
      return new Content(text, null);
    }

    public static Content skipped(String reason) {
      return new Content(null, reason);
    }
  }

  /**
   * What one provider call may spend. `timeBudget` covers the whole call (every page of a listing,
   * or the whole download of a file), not each network read.
   */
  public record Limits(int maxFiles, int maxFileBytes, Duration timeBudget) {

    public static Limits standard() {
      return new Limits(2_000, 100 * 1024, Duration.ofSeconds(20));
    }
  }

  /** What one archive download may spend: its size in bytes, and the time for the whole call. */
  public record ArchiveLimits(long maxBytes, Duration timeBudget) {

    public static ArchiveLimits standard() {
      return new ArchiveLimits(50L * 1024 * 1024, Duration.ofSeconds(60));
    }
  }
}
