package com.garage.repositoryintegrationservice.config;

import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.ApiVersionConfigurer;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

@Configuration
public class ApiVersioningConfig implements WebMvcConfigurer {

  private static final String API_PATH_PREFIX = "/api/";

  @Override
  public void configureApiVersioning(ApiVersionConfigurer configurer) {
    configurer
        .usePathSegment(
            1,
            requestPath -> requestPath.pathWithinApplication().value().startsWith(API_PATH_PREFIX))
        .setVersionRequired(false)
        .addSupportedVersions("1");
  }
}
