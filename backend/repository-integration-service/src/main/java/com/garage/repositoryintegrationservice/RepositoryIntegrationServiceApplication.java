package com.garage.repositoryintegrationservice;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

@SpringBootApplication
@ConfigurationPropertiesScan
public class RepositoryIntegrationServiceApplication {

  public static void main(String[] args) {
    SpringApplication.run(RepositoryIntegrationServiceApplication.class, args);
  }
}
