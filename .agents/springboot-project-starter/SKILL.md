---
name: springboot-project-starter
description: >
  Scaffold a production-ready Spring Boot 3.3+ application with Java 21+, Spring
  Data JPA, Spring Security, Flyway migrations, and comprehensive testing.
category: backend-java
agent-type: coding
compatibility: Java 21+, Maven 3.9+ or Gradle 8.5+, Docker, IDE with Lombok annotation processing enabled
---

# Spring Boot Project Starter

> Scaffold a production-ready Spring Boot 3.3+ application with Java 21+, Spring Data JPA, Spring Security, Flyway migrations, and comprehensive testing.

## Prerequisites
- Java 21+ (Eclipse Temurin or Amazon Corretto recommended)
- Maven 3.9+ or Gradle 8.5+
- Docker (for Testcontainers and local database)
- IDE with Lombok annotation processing enabled (if using Lombok)

## Scaffold Command
```bash
# Via Spring Initializr CLI (curl)
curl -s https://start.spring.io/starter.zip \
  -d type=maven-project \
  -d language=java \
  -d bootVersion=4+ \
  -d javaVersion=21 \
  -d groupId=com.example \
  -d artifactId=myapp \
  -d name=myapp \
  -d packageName=com.example.myapp \
  -d dependencies=web,data-jpa,security,validation,flyway,postgresql,testcontainers,lombok \
  -o myapp.zip && unzip myapp.zip -d myapp

# Via Spring Boot CLI (if installed)
spring init --boot-version=3.3.5 --java-version=21 \
  --dependencies=web,data-jpa,security,validation,flyway,postgresql,testcontainers,lombok \
  --groupId=com.example --artifactId=myapp --name=myapp myapp.zip
```

## Project Structure
```
src/main/java/com/example/myapp/
├── MyappApplication.java
│
├── api/
│   └── controllers/
│       └── UserController.java
│
├── create-user/
│   ├── service/
│   ├── repository/
│   ├── model/
│   ├── dto/
│   └── mapper/
│
├── get-user/
│   ├── service/
│   ├── repository/
│   ├── dto/
│   └── mapper/
│
├── update-user/
│   └── ...
│
├── integrations/
├── shared/
│   └── exceptions/
└── config/
```

## Key Conventions
- Use Java records for DTOs (`UserRequest`, `UserResponse`).
- Entity classes are mutable POJOs annotated with `@Entity`. Never expose entities directly in controllers.
- MapStruct interfaces handle entity-to-DTO conversion. Annotate with `@Mapper(componentModel = "spring")`.
- Use constructor injection everywhere. No `@Autowired` on fields.
- Validate request bodies with Bean Validation annotations (`@Valid`, `@NotBlank`, `@Size`, etc.).
- Flyway migration files follow strict naming: `V{version}__{description}.sql`.
- Profiles: `dev` for local development (H2 or Docker Postgres), `prod` for production.
- Controllers return `ResponseEntity<T>` for explicit HTTP status control.
- Features/use cases own their service, repository, DTOs, models, and mapping logic. Feature services contain business logic and orchestration. Controllers call feature services and never repositories directly.
- Test slices: `@WebMvcTest` for controllers, `@DataJpaTest` for repositories, `@SpringBootTest` for integration.
- Do not create large domain-wide services such as UserService containing unrelated use cases.

## Essential Patterns

### Shared Domain Model

Shared persisted entities live outside individual features so they are not duplicated.

```java
package com.example.myapp.user.model;

import jakarta.persistence.*;
import java.time.Instant;

@Entity
@Table(name = "users")
public class User {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true)
    private String email;

    @Column(nullable = false)
    private String name;

    @Column(nullable = false, updatable = false)
    private Instant createdAt;

    protected User() {}

    public User(String email, String name) {
        this.email = email;
        this.name = name;
    }

    @PrePersist
    void onCreate() {
        createdAt = Instant.now();
    }

    public Long getId() { return id; }
    public String getEmail() { return email; }
    public String getName() { return name; }
    public Instant getCreatedAt() { return createdAt; }

    public void update(String name, String email) {
        this.name = name;
        this.email = email;
    }
}
```

---

### Feature Structure

Each use case owns its service, repository, DTOs, and mapper.

```text
create-user/
├── service/
├── repository/
├── dto/
└── mapper/

get-user/
├── service/
├── repository/
├── dto/
└── mapper/

update-user/
└── ...
```

---

### Create User DTOs

```java
package com.example.myapp.createuser.dto;

import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;

public record CreateUserRequest(
    @NotBlank String name,
    @NotBlank @Email String email
) {}
```

```java
package com.example.myapp.createuser.dto;

import java.time.Instant;

public record CreateUserResponse(
    Long id,
    String name,
    String email,
    Instant createdAt
) {}
```

---

### Feature Mapper

```java
package com.example.myapp.createuser.mapper;

import com.example.myapp.createuser.dto.*;
import com.example.myapp.user.model.User;
import org.mapstruct.Mapper;

@Mapper(componentModel = "spring")
public interface CreateUserMapper {
    User toEntity(CreateUserRequest request);
    CreateUserResponse toResponse(User user);
}
```

---

### Feature Repository

```java
package com.example.myapp.createuser.repository;

import com.example.myapp.user.model.User;
import org.springframework.data.jpa.repository.JpaRepository;

public interface CreateUserRepository extends JpaRepository<User, Long> {
    boolean existsByEmail(String email);
}
```

---

### Feature Service

```java
package com.example.myapp.createuser.service;

import com.example.myapp.createuser.dto.*;
import com.example.myapp.createuser.mapper.CreateUserMapper;
import com.example.myapp.createuser.repository.CreateUserRepository;
import com.example.myapp.user.model.User;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
public class CreateUserService {

    private final CreateUserRepository userRepository;
    private final CreateUserMapper userMapper;

    @Transactional
    public CreateUserResponse create(CreateUserRequest request) {
        User user = userMapper.toEntity(request);
        return userMapper.toResponse(userRepository.save(user));
    }
}
```

Other use cases follow the same pattern:

```text
GetUserService
ListUsersService
UpdateUserService
DeleteUserService
```

Do not combine unrelated use cases into one large `UserService`.

---

### REST Controller

Controllers stay resource-based and delegate each endpoint to the corresponding feature service.

```java
package com.example.myapp.api.controllers;

import com.example.myapp.createuser.dto.*;
import com.example.myapp.createuser.service.CreateUserService;
import com.example.myapp.deleteuser.service.DeleteUserService;
import com.example.myapp.getuser.dto.GetUserResponse;
import com.example.myapp.getuser.service.GetUserService;
import com.example.myapp.listusers.dto.ListUserResponse;
import com.example.myapp.listusers.service.ListUsersService;
import com.example.myapp.updateuser.dto.*;
import com.example.myapp.updateuser.service.UpdateUserService;

import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/v1/users")
@RequiredArgsConstructor
public class UserController {

    private final CreateUserService createUserService;
    private final GetUserService getUserService;
    private final ListUsersService listUsersService;
    private final UpdateUserService updateUserService;
    private final DeleteUserService deleteUserService;

    @GetMapping
    public ResponseEntity<List<ListUserResponse>> findAll() {
        return ResponseEntity.ok(listUsersService.findAll());
    }

    @GetMapping("/{id}")
    public ResponseEntity<GetUserResponse> findById(@PathVariable Long id) {
        return ResponseEntity.ok(getUserService.findById(id));
    }

    @PostMapping
    public ResponseEntity<CreateUserResponse> create(
            @Valid @RequestBody CreateUserRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED)
            .body(createUserService.create(request));
    }

    @PutMapping("/{id}")
    public ResponseEntity<UpdateUserResponse> update(
            @PathVariable Long id,
            @Valid @RequestBody UpdateUserRequest request) {
        return ResponseEntity.ok(updateUserService.update(id, request));
    }

    @DeleteMapping("/{id}")
    public ResponseEntity<Void> delete(@PathVariable Long id) {
        deleteUserService.delete(id);
        return ResponseEntity.noContent().build();
    }
}
```

---

### Global Exception Handler

Cross-cutting infrastructure remains shared at the application level.

```java
package com.example.myapp.shared.exceptions;

import org.springframework.http.*;
import org.springframework.web.bind.annotation.*;

@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(ResourceNotFoundException.class)
    public ProblemDetail handleNotFound(ResourceNotFoundException ex) {
        return ProblemDetail.forStatusAndDetail(
            HttpStatus.NOT_FOUND,
            ex.getMessage()
        );
    }
}
```

---

### Feature Service Test

Tests follow the same feature structure.

```java
package com.example.myapp.createuser.service;

import com.example.myapp.createuser.dto.*;
import com.example.myapp.createuser.mapper.CreateUserMapper;
import com.example.myapp.createuser.repository.CreateUserRepository;
import com.example.myapp.user.model.User;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.*;

import java.time.Instant;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

@ExtendWith(org.mockito.junit.jupiter.MockitoExtension.class)
class CreateUserServiceTest {

    @Mock CreateUserRepository userRepository;
    @Mock CreateUserMapper userMapper;
    @InjectMocks CreateUserService createUserService;

    @Test
    void create_validRequest_savesAndReturnsUser() {
        CreateUserRequest request =
            new CreateUserRequest("Bob", "bob@example.com");

        User user = new User("bob@example.com", "Bob");

        CreateUserResponse response =
            new CreateUserResponse(
                1L,
                "Bob",
                "bob@example.com",
                Instant.now()
            );

        when(userMapper.toEntity(request)).thenReturn(user);
        when(userRepository.save(user)).thenReturn(user);
        when(userMapper.toResponse(user)).thenReturn(response);

        CreateUserResponse result =
            createUserService.create(request);

        assertThat(result.email()).isEqualTo("bob@example.com");
        verify(userRepository).save(user);
    }
}
```

---

### Run a Specific Feature Test

```bash
./mvnw test -Dtest=CreateUserServiceTest
```

Spring Security, Flyway, configuration files, Docker/build commands, observability, and other application-wide infrastructure remain shared and do not need to be moved into feature folders.
