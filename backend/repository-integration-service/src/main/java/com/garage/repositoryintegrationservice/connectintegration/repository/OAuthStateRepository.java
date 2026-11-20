package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import java.time.Instant;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;

public interface OAuthStateRepository extends JpaRepository<OAuthState, String>, OAuthStateStore {

  /** Removes abandoned sign-in attempts so the table does not grow forever. */
  @Modifying
  long deleteByExpiresAtBefore(Instant cutoff);
}
