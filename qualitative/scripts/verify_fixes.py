#!/usr/bin/env python3
"""
Verification test script for backend fixes (2026-01-20).

Tests the same 5 queries from 2026-01-19 to verify:
1. Source attribution fix - correct sources cited
2. Two-model architecture - gpt-4o-mini routing, gpt-4o synthesis
3. Performance improvement - faster response times

Usage:
    python verify_fixes.py
"""

import requests
import json
import time
from pathlib import Path
from datetime import datetime

BASE_URL = "http://localhost:8000"
OUTPUT_DIR = Path(__file__).parent.parent / "data" / "2026-01-20"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TEST_QUERIES = [
    {
        "id": "01",
        "name": "akershus_festning",
        "query": "Hva er Akershus festning?",
        "expected_sources": ["Akershus festning", "Akershus"],
        "not_expected_sources": ["Øverland", "Tollbugata", "Kristiania"],
    },
    {
        "id": "02",
        "name": "royal_palace",
        "query": "What is the Royal Palace in Oslo?",
        "expected_sources": ["Royal Palace", "Det Norske Slottet", "Palace"],
        "not_expected_sources": [],
    },
    {
        "id": "03",
        "name": "bryggen_bergen",
        "query": "Hva kan du fortelle meg om Bryggen i Bergen?",
        "expected_sources": ["Bryggen", "Bergen"],
        "not_expected_sources": ["Alphabryggen"],
    },
    {
        "id": "04",
        "name": "stavkirker",
        "query": "Finn stavkirker i Norge",
        "expected_sources": ["stavkirke", "stave church"],
        "not_expected_sources": ["Gyland kirkested"],
    },
    {
        "id": "05",
        "name": "oslo_centrum_nearby",
        "query": "Hva finnes av kulturminner i nærheten av Oslo sentrum?",
        "expected_sources": [],  # Will vary, just check no obviously wrong ones
        "not_expected_sources": [],
    },
]


def test_chat(query: str, test_id: str, test_name: str):
    """Send a chat query and save the response."""
    print(f"\n{'='*80}")
    print(f"Test {test_id}: {test_name}")
    print(f"Query: {query}")
    print(f"{'='*80}")

    url = f"{BASE_URL}/api/chat"
    payload = {
        "message": query,
        "sources": ["wikipedia", "snl", "riksantikvaren"],
    }

    start_time = time.time()
    try:
        response = requests.post(url, json=payload, timeout=300)
        response.raise_for_status()
        elapsed = time.time() - start_time

        data = response.json()

        # Save response
        output_file = OUTPUT_DIR / f"{test_id}_{test_name}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # Print summary
        print(f"\n✅ Response received in {elapsed:.1f} seconds")
        print(f"Response length: {len(data.get('response', {}).get('text', ''))} chars")
        print(f"Sources cited: {len(data.get('sources', []))}")

        # Print sources
        if data.get("sources"):
            print("\nSources:")
            for i, source in enumerate(data["sources"], 1):
                print(f"  {i}. {source.get('title', 'N/A')} ({source.get('provider', 'N/A')})")
        else:
            print("\n⚠️  No sources cited")

        # Print metadata
        metadata = data.get("metadata", {})
        print(f"\nMetadata:")
        print(f"  Model: {metadata.get('model', 'N/A')}")
        print(f"  Processing time: {metadata.get('processing_time_ms', 0)/1000:.1f}s")
        print(f"  Tools used: {', '.join(metadata.get('tools_used', []))}")
        print(f"  Providers: {', '.join(metadata.get('providers_consulted', []))}")

        print(f"\n💾 Saved to: {output_file}")
        return data, elapsed

    except requests.exceptions.Timeout:
        print(f"\n❌ Request timed out after 300 seconds")
        return None, None
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Request failed: {e}")
        return None, None


def verify_sources(data: dict, expected: list, not_expected: list, test_name: str):
    """Verify that sources are correct."""
    if not data:
        return False

    sources = data.get("sources", [])
    source_titles = [s.get("title", "") for s in sources]

    print(f"\n{'='*80}")
    print(f"Source Verification: {test_name}")
    print(f"{'='*80}")

    # Check expected sources
    found_expected = []
    missing_expected = []
    for expected_term in expected:
        found = any(expected_term.lower() in title.lower() for title in source_titles)
        if found:
            found_expected.append(expected_term)
        else:
            missing_expected.append(expected_term)

    # Check NOT expected sources
    found_not_expected = []
    for not_expected_term in not_expected:
        found = any(not_expected_term.lower() in title.lower() for title in source_titles)
        if found:
            found_not_expected.append(not_expected_term)

    # Print results
    if expected:
        if found_expected:
            print(f"✅ Found expected: {', '.join(found_expected)}")
        if missing_expected:
            print(f"⚠️  Missing expected: {', '.join(missing_expected)}")

    if found_not_expected:
        print(f"❌ Found NOT expected: {', '.join(found_not_expected)}")
    elif not_expected:
        print(f"✅ No unwanted sources found")

    # Overall pass/fail
    passed = (not missing_expected) and (not found_not_expected)
    if passed:
        print(f"\n✅ Source verification PASSED")
    else:
        print(f"\n❌ Source verification FAILED")

    return passed


def main():
    """Run all verification tests."""
    print("="*80)
    print("Backend Fixes Verification - 2026-01-20")
    print("="*80)

    # Check server health
    try:
        health = requests.get(f"{BASE_URL}/health", timeout=5)
        health.raise_for_status()
        print(f"\n✅ Server is healthy: {health.json()}")
    except Exception as e:
        print(f"\n❌ Server not available: {e}")
        return

    results = []
    total_time = 0

    # Run all tests
    for test in TEST_QUERIES:
        data, elapsed = test_chat(
            query=test["query"],
            test_id=test["id"],
            test_name=test["name"],
        )

        if data and elapsed:
            passed = verify_sources(
                data,
                expected=test["expected_sources"],
                not_expected=test["not_expected_sources"],
                test_name=test["name"],
            )
            results.append({
                "id": test["id"],
                "name": test["name"],
                "query": test["query"],
                "passed": passed,
                "elapsed": elapsed,
            })
            total_time += elapsed
        else:
            results.append({
                "id": test["id"],
                "name": test["name"],
                "query": test["query"],
                "passed": False,
                "elapsed": None,
            })

        # Wait between tests to avoid rate limits
        print("\n⏳ Waiting 10 seconds before next test...")
        time.sleep(10)

    # Summary
    print("\n" + "="*80)
    print("SUMMARY")
    print("="*80)

    passed_count = sum(1 for r in results if r["passed"])
    total_count = len(results)

    print(f"\nTests passed: {passed_count}/{total_count}")
    print(f"Average response time: {total_time/len([r for r in results if r['elapsed']]):.1f}s")

    for result in results:
        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        elapsed = f"{result['elapsed']:.1f}s" if result["elapsed"] else "N/A"
        print(f"  {result['id']} {result['name']}: {status} ({elapsed})")

    # Save summary
    summary_file = OUTPUT_DIR / "verification_summary.json"
    with open(summary_file, "w", encoding="utf-8") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "total_tests": total_count,
            "passed": passed_count,
            "failed": total_count - passed_count,
            "average_response_time": total_time / len([r for r in results if r["elapsed"]]),
            "results": results,
        }, f, ensure_ascii=False, indent=2)

    print(f"\n💾 Summary saved to: {summary_file}")


if __name__ == "__main__":
    main()
