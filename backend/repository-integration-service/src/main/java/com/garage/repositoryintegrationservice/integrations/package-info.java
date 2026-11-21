/**
 * Adapters for external repository hosts (GitHub and Bitbucket), grouped by job: {@code config}
 * (OAuth settings and the shared HTTP client), {@code providers} (one adapter per host and their
 * lookup), {@code credentials} (token storage and refresh), {@code files} (listing and reading
 * repository files), {@code projects} (ownership checks against Project Service) and {@code
 * models}.
 */
package com.garage.repositoryintegrationservice.integrations;
