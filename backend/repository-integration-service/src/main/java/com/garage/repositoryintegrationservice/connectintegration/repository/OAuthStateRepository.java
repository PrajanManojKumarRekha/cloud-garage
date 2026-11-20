package com.garage.repositoryintegrationservice.connectintegration.repository;

import com.garage.repositoryintegrationservice.domain.model.OAuthState;
import java.time.Instant;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;

public interface OAuthStateRepository extends JpaRepository<OAuthState, String>, OAuthStateStore {

  /** Serializes callbacks for the same state so it can only be consumed once. */
  @Override
  @Lock(jakarta.persistence.LockModeType.PESSIMISTIC_WRITE)
  Optional<OAuthState> findById(String state);

  /** Removes abandoned sign-in attempts so the table does not grow forever. */
  @Modifying
  long deleteByExpiresAtBefore(Instant cutoff);
}
