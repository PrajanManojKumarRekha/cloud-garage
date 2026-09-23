package com.garage.apigateway.config;
import java.net.InetSocketAddress;
import org.springframework.cloud.gateway.filter.ratelimit.KeyResolver;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import reactor.core.publisher.Mono;

@Configuration
public class RateLimitConfig {
    
    @Bean
  public KeyResolver clientIdentityKeyResolver() {
    return exchange ->
        exchange
            .getPrincipal()
            .map(principal -> "user:" + principal.getName())
            .switchIfEmpty(
                Mono.defer(
                    () -> {
                      InetSocketAddress remoteAddress =
                          exchange.getRequest().getRemoteAddress();

                      if (remoteAddress == null || remoteAddress.getAddress() == null) {
                        return Mono.just("ip:unknown");
                      }

                      return Mono.just(
                          "ip:" + remoteAddress.getAddress().getHostAddress());
                    }));
  }
}
