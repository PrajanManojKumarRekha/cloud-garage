package com.garage.userservice.repository;

import com.garage.userservice.domain.model.User;
import jakarta.persistence.LockModeType;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

public interface UserRepository extends JpaRepository<User, UUID> {

  Optional<User> findByAuth0IssuerAndAuth0Sub(String auth0Issuer, String auth0Sub);

  @Lock(LockModeType.PESSIMISTIC_WRITE)
  @Query(
      """
      select user from User user
      where user.auth0Issuer = :issuer and user.auth0Sub = :subject
      """)
  Optional<User> findByAuth0IssuerAndAuth0SubForUpdate(
      @Param("issuer") String auth0Issuer, @Param("subject") String auth0Sub);
}
