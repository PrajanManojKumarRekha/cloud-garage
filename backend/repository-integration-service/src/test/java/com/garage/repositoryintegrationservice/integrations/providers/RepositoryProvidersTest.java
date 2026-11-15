package com.garage.repositoryintegrationservice.integrations.providers;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import java.util.List;
import org.junit.jupiter.api.Test;

class RepositoryProvidersTest {

  private final RepositoryProvider github = provider("github");
  private final RepositoryProvider bitbucket = provider("bitbucket");
  private final RepositoryProviders providers = new RepositoryProviders(List.of(github, bitbucket));

  @Test
  void findsProviderByName() {
    assertThat(providers.get("github")).isSameAs(github);
    assertThat(providers.get("bitbucket")).isSameAs(bitbucket);
  }

  @Test
  void ignoresCase() {
    assertThat(providers.get("GitHub")).isSameAs(github);
  }

  @Test
  void rejectsUnknownOrMissingProvider() {
    assertThatThrownBy(() -> providers.get("gitlab")).isInstanceOf(InvalidRequestException.class);
    assertThatThrownBy(() -> providers.get(null)).isInstanceOf(InvalidRequestException.class);
  }

  private static RepositoryProvider provider(String name) {
    RepositoryProvider provider = mock(RepositoryProvider.class);
    when(provider.name()).thenReturn(name);
    return provider;
  }
}
