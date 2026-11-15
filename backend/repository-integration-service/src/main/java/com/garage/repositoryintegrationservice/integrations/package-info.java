/**
 * Adapters for external repository hosts (GitHub and Bitbucket), grouped by job: {@code config}
 * (OAuth settings and the shared HTTP client), {@code providers} (one adapter per host and their
 * lookup), {@code credentials} (token storage and refresh) and {@code models}. File reads move here
 * under {@code files} in SCRUM-140.
 */
package com.garage.repositoryintegrationservice.integrations;
