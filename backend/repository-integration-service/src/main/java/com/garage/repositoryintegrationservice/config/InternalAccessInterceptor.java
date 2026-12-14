package com.garage.repositoryintegrationservice.config;

import com.garage.repositoryintegrationservice.shared.exceptions.InternalAccessException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import org.springframework.web.servlet.HandlerInterceptor;

/** Lets a request through to an /internal endpoint only if it carries the shared secret. */
public class InternalAccessInterceptor implements HandlerInterceptor {

  public static final String HEADER = "X-Internal-Secret";

  private final byte[] expected;

  public InternalAccessInterceptor(InternalAccessProperties properties) {
    String secret = properties.secret();
    this.expected =
        secret == null || secret.isBlank() ? null : secret.getBytes(StandardCharsets.UTF_8);
  }

  @Override
  public boolean preHandle(
      HttpServletRequest request, HttpServletResponse response, Object handler) {
    if (expected == null) {
      // Fail closed: with no secret configured nobody can use /internal.
      throw InternalAccessException.notConfigured();
    }
    String sent = request.getHeader(HEADER);
    // isEqual takes the same time however many leading bytes match, so the secret cannot be
    // guessed one character at a time.
    if (sent == null || !MessageDigest.isEqual(expected, sent.getBytes(StandardCharsets.UTF_8))) {
      throw InternalAccessException.denied();
    }
    return true;
  }
}
