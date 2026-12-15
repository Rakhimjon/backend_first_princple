"""
Topic 04: JWT (JSON Web Token) from First Principles
Built using ONLY Python's built-in libraries (base64, hmac, hashlib, json).
No external JWT packages! This shows the raw cryptography behind tokens.
"""

import base64
import hashlib
import hmac
import json
import time

SECRET_KEY = "super-secret-company-key-never-share-this"


def base64url_encode(data: bytes) -> str:
    """Encodes bytes to Base64URL string (URL-safe without padding '=')."""
    return base64.urlsafe_b64encode(data).decode("utf-8").rstrip("=")


def base64url_decode(data_str: str) -> bytes:
    """Decodes Base64URL string back to raw bytes (restores padding)."""
    padding = 4 - (len(data_str) % 4)
    if padding != 4:
        data_str += "=" * padding
    return base64.urlsafe_b64decode(data_str)


# ============================================================================
# 1. GENERATING A JWT TOKEN FROM FIRST PRINCIPLES
# ============================================================================

def create_jwt(payload: dict, secret: str = SECRET_KEY, expires_in_seconds: int = 900) -> str:
    # 1. Header: Algorithm and Token Type
    header = {"alg": "HS256", "typ": "JWT"}
    header_bytes = json.dumps(header).encode("utf-8")
    encoded_header = base64url_encode(header_bytes)

    # 2. Payload: Claims + Expiration timestamp
    payload_copy = payload.copy()
    payload_copy["exp"] = int(time.time()) + expires_in_seconds
    payload_bytes = json.dumps(payload_copy).encode("utf-8")
    encoded_payload = base64url_encode(payload_bytes)

    # 3. Signature: HMAC-SHA256(header + "." + payload, secret)
    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    encoded_signature = base64url_encode(signature)

    # Final JWT Token format: Header.Payload.Signature
    return f"{encoded_header}.{encoded_payload}.{encoded_signature}"


# ============================================================================
# 2. VERIFYING A JWT TOKEN FROM FIRST PRINCIPLES
# ============================================================================

def verify_jwt(token: str, secret: str = SECRET_KEY) -> dict:
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid token format! Must have 3 parts separated by dots.")

    encoded_header, encoded_payload, encoded_signature = parts

    # Step 1: Re-compute signature to verify integrity
    signing_input = f"{encoded_header}.{encoded_payload}".encode("utf-8")
    expected_signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    actual_signature = base64url_decode(encoded_signature)

    # Use constant-time comparison to prevent Timing Attacks
    if not hmac.compare_digest(expected_signature, actual_signature):
        raise PermissionError("🚨 TAMPERING DETECTED! Signature verification failed.")

    # Step 2: Decode payload
    payload_bytes = base64url_decode(encoded_payload)
    payload = json.loads(payload_bytes.decode("utf-8"))

    # Step 3: Check Expiration
    if "exp" in payload and time.time() > payload["exp"]:
        raise TimeoutError("⏰ Token has expired! Please log in again.")

    return payload


# ============================================================================
# 3. INTERACTIVE SECURITY DEMONSTRATION
# ============================================================================

if __name__ == "__main__":
    print("=" * 65)
    print("🔐 TOPIC 04: HAND-CRAFTED JWT DEMONSTRATION")
    print("=" * 65)

    # 1. Legitimate user logs in
    user_data = {"user_id": 42, "username": "abdurahim", "role": "member"}
    token = create_jwt(user_data, expires_in_seconds=60)
    print(f"\n✅ 1. GENERATED TOKEN (Issued to user):")
    print(token)

    # 2. Server verifies legitimate token
    verified_payload = verify_jwt(token)
    print(f"\n🔓 2. SERVER VERIFIED SUCCESSFULLY:")
    print(verified_payload)

    # 3. Simulating a Hacker Attack!
    # The hacker intercepts the token and tries to change role from "member" to "admin"
    print(f"\n⚠️ 3. SIMULATING HACKER ATTACK:")
    header_part, payload_part, sig_part = token.split(".")
    hacked_payload_dict = json.loads(base64url_decode(payload_part).decode("utf-8"))
    hacked_payload_dict["role"] = "admin"  # Hacker promotes themselves!
    hacked_payload_encoded = base64url_encode(json.dumps(hacked_payload_dict).encode("utf-8"))
    
    # Hacker reconstructs token with forged payload
    tampered_token = f"{header_part}.{hacked_payload_encoded}.{sig_part}"
    print(f"Tampered Token: {tampered_token}")

    try:
        verify_jwt(tampered_token)
    except PermissionError as e:
        print(f"Server Defense: {e}")
        print("🛡️ The cryptographic signature stopped the attack dead in its tracks!")
    print("=" * 65)
