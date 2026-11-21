package com.garage.repositoryintegrationservice.integrations.files;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import com.garage.repositoryintegrationservice.shared.exceptions.ProviderCommunicationException;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InterruptedIOException;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import org.junit.jupiter.api.Test;

class ProviderFilesTest {

  private static final RemoteFiles.Limits LIMITS =
      new RemoteFiles.Limits(10, 100, Duration.ofSeconds(5));

  private static final RemoteFiles.Limits SHORT =
      new RemoteFiles.Limits(10, 100, Duration.ofMillis(100));

  // Well past SHORT's 100 ms budget, well short of the stalls below.
  private static final Duration GAVE_UP_IN_TIME = Duration.ofMillis(1_000);

  /** A body that answers `data` at once, then waits `stall` before every later read. */
  private static InputStream stallingAfter(byte[] data, Duration stall) {
    return new InputStream() {
      private final InputStream rest = new ByteArrayInputStream(data);

      @Override
      public int read() throws IOException {
        byte[] one = new byte[1];
        return read(one, 0, 1) == -1 ? -1 : one[0] & 0xFF;
      }

      @Override
      public int read(byte[] buffer, int offset, int length) throws IOException {
        if (rest.available() == 0) {
          try {
            Thread.sleep(stall);
          } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            throw new InterruptedIOException();
          }
        }
        return rest.read(buffer, offset, length);
      }
    };
  }

  private static void assertGivesUpInTime(ThrowingRead read) {
    long start = System.nanoTime();
    assertThatThrownBy(read::run).isInstanceOf(ProviderCommunicationException.class);
    assertThat(Duration.ofNanos(System.nanoTime() - start)).isLessThan(GAVE_UP_IN_TIME);
  }

  @FunctionalInterface
  private interface ThrowingRead {
    void run() throws IOException;
  }

  private static RemoteFiles.Content read(byte[] data, long declaredLength) throws IOException {
    return ProviderFiles.readText(
        new ByteArrayInputStream(data), declaredLength, LIMITS, ProviderFiles.deadline(LIMITS));
  }

  @Test
  void readsOwnerAndNameFromTheStoredUrl() {
    assertThat(ProviderFiles.coordinates("https://github.com/team-jawa/garage"))
        .isEqualTo(new ProviderFiles.Coordinates("team-jawa", "garage"));
    assertThat(ProviderFiles.coordinates("https://bitbucket.org/ws/app.git/"))
        .isEqualTo(new ProviderFiles.Coordinates("ws", "app"));
  }

  @Test
  void rejectsAddressesThatAreNotOwnerAndName() {
    for (String url :
        new String[] {
          "https://github.com/only-one",
          "https://github.com/a/b/c",
          "https://github.com/a/..",
          "https://github.com/a/b%2Fc",
          "https://github.com/a/b c",
          "",
          ":::"
        }) {
      assertThatThrownBy(() -> ProviderFiles.coordinates(url))
          .as(url)
          .isInstanceOf(InvalidRequestException.class);
    }
  }

  @Test
  void acceptsOrdinaryPaths() {
    assertThat(ProviderFiles.pathSegments("src/main/App.java"))
        .containsExactly("src", "main", "App.java");
  }

  @Test
  void rejectsUnsafePaths() {
    for (String path :
        new String[] {
          "", "  ", "/etc/passwd", "a/../b", "..", "a//b", "a/", "a\\b", "a\u0000b", "x".repeat(301)
        }) {
      assertThatThrownBy(() -> ProviderFiles.pathSegments(path))
          .as(path)
          .isInstanceOf(InvalidRequestException.class);
    }
  }

  @Test
  void readsTextFiles() throws IOException {
    assertThat(read("héllo\n".getBytes(StandardCharsets.UTF_8), -1).text()).isEqualTo("héllo\n");
  }

  @Test
  void skipsFilesThatDeclareThemselvesTooLarge() throws IOException {
    assertThat(read(new byte[1], 101).skippedReason()).isEqualTo(RemoteFiles.TOO_LARGE);
  }

  @Test
  void stopsReadingOnceTheFileIsOverTheLimit() throws IOException {
    assertThat(read(new byte[101], -1).skippedReason()).isEqualTo(RemoteFiles.TOO_LARGE);
    assertThat(read(new byte[100], -1).skippedReason()).isEqualTo(RemoteFiles.BINARY);
  }

  @Test
  void skipsBinaryAndNonUtf8Files() throws IOException {
    assertThat(read(new byte[] {'a', 0, 'b'}, -1).skippedReason()).isEqualTo(RemoteFiles.BINARY);
    assertThat(read(new byte[] {(byte) 0xC3, (byte) 0x28}, -1).skippedReason())
        .isEqualTo(RemoteFiles.BINARY);
  }

  @Test
  void readsAWholeBodyWithinTheLimits() throws IOException {
    byte[] data = "abc".getBytes(StandardCharsets.UTF_8);
    assertThat(
            ProviderFiles.readAll(
                new ByteArrayInputStream(data), 3, ProviderFiles.deadline(LIMITS)))
        .isEqualTo(data);
  }

  @Test
  void failsAWholeBodyThatIsTooLargeOrTooSlow() {
    assertThatThrownBy(
            () ->
                ProviderFiles.readAll(
                    new ByteArrayInputStream(new byte[4]), 3, ProviderFiles.deadline(LIMITS)))
        .isInstanceOf(ProviderCommunicationException.class);
    assertThatThrownBy(
            () ->
                ProviderFiles.readAll(
                    new ByteArrayInputStream(new byte[1]),
                    3,
                    ProviderFiles.deadline(LIMITS) - Duration.ofSeconds(10).toNanos()))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void failsWhenTheTimeBudgetRunsOutMidDownload() {
    RemoteFiles.Limits instant = new RemoteFiles.Limits(10, 100, Duration.ZERO);
    InputStream slow = new ByteArrayInputStream("abc".getBytes(StandardCharsets.UTF_8));
    assertThatThrownBy(
            () -> ProviderFiles.readText(slow, -1, instant, ProviderFiles.deadline(instant) - 1))
        .isInstanceOf(ProviderCommunicationException.class);
  }

  @Test
  void readTextStopsWaitingForAStalledRead() {
    InputStream stalled = stallingAfter(new byte[0], Duration.ofSeconds(5));
    assertGivesUpInTime(
        () -> ProviderFiles.readText(stalled, -1, SHORT, ProviderFiles.deadline(SHORT)));
  }

  @Test
  void readTextFailsWhenTheEndOfTheFileArrivesLate() {
    // Data at once, then the end of the stream only after 1.5 s, against a 100 ms budget.
    InputStream endsLate =
        stallingAfter("abc".getBytes(StandardCharsets.UTF_8), Duration.ofMillis(1_500));
    assertGivesUpInTime(
        () -> ProviderFiles.readText(endsLate, -1, SHORT, ProviderFiles.deadline(SHORT)));
  }

  @Test
  void readAllStopsWaitingForAStalledRead() {
    InputStream stalled = stallingAfter(new byte[0], Duration.ofSeconds(5));
    assertGivesUpInTime(() -> ProviderFiles.readAll(stalled, 100, ProviderFiles.deadline(SHORT)));
  }

  @Test
  void readAllFailsWhenTheEndOfTheBodyArrivesLate() {
    InputStream endsLate =
        stallingAfter("abc".getBytes(StandardCharsets.UTF_8), Duration.ofMillis(1_500));
    assertGivesUpInTime(() -> ProviderFiles.readAll(endsLate, 100, ProviderFiles.deadline(SHORT)));
  }

  @Test
  void passesOnAReadErrorFromTheBody() {
    InputStream broken =
        new InputStream() {
          @Override
          public int read() throws IOException {
            throw new IOException("connection reset");
          }
        };
    assertThatThrownBy(() -> ProviderFiles.readAll(broken, 100, ProviderFiles.deadline(LIMITS)))
        .isInstanceOf(IOException.class)
        .hasMessage("connection reset");
  }
}
