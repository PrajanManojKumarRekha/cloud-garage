package com.garage.userservice.accountdeletion.repository;

import com.garage.userservice.accountdeletion.model.AccountDeletionJob;
import com.garage.userservice.accountdeletion.model.AccountDeletionJobStatus;
import java.util.Collection;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AccountDeletionJobRepository extends JpaRepository<AccountDeletionJob, UUID> {

  Optional<AccountDeletionJob> findFirstByUserIdAndStatusInOrderByRequestedAtDesc(
      UUID userId, Collection<AccountDeletionJobStatus> statuses);

}
