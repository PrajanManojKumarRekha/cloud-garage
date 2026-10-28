package com.garage.projectservice.connectintegration.repository;

import com.garage.projectservice.domain.model.OAuthState;
import java.time.Instant;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;

public interface OAuthStateRepository extends JpaRepository<OAuthState, String> {

  /** Removes abandoned sign-in attempts so the table does not grow forever. */
  @Modifying
  long deleteByExpiresAtBefore(Instant cutoff);
}
