package com.garage.apigateway.filter;

import com.garage.apigateway.metrics.GatewayProjectProxyMetrics;
import org.springframework.cloud.gateway.filter.GatewayFilter;
import org.springframework.cloud.gateway.filter.factory.AbstractGatewayFilterFactory;
import org.springframework.stereotype.Component;

/**
 * Route filter for {@code project-service} only (declared in {@code routes/services.yml}). Times
 * the downstream chain after {@link ResolveUserIdentityGatewayFilterFactory} and Redis rate
 * limiting; includes configured {@code Retry} attempts and Project Service HTTP I/O.
 */
@Component
public class ProjectServiceProxyGatewayFilterFactory extends AbstractGatewayFilterFactory<Object> {

  private final GatewayProjectProxyMetrics proxyMetrics;

  public ProjectServiceProxyGatewayFilterFactory(GatewayProjectProxyMetrics proxyMetrics) {
    super(Object.class);
    this.proxyMetrics = proxyMetrics;
  }

  @Override
  public GatewayFilter apply(Object config) {
    return (exchange, chain) -> proxyMetrics.recordProjectProxy(chain.filter(exchange));
  }
}
