package com.garage.userservice.identityresolution.cache;

import com.garage.userservice.shared.identity.AuthenticatedIdentity;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Objects;
import org.springframework.stereotype.Component;

/** Creates deterministic Redis keys without exposing raw external identity claims. */
@Component
public class IdentityCacheKeyGenerator {

  public String generate(AuthenticatedIdentity identity) {
    Objects.requireNonNull(identity, "identity");
    byte[] issuer = identity.issuer().getBytes(StandardCharsets.UTF_8);
    byte[] subject = identity.subject().getBytes(StandardCharsets.UTF_8);

    MessageDigest digest = sha256();
    updateLengthPrefixed(digest, issuer);
    updateLengthPrefixed(digest, subject);
    return HexFormat.of().formatHex(digest.digest());
  }

  private static void updateLengthPrefixed(MessageDigest digest, byte[] value) {
    digest.update(ByteBuffer.allocate(Integer.BYTES).putInt(value.length).array());
    digest.update(value);
  }

  private static MessageDigest sha256() {
    try {
      return MessageDigest.getInstance("SHA-256");
    } catch (NoSuchAlgorithmException exception) {
      throw new IllegalStateException("SHA-256 is required by the Java platform", exception);
    }
  }
}
