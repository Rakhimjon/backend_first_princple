"""
Topic 05: Mass Assignment Vulnerability vs. DTO Defense
Demonstrating how uncontrolled input leaks into database models, and how DTOs prevent it.
"""

from pydantic import BaseModel, ConfigDict, ValidationError


# ============================================================================
# 1. THE ATTACK PAYLOAD
# ============================================================================
# An attacker sends extra malicious fields that they are NOT authorized to touch!
hacker_payload = {
    "username": "hacker_bob",
    "password": "SecretPassword123!",
    "is_admin": True,            # Malicious escalation
    "balance": 1_000_000_000,    # Stealing $1 billion
}


# ============================================================================
# 2. VULNERABLE APPROACH (NO DTO / UNFILTERED DICTIONARY)
# ============================================================================
class VulnerableDatabaseUser:
    def __init__(self, **kwargs):
        self.username = kwargs.get("username")
        self.password = kwargs.get("password")
        self.is_admin = kwargs.get("is_admin", False)
        self.balance = kwargs.get("balance", 0)


def vulnerable_registration(payload: dict):
    # Naive developer passes raw dictionary directly into database object!
    user = VulnerableDatabaseUser(**payload)
    return user


# ============================================================================
# 3. SECURE APPROACH (USING A STRICT DTO)
# ============================================================================
class UserRegisterDTO(BaseModel):
    # DTO defines ONLY what a client is legitimately allowed to provide
    username: str
    password: str

    # Configuration: FORBID any extra fields! If client sends 'is_admin', reject immediately!
    model_config = ConfigDict(extra="forbid")


class SecureDatabaseUser:
    def __init__(self, username: str, password_hash: str):
        self.username = username
        self.password_hash = password_hash
        self.is_admin = False  # Controlled purely by internal business logic
        self.balance = 0       # Controlled purely by banking system


def secure_registration(payload: dict):
    # Step 1: Validate through DTO
    validated_data = UserRegisterDTO(**payload)
    
    # Step 2: Only validated, clean fields are transferred to the database model
    user = SecureDatabaseUser(
        username=validated_data.username,
        password_hash=f"hashed_{validated_data.password}",
    )
    return user


# ============================================================================
# 4. EXECUTION DEMO
# ============================================================================
if __name__ == "__main__":
    print("=" * 65)
    print("🚨 MASS ASSIGNMENT VULNERABILITY DEMONSTRATION")
    print("=" * 65)

    # 1. Running Vulnerable Registration
    pwned_user = vulnerable_registration(hacker_payload)
    print("\n❌ 1. VULNERABLE RESULT (Hacker succeeded!):")
    print(f"  • Username:  {pwned_user.username}")
    print(f"  • Is Admin?  {pwned_user.is_admin}  <-- PRIVILEGE ESCALATION!")
    print(f"  • Balance:   ${pwned_user.balance:,}  <-- UNAUTHORIZED FUNDS!")

    # 2. Running Secure DTO Registration
    print("\n🛡️ 2. SECURE DTO DEFENSE RESULT:")
    try:
        secure_registration(hacker_payload)
    except ValidationError as e:
        print("  🚨 DTO BLOCKED THE ATTACK!")
        print(f"  Reason: {e.errors()[0]['msg']} (Field: {e.errors()[0]['loc']})")
        print("  ⚡ The malicious fields were stopped dead before touching the database!")
    print("=" * 65)
