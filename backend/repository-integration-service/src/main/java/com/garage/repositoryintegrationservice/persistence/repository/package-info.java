/**
 * Data access shared by more than one feature: linked repositories and project integrations are
 * read by file reads (SCRUM-140) and written by the OAuth connect and link flow (SCRUM-139).
 */
package com.garage.repositoryintegrationservice.persistence.repository;
