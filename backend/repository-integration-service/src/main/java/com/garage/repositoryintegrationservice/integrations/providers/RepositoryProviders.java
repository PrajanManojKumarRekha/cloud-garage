package com.garage.repositoryintegrationservice.integrations.providers;

import com.garage.repositoryintegrationservice.shared.exceptions.InvalidRequestException;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;
import org.springframework.stereotype.Component;

/** Looks up a provider implementation by name. */
@Component
public class RepositoryProviders {

  private final Map<String, RepositoryProvider> byName;

  public RepositoryProviders(List<RepositoryProvider> providers) {
    this.byName =
        providers.stream()
            .collect(Collectors.toUnmodifiableMap(RepositoryProvider::name, Function.identity()));
  }

  public RepositoryProvider get(String name) {
    RepositoryProvider provider = byName.get(name == null ? "" : name.toLowerCase(Locale.ROOT));
    if (provider == null) {
      throw new InvalidRequestException("Unsupported repository provider");
    }
    return provider;
  }
}
