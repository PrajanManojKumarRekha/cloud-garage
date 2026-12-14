/**
 * Secure storage and token parsing for repository access credentials. Never exposed over HTTP.
 *
 * <p>{@code garage.credentials.store} picks the store: {@code in-memory} (dev-local and tests) or
 * {@code key-vault} (dev-cloud and prod). With no setting there is no store and the service does
 * not start.
 */
package com.garage.repositoryintegrationservice.integrations.credentials;
