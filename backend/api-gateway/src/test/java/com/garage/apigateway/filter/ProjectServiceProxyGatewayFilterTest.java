package com.garage.apigateway.filter;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.get;
import static com.github.tomakehurst.wiremock.client.WireMock.urlPathEqualTo;
import static org.assertj.core.api.Assertions.assertThat;

import com.garage.apigateway.metrics.GatewayProjectProxyMetrics;
import com.garage.apigateway.support.AbstractGatewayTest;
import io.micrometer.core.instrument.MeterRegistry;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;

class ProjectServiceProxyGatewayFilterTest extends AbstractGatewayTest {

  @Autowired private MeterRegistry meterRegistry;

  @Test
  void projectRouteRecordsSuccessOutcome() {
    BACKEND.stubFor(
        get(urlPathEqualTo("/api/v1/projects"))
            .willReturn(aResponse().withStatus(200).withFixedDelay(30)));

    long successesBefore = successCount();

    client.get().uri("/api/v1/projects").exchange().expectStatus().isOk();

    assertThat(successCount() - successesBefore).isEqualTo(1);
  }

  private long successCount() {
    var timer =
        meterRegistry
            .find(GatewayProjectProxyMetrics.PROJECT_PROXY)
            .tag("outcome", "success")
            .timer();
    return timer == null ? 0L : timer.count();
  }
}
