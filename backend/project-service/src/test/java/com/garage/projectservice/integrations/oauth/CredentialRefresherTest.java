package com.garage.projectservice.integrations.oauth;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.garage.projectservice.integrations.credentials.CredentialStore;
import com.garage.projectservice.integrations.credentials.RepositoryCredential;
import com.garage.projectservice.shared.exceptions.IntegrationNotFoundException;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneOffset;
import java.util.Optional;
import java.util.UUID;
import org.junit.jupiter.api.Test;

class CredentialRefresherTest {

  private static final Instant NOW = Instant.parse("2026-10-28T12:00:00Z");

  private final UUID integrationId = UUID.randomUUID();
  private final CredentialStore store = mock(CredentialStore.class);
  private final RepositoryProvider provider = mock(RepositoryProvider.class);
  private final CredentialRefresher refresher =
      new CredentialRefresher(store, Clock.fixed(NOW, ZoneOffset.UTC));

  @Test
  void returnsTokenThatNeverExpiresUnchanged() {
    RepositoryCredential github = new RepositoryCredential("github", "a", null, null);
    when(store.find(integrationId)).thenReturn(Optional.of(github));

    assertThat(refresher.freshCredential(integrationId, provider)).isSameAs(github);
    verify(provider, never()).refresh(any());
  }

  @Test
  void returnsTokenThatIsStillValid() {
    RepositoryCredential valid =
        new RepositoryCredential("bitbucket", "a", "r", NOW.plusSeconds(3600));
    when(store.find(integrationId)).thenReturn(Optional.of(valid));

    assertThat(refresher.freshCredential(integrationId, provider)).isSameAs(valid);
    verify(provider, never()).refresh(any());
  }

  @Test
  void refreshesAndSavesTokenAboutToExpire() {
    RepositoryCredential expiring =
        new RepositoryCredential("bitbucket", "old", "r", NOW.plusSeconds(30));
    RepositoryCredential renewed =
        new RepositoryCredential("bitbucket", "new", "r", NOW.plusSeconds(7200));
    when(store.find(integrationId)).thenReturn(Optional.of(expiring));
    when(provider.refresh(expiring)).thenReturn(renewed);

    assertThat(refresher.freshCredential(integrationId, provider)).isSameAs(renewed);
    verify(store).save(integrationId, renewed);
  }

  @Test
  void failsWhenNoCredentialIsStored() {
    when(store.find(integrationId)).thenReturn(Optional.empty());

    assertThatThrownBy(() -> refresher.freshCredential(integrationId, provider))
        .isInstanceOf(IntegrationNotFoundException.class);
  }
}
