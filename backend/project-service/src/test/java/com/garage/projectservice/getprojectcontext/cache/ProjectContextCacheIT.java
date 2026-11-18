package com.garage.projectservice.getprojectcontext.cache;

import static org.assertj.core.api.Assertions.assertThat;
import static org.awaitility.Awaitility.await;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.atLeastOnce;
import static org.mockito.Mockito.clearInvocations;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

import com.garage.projectservice.api.dto.ProjectContextResponse;
import com.garage.projectservice.api.dto.ProjectResponse;
import com.garage.projectservice.createcomponent.repository.ProjectComponentCrudRepository;
import com.garage.projectservice.createproject.repository.CreateProjectRepository;
import com.garage.projectservice.domain.model.ArchitectureType;
import com.garage.projectservice.domain.model.Project;
import com.garage.projectservice.domain.model.ProjectComponent;
import com.garage.projectservice.support.RedisCacheTestContainers;
import io.micrometer.core.instrument.FunctionCounter;
import io.micrometer.core.instrument.MeterRegistry;
import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.resttestclient.autoconfigure.AutoConfigureRestTestClient;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.cache.Cache;
import org.springframework.cache.CacheManager;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import org.springframework.test.web.servlet.client.RestTestClient;
import org.springframework.transaction.PlatformTransactionManager;

@SpringBootTest(
    webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
    properties = "garage.project-context-cache.ttl=2s")
@AutoConfigureRestTestClient
class ProjectContextCacheIT extends RedisCacheTestContainers {

  private static final UUID OWNER_ID = UUID.fromString("11111111-1111-1111-1111-111111111111");
  private static final UUID OTHER_USER_ID = UUID.fromString("22222222-2222-2222-2222-222222222222");

  @Autowired private RestTestClient restClient;
  @Autowired private CreateProjectRepository projectRepository;
  @Autowired private ProjectComponentCrudRepository componentRepository;
  @Autowired private JdbcTemplate jdbcTemplate;
  @Autowired private StringRedisTemplate redis;
  @Autowired private CacheManager cacheManager;
  @Autowired private MeterRegistry meterRegistry;

  @MockitoSpyBean private PlatformTransactionManager transactionManager;

  @BeforeEach
  void cleanState() {
    jdbcTemplate.execute("truncate table projects cascade");
    redis.execute(
        connection -> {
          connection.serverCommands().flushAll();
          return null;
        },
        true);
  }

  @Test
  void firstReadMissesThenHitServesIdenticalContext() {
    Project project = persistProjectWithComponent();
    double hitsBefore = cacheGets("hit");
    double missesBefore = cacheGets("miss");

    ProjectContextResponse uncached = getContext(project.getProjectId(), OWNER_ID);
    assertThat(redis.hasKey(cacheKey(project))).isTrue();
    ProjectContextResponse cached = getContext(project.getProjectId(), OWNER_ID);

    assertThat(cached).isEqualTo(uncached);
    assertThat(cached.components()).singleElement().extracting("name").isEqualTo("Garage API");
    assertThat(cacheGets("miss") - missesBefore).isEqualTo(1);
    assertThat(cacheGets("hit") - hitsBefore).isEqualTo(1);
  }

  @Test
  void cachedJsonMatchesTheHttpResponseBody() {
    Project project = persistProjectWithComponent();

    String uncachedBody = getContextBody(project.getProjectId());
    String cachedBody = getContextBody(project.getProjectId());

    assertThat(cachedBody).isEqualTo(uncachedBody);
    assertThat(redis.opsForValue().get(cacheKey(project))).isEqualTo(uncachedBody);
  }

  @Test
  void entriesExpireAfterConfiguredTtl() {
    Project project = persistProjectWithComponent();
    getContext(project.getProjectId(), OWNER_ID);

    Long ttlMillis = redis.getExpire(cacheKey(project), TimeUnit.MILLISECONDS);
    assertThat(ttlMillis).isPositive().isLessThanOrEqualTo(2_000L);

    await()
        .atMost(Duration.ofSeconds(5))
        .until(() -> !Boolean.TRUE.equals(redis.hasKey(cacheKey(project))));
    double missesBefore = cacheGets("miss");
    getContext(project.getProjectId(), OWNER_ID);
    assertThat(cacheGets("miss") - missesBefore).isEqualTo(1);
  }

  @Test
  void cacheHitStillRequiresOwnership() {
    Project project = persistProjectWithComponent();
    getContext(project.getProjectId(), OWNER_ID);
    assertThat(redis.hasKey(cacheKey(project))).isTrue();

    assertNotFound(project.getProjectId(), OTHER_USER_ID);
  }

  @Test
  void deletedProjectIsHiddenEvenWhenAnEntryIsStillCached() {
    Project project = persistProjectWithComponent();
    getContext(project.getProjectId(), OWNER_ID);
    jdbcTemplate.update(
        "update projects set deleted_at = now() where project_id = ?", project.getProjectId());
    assertThat(redis.hasKey(cacheKey(project))).isTrue();

    assertNotFound(project.getProjectId(), OWNER_ID);
  }

  @Test
  void databaseTransactionBeginsOnlyOnCacheMiss() {
    Project project = persistProjectWithComponent();
    clearInvocations(transactionManager);

    getContext(project.getProjectId(), OWNER_ID);
    verify(transactionManager, atLeastOnce()).getTransaction(any());

    clearInvocations(transactionManager);
    getContext(project.getProjectId(), OWNER_ID);
    verify(transactionManager, never()).getTransaction(any());
  }

  @Test
  void concurrentMissesForTheSameProjectShareOneLoad() throws Exception {
    Cache cache = cacheManager.getCache(ProjectContextCache.NAME);
    UUID key = UUID.randomUUID();
    AtomicInteger loads = new AtomicInteger();
    CountDownLatch start = new CountDownLatch(1);
    int callers = 8;
    ExecutorService executor = Executors.newFixedThreadPool(callers);
    try {
      List<Future<ProjectContextResponse>> results = new ArrayList<>();
      for (int i = 0; i < callers; i++) {
        results.add(
            executor.submit(
                () -> {
                  start.await();
                  return cache.get(
                      key,
                      () -> {
                        loads.incrementAndGet();
                        Thread.sleep(300);
                        return emptyContext(key);
                      });
                }));
      }
      start.countDown();
      for (Future<ProjectContextResponse> result : results) {
        assertThat(result.get(5, TimeUnit.SECONDS)).isEqualTo(emptyContext(key));
      }
    } finally {
      executor.shutdownNow();
    }
    assertThat(loads).hasValue(1);
  }

  @Test
  void concurrentRequestsForTheSameProjectReturnIdenticalContext() throws Exception {
    Project project = persistProjectWithComponent();
    ExecutorService executor = Executors.newFixedThreadPool(6);
    try {
      List<Future<ProjectContextResponse>> results = new ArrayList<>();
      for (int i = 0; i < 6; i++) {
        results.add(executor.submit(() -> getContext(project.getProjectId(), OWNER_ID)));
      }
      ProjectContextResponse first = results.getFirst().get(10, TimeUnit.SECONDS);
      for (Future<ProjectContextResponse> result : results) {
        assertThat(result.get(10, TimeUnit.SECONDS)).isEqualTo(first);
      }
    } finally {
      executor.shutdownNow();
    }
  }

  private Project persistProjectWithComponent() {
    Project project =
        projectRepository.saveAndFlush(
            new Project(OWNER_ID, "Garage", "Description", ArchitectureType.MICROSERVICES));
    componentRepository.saveAndFlush(
        new ProjectComponent(
            project.getProjectId(),
            null,
            "Garage API",
            "Project API",
            "service",
            "Java",
            "services/api"));
    return project;
  }

  private ProjectContextResponse getContext(UUID projectId, UUID userId) {
    return restClient
        .get()
        .uri("/api/v1/projects/{projectId}/context", projectId)
        .header("X-User-Id", userId.toString())
        .exchange()
        .expectStatus()
        .isOk()
        .expectBody(ProjectContextResponse.class)
        .returnResult()
        .getResponseBody();
  }

  private String getContextBody(UUID projectId) {
    return restClient
        .get()
        .uri("/api/v1/projects/{projectId}/context", projectId)
        .header("X-User-Id", OWNER_ID.toString())
        .exchange()
        .expectStatus()
        .isOk()
        .expectBody(String.class)
        .returnResult()
        .getResponseBody();
  }

  private void assertNotFound(UUID projectId, UUID userId) {
    restClient
        .get()
        .uri("/api/v1/projects/{projectId}/context", projectId)
        .header("X-User-Id", userId.toString())
        .exchange()
        .expectStatus()
        .isNotFound();
  }

  private double cacheGets(String result) {
    FunctionCounter counter =
        meterRegistry
            .find("cache.gets")
            .tags("cache", ProjectContextCache.NAME, "result", result)
            .functionCounter();
    assertThat(counter).as("cache.gets{result=%s}", result).isNotNull();
    return counter.count();
  }

  private static String cacheKey(Project project) {
    return ProjectContextCache.NAME + "::" + project.getProjectId();
  }

  private static ProjectContextResponse emptyContext(UUID projectId) {
    return new ProjectContextResponse(
        new ProjectResponse(projectId, "Garage", "Description", "monolith"),
        List.of(),
        List.of(),
        List.of(),
        List.of());
  }
}
