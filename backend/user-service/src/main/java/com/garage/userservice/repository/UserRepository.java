package com.garage.userservice.repository;

import com.garage.userservice.domain.model.User;
import java.util.Optional;
import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UserRepository extends JpaRepository<User, UUID> {

  Optional<User> findByAuth0IssuerAndAuth0Sub(String auth0Issuer, String auth0Sub);
}
