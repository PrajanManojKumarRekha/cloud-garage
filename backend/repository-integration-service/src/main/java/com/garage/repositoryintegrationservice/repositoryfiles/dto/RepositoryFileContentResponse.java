package com.garage.repositoryintegrationservice.repositoryfiles.dto;

import java.util.List;

/** Text of the files that could be read, and why each of the others was left out. */
public record RepositoryFileContentResponse(List<FileContent> files, List<SkippedFile> skipped) {

  public record FileContent(String path, String content) {}

  public record SkippedFile(String path, String reason) {}
}
