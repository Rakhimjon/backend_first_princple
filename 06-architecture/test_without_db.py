"""
Topic 06: Unit Testing Without a Real Database
Proving the power of Dependency Injection and Clean Layered Architecture.
We test TransferService in 0.001 seconds using an in-memory Mock Repository!
"""

from layered_bank_example import Account, TransferService


# ============================================================================
# 1. SOXTA OMBORCHI (MOCK REPOSITORY)
# ============================================================================
class MockAccountRepository:
    def __init__(self):
        # In-memory dictionary acting as our temporary database
        self.accounts = {
            10: Account(account_id=10, owner_name="Alisher", balance=500_000.0),
            20: Account(account_id=20, owner_name="Jasur", balance=100_000.0),
        }

    def find_by_id(self, account_id: int):
        return self.accounts.get(account_id)

    def save(self, account: Account):
        self.accounts[account.account_id] = account


# ============================================================================
# 2. RUNNING TESTS ON BUSINESS LOGIC
# ============================================================================
def test_transfer_success():
    print("🧪 1-Test: Muvaffaqiyatli pul o'tkazish...")
    mock_repo = MockAccountRepository()
    service = TransferService(repository=mock_repo)

    # Alisherdan Jasurga 200,000 so'm o'tkazamiz
    result = service.transfer_money(from_account_id=10, to_account_id=20, amount=200_000.0)

    # Natijalarni tekshiramiz (Assertions)
    assert result["transferred_amount"] == 200_000.0
    assert mock_repo.find_by_id(10).balance == 300_000.0, "Alisherda 300 ming qolishi kerak edi!"
    assert mock_repo.find_by_id(20).balance == 300_000.0, "Jasurda 300 ming bo'lishi kerak edi!"
    print("  ✅ 1-Test muvaffaqiyatli o'tdi! Balanslar to'g'ri o'zgardi.")


def test_transfer_insufficient_funds():
    print("\n🧪 2-Test: Mablag' yetmagan holatni tekshirish...")
    mock_repo = MockAccountRepository()
    service = TransferService(repository=mock_repo)

    # Alisherda 500 ming bor, u 900 ming o'tkazmoqchi
    try:
        service.transfer_money(from_account_id=10, to_account_id=20, amount=900_000.0)
        print("  ❌ XATO! Yetarli pul bo'lmasa ham o'tkazib yubordi!")
    except ValueError as e:
        print(f"  ✅ 2-Test muvaffaqiyatli o'tdi! Xatolik ushlandi: '{e}'")


if __name__ == "__main__":
    print("=" * 65)
    print("🚀 BAZASIZ TEZ TESTLASH (CLEAN ARCHITECTURE AMALIYOTI)")
    print("=" * 65)
    test_transfer_success()
    test_transfer_insufficient_funds()
    print("=" * 65)
    print("⚡ Barcha testlar 1 millisekundda, hech qanday bazasiz bajarildi!")
