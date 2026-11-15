package com.garage.repositoryintegrationservice.integrations.credentials;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.azure.core.exception.HttpResponseException;
import com.azure.core.exception.ResourceNotFoundException;
import com.azure.core.http.HttpResponse;
import com.azure.core.util.polling.SyncPoller;
import com.azure.security.keyvault.secrets.SecretClient;
import com.azure.security.keyvault.secrets.models.DeletedSecret;
import com.azure.security.keyvault.secrets.models.KeyVaultSecret;
import java.time.Instant;
import java.util.UUID;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import tools.jackson.databind.json.JsonMapper;

class KeyVaultCredentialStoreTest {

  private final SecretClient secrets = mock(SecretClient.class);
  private final CredentialStore store =
      new KeyVaultCredentialStore(secrets, JsonMapper.builder().build());
  private final UUID integrationId = UUID.randomUUID();
  private final String name = "repo-cred-" + integrationId;
  private final RepositoryCredential credential =
      new RepositoryCredential(
          "github", "access-1", "refresh-1", Instant.parse("2026-11-01T00:00:00Z"));

  @Test
  void namesEachSecretAfterItsIntegration() {
    assertThat(KeyVaultCredentialStore.secretName(integrationId)).isEqualTo(name);
  }

  @Test
  void readsBackExactlyWhatItSaved() {
    store.save(integrationId, credential);
    ArgumentCaptor<String> json = ArgumentCaptor.forClass(String.class);
    verify(secrets).setSecret(eq(name), json.capture());
    when(secrets.getSecret(name)).thenReturn(new KeyVaultSecret(name, json.getValue()));

    assertThat(store.find(integrationId)).contains(credential);
  }

  @Test
  void returnsEmptyWhenNoSecretExists() {
    when(secrets.getSecret(name)).thenThrow(new ResourceNotFoundException("missing", null));

    assertThat(store.find(integrationId)).isEmpty();
  }

  @Test
  void recoversASoftDeletedSecretThenSaves() {
    HttpResponse conflict = mock(HttpResponse.class);
    when(conflict.getStatusCode()).thenReturn(409);
    SyncPoller<KeyVaultSecret, Void> recovery = mock();
    when(secrets.setSecret(eq(name), anyString()))
        .thenThrow(new HttpResponseException("conflict", conflict))
        .thenReturn(null);
    when(secrets.beginRecoverDeletedSecret(name)).thenReturn(recovery);

    store.save(integrationId, credential);

    verify(recovery).waitForCompletion();
    verify(secrets, times(2)).setSecret(eq(name), anyString());
  }

  @Test
  void reportsOtherFailuresWithoutLeakingTheToken() {
    HttpResponse serverError = mock(HttpResponse.class);
    when(serverError.getStatusCode()).thenReturn(500);
    when(secrets.setSecret(eq(name), anyString()))
        .thenThrow(new HttpResponseException("vault error", serverError));

    assertThatThrownBy(() -> store.save(integrationId, credential))
        .isInstanceOf(CredentialStoreException.class)
        .hasMessageContaining(integrationId.toString())
        .hasMessageNotContaining("access-1")
        .hasMessageNotContaining("refresh-1");
  }

  @Test
  void reportsAnUnreachableVaultOnRead() {
    when(secrets.getSecret(name)).thenThrow(new IllegalStateException("vault unreachable"));

    assertThatThrownBy(() -> store.find(integrationId))
        .isInstanceOf(CredentialStoreException.class);
  }

  @Test
  void deletesThenPurges() {
    SyncPoller<DeletedSecret, Void> deletion = mock();
    when(secrets.beginDeleteSecret(name)).thenReturn(deletion);

    store.delete(integrationId);

    var order = inOrder(secrets, deletion);
    order.verify(secrets).beginDeleteSecret(name);
    order.verify(deletion).waitForCompletion();
    order.verify(secrets).purgeDeletedSecret(name);
  }

  @Test
  void deletingAMissingSecretIsNotAnError() {
    when(secrets.beginDeleteSecret(name)).thenThrow(new ResourceNotFoundException("missing", null));

    assertThatCode(() -> store.delete(integrationId)).doesNotThrowAnyException();
    verify(secrets, never()).purgeDeletedSecret(anyString());
  }

  @Test
  void waitsForAPurgeInProgressThenSaves() {
    HttpResponse conflict = mock(HttpResponse.class);
    when(conflict.getStatusCode()).thenReturn(409);
    when(secrets.setSecret(eq(name), anyString()))
        .thenThrow(new HttpResponseException("conflict", conflict))
        .thenReturn(null);
    when(secrets.beginRecoverDeletedSecret(name))
        .thenThrow(new ResourceNotFoundException("already purged", null));

    store.save(integrationId, credential);

    verify(secrets, times(2)).setSecret(eq(name), anyString());
  }
}
