package com.garage.repositoryintegrationservice.config;

import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

/**
 * Protects every /internal path with the shared secret. It registers its own properties so it also
 * works in Web MVC test slices, where @ConfigurationPropertiesScan is not applied.
 */
@Configuration
@EnableConfigurationProperties(InternalAccessProperties.class)
public class InternalAccessConfig implements WebMvcConfigurer {

  private final InternalAccessProperties properties;

  public InternalAccessConfig(InternalAccessProperties properties) {
    this.properties = properties;
  }

  @Override
  public void addInterceptors(InterceptorRegistry registry) {
    registry
        .addInterceptor(new InternalAccessInterceptor(properties))
        .addPathPatterns("/internal/**");
  }
}
