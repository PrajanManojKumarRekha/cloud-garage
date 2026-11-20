package com.garage.repositoryintegrationservice.api.dto;

import java.net.URI;

public record AuthorizationUrlResponse(String authorizationUrl) {

  public static AuthorizationUrlResponse from(URI url) {
    return new AuthorizationUrlResponse(url.toString());
  }
}
