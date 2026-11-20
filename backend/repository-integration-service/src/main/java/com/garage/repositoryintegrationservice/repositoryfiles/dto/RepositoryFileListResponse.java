package com.garage.repositoryintegrationservice.repositoryfiles.dto;

import java.util.List;

/** The files on a repository's default branch: paths and sizes only, never contents. */
public record RepositoryFileListResponse(String ref, boolean truncated, List<FileEntry> files) {

  public record FileEntry(String path, long size) {}
}
