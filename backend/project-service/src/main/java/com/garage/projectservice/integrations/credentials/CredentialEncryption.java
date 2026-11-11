package com.garage.projectservice.integrations.credentials;

import java.util.Base64;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.SecretKeySpec;

/**
 * AES-256-GCM encryption/decryption for OAuth credentials.
 *
 * <p>Encrypts tokens before database storage, decrypts when needed for API calls.
 * Uses AES-256-GCM: 256-bit key, authenticated encryption (detects tampering).
 * Each encryption uses a random 96-bit nonce (IV) to prevent pattern attacks.
 *
 * <p>Encrypted format: base64(nonce || ciphertext || authTag)
 * - nonce: 12 bytes (96 bits)
 * - ciphertext: variable length
 * - authTag: 16 bytes (128 bits)
 */
public class CredentialEncryption {

  private static final String ALGORITHM = "AES/GCM/NoPadding";
  private static final int GCM_TAG_LENGTH_BITS = 128;
  private static final int GCM_NONCE_LENGTH_BYTES = 12;

  /**
   * Validate encryption key: must be 32 bytes (256 bits for AES-256).
   *
   * @param key the encryption key as hex string or raw bytes
   * @throws IllegalArgumentException if key is invalid
   */
  public static void validateKey(String key) {
    if (key == null || key.isBlank()) {
      throw new IllegalArgumentException(
          "Encryption key is missing. Set GARAGE_CREDENTIALS_ENCRYPTION_KEY environment variable.");
    }
    // Hex string: 32 bytes = 64 hex characters
    if (key.length() != 64) {
      throw new IllegalArgumentException(
          "Encryption key must be 64 hex characters (32 bytes). Got: "
              + key.length()
              + " characters. "
              + "Generate with: openssl rand -hex 32");
    }
    // Verify it's valid hex
    try {
      hexStringToByteArray(key);
    } catch (IllegalArgumentException e) {
      throw new IllegalArgumentException(
          "Encryption key must be valid hex string (0-9, a-f). " + e.getMessage());
    }
  }

  /**
   * Encrypt plaintext token using AES-256-GCM.
   *
   * @param plaintext the OAuth token to encrypt
   * @param keyHex the encryption key as 64-character hex string (32 bytes)
   * @return base64-encoded encrypted data (includes random nonce)
   * @throws RuntimeException if encryption fails
   */
  public static String encrypt(String plaintext, String keyHex) {
    try {
      byte[] key = hexStringToByteArray(keyHex);
      byte[] plainBytes = plaintext.getBytes();

      // Generate random nonce (IV) for this encryption
      byte[] nonce = new byte[GCM_NONCE_LENGTH_BYTES];
      java.security.SecureRandom random = new java.security.SecureRandom();
      random.nextBytes(nonce);

      // Initialize cipher
      SecretKeySpec keySpec = new SecretKeySpec(key, 0, key.length, "AES");
      GCMParameterSpec gcmSpec = new GCMParameterSpec(GCM_TAG_LENGTH_BITS, nonce);
      Cipher cipher = Cipher.getInstance(ALGORITHM);
      cipher.init(Cipher.ENCRYPT_MODE, keySpec, gcmSpec);

      // Encrypt
      byte[] ciphertext = cipher.doFinal(plainBytes);

      // Combine nonce + ciphertext and encode
      byte[] encrypted = new byte[nonce.length + ciphertext.length];
      System.arraycopy(nonce, 0, encrypted, 0, nonce.length);
      System.arraycopy(ciphertext, 0, encrypted, nonce.length, ciphertext.length);

      return Base64.getEncoder().encodeToString(encrypted);
    } catch (Exception e) {
      throw new RuntimeException("Failed to encrypt credential", e);
    }
  }

  /**
   * Decrypt AES-256-GCM encrypted data.
   *
   * @param encryptedBase64 the base64-encoded encrypted data (includes nonce)
   * @param keyHex the encryption key as 64-character hex string (32 bytes)
   * @return decrypted plaintext token
   * @throws RuntimeException if decryption fails (bad key, tampered data, etc.)
   */
  public static String decrypt(String encryptedBase64, String keyHex) {
    try {
      byte[] key = hexStringToByteArray(keyHex);
      byte[] encrypted = Base64.getDecoder().decode(encryptedBase64);

      // Extract nonce and ciphertext
      if (encrypted.length < GCM_NONCE_LENGTH_BYTES) {
        throw new RuntimeException(
            "Invalid encrypted data: too short (missing nonce). Data may be corrupted.");
      }
      byte[] nonce = new byte[GCM_NONCE_LENGTH_BYTES];
      System.arraycopy(encrypted, 0, nonce, 0, GCM_NONCE_LENGTH_BYTES);

      byte[] ciphertext = new byte[encrypted.length - GCM_NONCE_LENGTH_BYTES];
      System.arraycopy(encrypted, GCM_NONCE_LENGTH_BYTES, ciphertext, 0, ciphertext.length);

      // Initialize cipher
      SecretKeySpec keySpec = new SecretKeySpec(key, 0, key.length, "AES");
      GCMParameterSpec gcmSpec = new GCMParameterSpec(GCM_TAG_LENGTH_BITS, nonce);
      Cipher cipher = Cipher.getInstance(ALGORITHM);
      cipher.init(Cipher.DECRYPT_MODE, keySpec, gcmSpec);

      // Decrypt
      byte[] plainBytes = cipher.doFinal(ciphertext);
      return new String(plainBytes);
    } catch (javax.crypto.AEADBadTagException e) {
      throw new RuntimeException(
          "Failed to decrypt credential: authentication tag invalid. "
              + "Data may be corrupted or encrypted with a different key.",
          e);
    } catch (Exception e) {
      throw new RuntimeException("Failed to decrypt credential", e);
    }
  }

  /** Convert hex string to byte array. */
  private static byte[] hexStringToByteArray(String s) {
    int len = s.length();
    if (len % 2 != 0) {
      throw new IllegalArgumentException("Hex string must have even length");
    }
    byte[] data = new byte[len / 2];
    for (int i = 0; i < len; i += 2) {
      data[i / 2] =
          (byte)
              ((Character.digit(s.charAt(i), 16) << 4)
                  | Character.digit(s.charAt(i + 1), 16));
    }
    return data;
  }
}
