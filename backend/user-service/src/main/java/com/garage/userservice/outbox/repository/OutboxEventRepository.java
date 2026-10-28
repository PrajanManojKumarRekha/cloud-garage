package com.garage.userservice.outbox.repository;

import com.garage.userservice.outbox.model.OutboxEvent;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface OutboxEventRepository extends JpaRepository<OutboxEvent, UUID> {

  @Query(
      value =
          """
          SELECT * FROM outbox_events
          WHERE published_at IS NULL
            AND (next_attempt_at IS NULL OR next_attempt_at <= :now)
          ORDER BY created_at, id
          LIMIT 1
          FOR UPDATE SKIP LOCKED
          """,
      nativeQuery = true)
  Optional<OutboxEvent> findNextReadyForPublishing(@Param("now") Instant now);
}
