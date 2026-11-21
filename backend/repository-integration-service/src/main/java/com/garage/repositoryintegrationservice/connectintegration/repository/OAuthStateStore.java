package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import java.time.Instant;
import java.util.Optional;

public interface OAuthStateStore {

  OAuthState save(OAuthState state);

  Optional<OAuthState> findById(String state);

  void delete(OAuthState state);

  long deleteByExpiresAtBefore(Instant cutoff);
}
