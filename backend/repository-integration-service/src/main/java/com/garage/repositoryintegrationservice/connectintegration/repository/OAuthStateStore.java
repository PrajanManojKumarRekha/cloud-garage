package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import java.time.Instant;

public interface OAuthStateStore {

  OAuthState save(OAuthState state);

  long deleteByExpiresAtBefore(Instant cutoff);
}
