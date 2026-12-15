"""
Topic 03: Serialization Benchmark & Byte Inspection
Comparing JSON vs. Binary Packing across Size, Overhead, and Speed.
"""

import json
import struct
import time


# Sample Domain Object: A User Profile
sample_user = {
    "id": 10425,
    "username": "abdurahim_dev",
    "email": "abdurahim@company.com",
    "is_active": True,
    "balance": 1499.75,
}


def test_json_serialization():
    # Serializing to JSON bytes
    json_bytes = json.dumps(sample_user).encode("utf-8")
    
    # Deserializing back to Python dict
    decoded_user = json.loads(json_bytes.decode("utf-8"))
    
    return json_bytes, decoded_user


def test_binary_serialization():
    """
    Simulating a binary wire protocol (similar to how Protobuf/MessagePack packs bytes):
    - id: 4 bytes (uint32)
    - username: 1 byte length + UTF-8 bytes
    - email: 1 byte length + UTF-8 bytes
    - is_active: 1 byte (boolean)
    - balance: 8 bytes (double/float64)
    """
    username_bytes = sample_user["username"].encode("utf-8")
    email_bytes = sample_user["email"].encode("utf-8")
    
    # Pack into raw binary bytes
    packed_bytes = struct.pack(
        f">IB{len(username_bytes)}sB{len(email_bytes)}s?d",
        sample_user["id"],
        len(username_bytes),
        username_bytes,
        len(email_bytes),
        email_bytes,
        sample_user["is_active"],
        sample_user["balance"],
    )
    
    # Unpack from raw binary bytes
    unpacked = struct.unpack(f">IB{len(username_bytes)}sB{len(email_bytes)}s?d", packed_bytes)
    decoded_user = {
        "id": unpacked[0],
        "username": unpacked[2].decode("utf-8"),
        "email": unpacked[4].decode("utf-8"),
        "is_active": unpacked[5],
        "balance": unpacked[6],
    }
    
    return packed_bytes, decoded_user


def run_benchmark():
    iterations = 50_000
    
    json_bytes, _ = test_json_serialization()
    binary_bytes, _ = test_binary_serialization()
    
    print("=" * 65)
    print("🔬 TOPIC 03: SERIALIZATION WIRE SIZE & SPEED BENCHMARK")
    print("=" * 65)
    
    # 1. Payload Size Comparison
    print(f"\n📦 1. WIRE PAYLOAD SIZE (Bytes transmitted across network):")
    print(f"  • JSON Payload:   {len(json_bytes)} bytes")
    print(f"  • Binary Payload: {len(binary_bytes)} bytes")
    savings = (1 - (len(binary_bytes) / len(json_bytes))) * 100
    print(f"  ⚡ Binary format is {savings:.1f}% SMALLER than JSON!")
    
    print(f"\n🔍 RAW BYTES ON THE WIRE (First 40 bytes):")
    print(f"  • JSON Text:   {json_bytes[:40]}...")
    print(f"  • Binary Hex:  {binary_bytes[:40].hex()}")
    
    # 2. Serialization & Deserialization Speed
    print(f"\n⏱️ 2. PROCESSING SPEED ({iterations:,} encode + decode cycles):")
    
    t0 = time.perf_counter()
    for _ in range(iterations):
        test_json_serialization()
    json_duration = time.perf_counter() - t0
    
    t0 = time.perf_counter()
    for _ in range(iterations):
        test_binary_serialization()
    binary_duration = time.perf_counter() - t0
    
    speedup = json_duration / binary_duration
    print(f"  • JSON Processing Time:   {json_duration:.4f} seconds")
    print(f"  • Binary Processing Time: {binary_duration:.4f} seconds")
    print(f"  ⚡ Binary protocol is {speedup:.1f}x FASTER than JSON parsing!")
    print("=" * 65)


if __name__ == "__main__":
    run_benchmark()
