package com.garage.repositoryintegrationservice.config;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Test-only endpoints: one under /internal (guarded by the secret) and one outside it (not
 * guarded), so the secret check can be tested before any real /internal controller exists.
 */
@RestController
class InternalAccessProbeController {

  @GetMapping("/internal/v1/probe")
  String internalProbe() {
    return "internal";
  }

  @GetMapping("/api/v1/probe")
  String publicProbe() {
    return "public";
  }
}
