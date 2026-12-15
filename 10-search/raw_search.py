"""
10: Qidiruv tub mohiyatidan — stdlib only.
O'xshatish: kitob oxiridagi ko'rsatgich.
- LIKE '%olma%' = 500 sahifani ko'z bilan varaqlash (SCAN).
- Inverted index = "olma: 3,7,12-bet" ro'yxati (SEARCH).

TF-IDF soddasi: ko'p uchrasa + (tf), hamma hujjatda bo'lsa - (idf).
"""

import math
import re
from typing import Dict, List

STOP = {"va", "bilan", "uchun", "the", "and", "or"}


def tokenize(text: str) -> List[str]:
    toks = re.findall(r"[a-z0-9']+", text.lower())
    return [t for t in toks if t not in STOP and len(t) > 1]


class TinySearch:
    def __init__(self):
        self.docs: Dict[int, str] = {}
        self.index: Dict[str, Dict[int, int]] = {}  # term -> {doc_id: freq}
        self._seq = 0

    def add(self, text: str) -> int:
        self._seq += 1
        did = self._seq
        self.docs[did] = text
        for tok in tokenize(text):
            self.index.setdefault(tok, {}).setdefault(did, 0)
            self.index[tok][did] += 1
        return did

    def search_like_scan(self, term: str) -> List[int]:
        """Nega sekin: har hujjatni ochib o'qiydi O(N)."""
        term = term.lower()
        return [did for did, txt in self.docs.items() if term in txt.lower()]

    def search(self, query: str, top_k: int = 5) -> List[Dict]:
        toks = tokenize(query)
        if not toks:
            return []
        N = len(self.docs)
        scores: Dict[int, float] = {}
        for tok in toks:
            postings = self.index.get(tok, {})
            if not postings:
                continue
            idf = math.log(1 + N / (1 + len(postings)))  # hamma joyda bo'lsa kichik
            for did, tf in postings.items():
                scores[did] = scores.get(did, 0) + tf * idf
        ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
        return [{"id": did, "score": round(s, 3), "text": self.docs[did]} for did, s in ranked]


def demo():
    s = TinySearch()
    s.add("Olma pishdi, olma shirin. Backend darsi.")
    s.add("Olma bilan gilosni aralashtirma. Meva bozori.")
    s.add("Kubernetes va Docker konteyner darsi. Backend scaling.")
    s.add("Olma olma olma. Faqat olma haqida.")

    print("tokenize:", tokenize("Olma bilan Backend-DARSI!"))
    print("\nindex['olma']:", s.index.get("olma"))
    print("\nSCAN:", s.search_like_scan("olma"))
    print("\nINDEX (tf-idf):")
    for r in s.search("olma backend"):
        print(f"  {r['score']} doc{r['id']}: {r['text'][:40]}")
    print("\nNega 4-doc birinchi? 'olma' 4 marta (tf yuqori).")
    print("Nega 1-doc ikkinchi? 'olma' 2 marta + 'backend' bonusi.")
    print("Nega 'bilan' yo'q? stop-so'z — indeksga kirmaydi.")


if __name__ == "__main__":
    demo()
    print("\nOK: inverted index + tf-idf ko'rindi")
