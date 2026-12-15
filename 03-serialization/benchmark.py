"""
Topic 03: Benchmark — JSON vs Binary (varint) o'lcham + tezlik.
20_000 encode/decode. Xulosa raqam bilan.
"""

import json
import time
from raw_serialization import encode_user_binary, decode_user_binary

user = {"id": 300, "name": "Aziz", "is_active": True}

# 1. O'lcham
jb = json.dumps(user, separators=(",", ":")).encode()
bb = encode_user_binary(300, "Aziz", True)
print(f"O'lcham: JSON {len(jb)}B | Binary {len(bb)}B | farq {(1-len(bb)/len(jb))*100:.0f}%")

# 2. Tezlik
N = 20_000
t0 = time.perf_counter()
for _ in range(N):
    b = json.dumps(user, separators=(",", ":")).encode()
    json.loads(b)
json_t = time.perf_counter() - t0

t0 = time.perf_counter()
for _ in range(N):
    b = encode_user_binary(300, "Aziz", True)
    decode_user_binary(b)
bin_t = time.perf_counter() - t0

print(f"Tezlik ({N:,} round-trip): JSON {json_t:.3f}s | Binary {bin_t:.3f}s")
if bin_t < json_t:
    print(f"Binary {json_t/bin_t:.1f}x tezroq (bu payload uchun).")
else:
    print(f"JSON {bin_t/json_t:.1f}x tezroq (kichik payload + C-optimizatsiyalangan json).")
print("Tanqid: binary har doim ham tez emas — lekin har doim ixcham va tip-qattiq (schema bo'lsa).")
