#!/usr/bin/env python3
"""
Qualitative testing script for MCP server backend.

Tests the chat endpoint with diverse scenarios to evaluate:
- Response quality and relevance
- Source quality and attribution
- Tool selection appropriateness
- User experience for tourism/cultural heritage context
"""

import asyncio
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx


# Configuration
BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
TIMEOUT = 60  # seconds
AUTH_TOKEN = os.getenv("MCP_AUTH_TOKEN", "")  # Leave empty for local dev


# Test scenarios covering different query types
TEST_SCENARIOS = [
    # ===== Simple factual queries =====
    {
        "category": "Simple Factual",
        "query": "Hva er Akershus festning?",
        "sources": ["snl", "wikipedia", "riksantikvaren"],
        "expected_sources": ["snl", "wikipedia"],  # Might also include riksantikvaren
        "expected_tools": ["snl-search", "wikipedia-search"],
        "evaluation_criteria": [
            "Should provide clear, factual description",
            "Should mention historical significance",
            "Should cite SNL and/or Wikipedia",
            "Should be helpful for a tourist"
        ]
    },
    {
        "category": "Simple Factual",
        "query": "What is the Royal Palace in Oslo?",
        "sources": ["snl", "wikipedia", "riksantikvaren"],
        "expected_sources": ["wikipedia", "snl"],
        "expected_tools": ["wikipedia-search", "snl-search"],
        "evaluation_criteria": [
            "Should respond in English (matching query language)",
            "Should provide informative content",
            "Should explain its role and history"
        ]
    },

    # ===== Location-based queries =====
    {
        "category": "Location-based",
        "query": "Hva finnes av kulturminner i nærheten av Oslo sentrum? (bruk koordinater 59.9139, 10.7522)",
        "sources": ["riksantikvaren"],
        "expected_sources": ["riksantikvaren"],
        "expected_tools": ["arcgis-nearby", "riksantikvaren-nearby"],
        "evaluation_criteria": [
            "Should use spatial query tools",
            "Should find both official sites (arcgis-nearby) and user memories (riksantikvaren-nearby)",
            "Should provide meaningful location-based results",
            "Should format results in an accessible way"
        ]
    },
    {
        "category": "Location-based",
        "query": "Are there any heritage sites near Bergen city center? (coordinates: 60.3913, 5.3221)",
        "sources": ["riksantikvaren"],
        "expected_sources": ["riksantikvaren"],
        "expected_tools": ["arcgis-nearby"],
        "evaluation_criteria": [
            "Should respond in English",
            "Should use spatial queries",
            "Should provide relevant Bergen-area results"
        ]
    },

    # ===== Text search queries =====
    {
        "category": "Text Search",
        "query": "Finn stavkirker i Norge",
        "sources": ["riksantikvaren", "snl", "wikipedia"],
        "expected_sources": ["riksantikvaren", "snl"],
        "expected_tools": ["riksantikvaren-search-text", "snl-search"],
        "evaluation_criteria": [
            "Should use riksantikvaren-search-text for official registry",
            "Should also consult SNL/Wikipedia for general info",
            "Should list notable stave churches",
            "Should provide educational context about stave churches"
        ]
    },
    {
        "category": "Text Search",
        "query": "Tell me about Norwegian castles",
        "sources": ["snl", "wikipedia", "riksantikvaren"],
        "expected_sources": ["snl", "wikipedia"],
        "expected_tools": ["snl-search", "wikipedia-search"],
        "evaluation_criteria": [
            "Should provide general overview of Norwegian castles",
            "Should mention specific examples",
            "Should be informative for tourists"
        ]
    },

    # ===== Multi-source queries =====
    {
        "category": "Multi-source",
        "query": "Hva kan du fortelle meg om Bryggen i Bergen?",
        "sources": ["snl", "wikipedia", "riksantikvaren"],
        "expected_sources": ["snl", "wikipedia", "riksantikvaren"],
        "expected_tools": ["snl-search", "wikipedia-search", "riksantikvaren-search-text"],
        "evaluation_criteria": [
            "Should synthesize information from multiple sources",
            "Should mention UNESCO status",
            "Should provide both encyclopedic and official heritage info",
            "Should be comprehensive and tourist-friendly"
        ]
    },
    {
        "category": "Multi-source",
        "query": "Hva er vikingtiden i Norge?",
        "sources": ["snl", "wikipedia"],
        "expected_sources": ["snl", "wikipedia"],
        "expected_tools": ["snl-search", "wikipedia-search"],
        "evaluation_criteria": [
            "Should provide historical overview",
            "Should synthesize from multiple encyclopedic sources",
            "Should be educational and engaging"
        ]
    },

    # ===== Ambiguous/challenging queries =====
    {
        "category": "Ambiguous",
        "query": "Fortell meg om Oslo",
        "sources": ["snl", "wikipedia", "riksantikvaren"],
        "expected_sources": ["snl", "wikipedia"],
        "expected_tools": ["snl-search", "wikipedia-search"],
        "evaluation_criteria": [
            "Should handle broad query appropriately",
            "Should focus on culturally/historically relevant aspects",
            "Should not be overwhelmed by the scope",
            "Should provide useful information for a visitor"
        ]
    },
    {
        "category": "Edge Case",
        "query": "Hva er den minste kirken i Norge?",
        "sources": ["snl", "wikipedia", "riksantikvaren"],
        "expected_sources": [],  # Uncertain - depends on data availability
        "expected_tools": [],  # Flexible
        "evaluation_criteria": [
            "Should make a reasonable attempt to answer",
            "Should use appropriate search tools",
            "Should be honest if information is not available",
            "Should not hallucinate if no data exists"
        ]
    },

    # ===== User memories vs official sites =====
    {
        "category": "User Memories",
        "query": "Finn brukerminner nær Trondheim (63.4305, 10.3951)",
        "sources": ["riksantikvaren"],
        "expected_sources": ["riksantikvaren"],
        "expected_tools": ["riksantikvaren-nearby"],
        "evaluation_criteria": [
            "Should use riksantikvaren-nearby (for brukerminner)",
            "Should use appropriate radius (2000-5000m as data is sparse)",
            "Should distinguish user memories from official sites if both are returned",
            "Should handle sparse data gracefully"
        ]
    },
]


class TestResult:
    """Result of a single test case."""

    def __init__(self, scenario: dict[str, Any]):
        self.scenario = scenario
        self.query = scenario["query"]
        self.category = scenario["category"]
        self.response_time_ms: int = 0
        self.response_text: str = ""
        self.sources: list[dict] = []
        self.tools_used: list[str] = []
        self.providers_consulted: list[str] = []
        self.success: bool = False
        self.error: str | None = None
        self.evaluation_notes: list[str] = []

    def evaluate(self):
        """Evaluate the test result against criteria."""
        criteria = self.scenario["evaluation_criteria"]

        # Check if response is non-empty
        if not self.response_text:
            self.evaluation_notes.append("❌ No response text generated")
            return

        if len(self.response_text) < 50:
            self.evaluation_notes.append(f"⚠️ Response is very short ({len(self.response_text)} chars)")
        elif len(self.response_text) > 3000:
            self.evaluation_notes.append(f"⚠️ Response is very long ({len(self.response_text)} chars)")
        else:
            self.evaluation_notes.append(f"✓ Response length appropriate ({len(self.response_text)} chars)")

        # Check language consistency
        query_lang = "no" if any(c in self.query.lower() for c in "æøå") else "en"
        # Simple heuristic: check for Norwegian characters in response
        response_lang = "no" if any(c in self.response_text.lower() for c in "æøå") else "en"

        if query_lang == response_lang:
            self.evaluation_notes.append(f"✓ Language consistency (query: {query_lang}, response: {response_lang})")
        else:
            self.evaluation_notes.append(f"⚠️ Language mismatch (query: {query_lang}, response: {response_lang})")

        # Check tools used
        expected_tools = self.scenario.get("expected_tools", [])
        if expected_tools:
            tools_match = any(
                any(tool.startswith(prefix.split("-")[0]) for prefix in expected_tools)
                for tool in self.tools_used
            )
            if tools_match:
                self.evaluation_notes.append(f"✓ Used expected tool types")
            else:
                self.evaluation_notes.append(f"⚠️ Expected tools {expected_tools}, got {self.tools_used}")

        # Check sources
        expected_sources = self.scenario.get("expected_sources", [])
        if expected_sources:
            sources_match = any(src in self.providers_consulted for src in expected_sources)
            if sources_match:
                self.evaluation_notes.append(f"✓ Consulted expected sources: {self.providers_consulted}")
            else:
                self.evaluation_notes.append(f"⚠️ Expected sources {expected_sources}, consulted {self.providers_consulted}")

        # Check source attribution
        if self.sources:
            self.evaluation_notes.append(f"✓ {len(self.sources)} sources cited")

            # Check for URLs
            sources_with_urls = sum(1 for s in self.sources if s.get("url"))
            if sources_with_urls == len(self.sources):
                self.evaluation_notes.append(f"✓ All sources have URLs")
            else:
                self.evaluation_notes.append(f"⚠️ Only {sources_with_urls}/{len(self.sources)} sources have URLs")
        else:
            self.evaluation_notes.append(f"⚠️ No sources cited")

        # Performance check
        if self.response_time_ms < 5000:
            self.evaluation_notes.append(f"✓ Fast response ({self.response_time_ms}ms)")
        elif self.response_time_ms < 15000:
            self.evaluation_notes.append(f"~ Acceptable response time ({self.response_time_ms}ms)")
        else:
            self.evaluation_notes.append(f"⚠️ Slow response ({self.response_time_ms}ms)")

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "query": self.query,
            "category": self.category,
            "success": self.success,
            "error": self.error,
            "response_time_ms": self.response_time_ms,
            "response_text": self.response_text,
            "response_length": len(self.response_text),
            "sources": self.sources,
            "tools_used": self.tools_used,
            "providers_consulted": self.providers_consulted,
            "evaluation_notes": self.evaluation_notes,
            "evaluation_criteria": self.scenario["evaluation_criteria"],
        }


async def test_chat_endpoint(scenario: dict[str, Any]) -> TestResult:
    """Test a single chat query."""
    result = TestResult(scenario)

    print(f"\n{'='*80}")
    print(f"Testing: {scenario['query']}")
    print(f"Category: {scenario['category']}")
    print(f"Sources: {scenario['sources']}")
    print(f"{'='*80}")

    headers = {}
    if AUTH_TOKEN:
        headers["Authorization"] = f"Bearer {AUTH_TOKEN}"

    payload = {
        "message": scenario["query"],
        "sources": scenario["sources"],
        "conversation_history": []
    }

    start_time = time.time()

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            response = await client.post(
                f"{BASE_URL}/api/chat",
                json=payload,
                headers=headers
            )

            result.response_time_ms = int((time.time() - start_time) * 1000)

            if response.status_code != 200:
                result.success = False
                result.error = f"HTTP {response.status_code}: {response.text}"
                print(f"❌ Error: {result.error}")
                return result

            data = response.json()

            # Extract response data
            result.response_text = data.get("response", {}).get("text", "")
            result.sources = data.get("sources", [])
            result.tools_used = data.get("metadata", {}).get("tools_used", [])
            result.providers_consulted = data.get("metadata", {}).get("providers_consulted", [])
            result.success = True

            # Print summary
            print(f"\n✓ Response received ({result.response_time_ms}ms)")
            print(f"  Tools used: {', '.join(result.tools_used) if result.tools_used else 'none'}")
            print(f"  Providers: {', '.join(result.providers_consulted) if result.providers_consulted else 'none'}")
            print(f"  Sources cited: {len(result.sources)}")
            print(f"  Response length: {len(result.response_text)} chars")

            # Show first 200 chars of response
            preview = result.response_text[:200].replace("\n", " ")
            if len(result.response_text) > 200:
                preview += "..."
            print(f"\n  Preview: {preview}")

            # Evaluate
            result.evaluate()

            print(f"\n  Evaluation:")
            for note in result.evaluation_notes:
                print(f"    {note}")

    except asyncio.TimeoutError:
        result.success = False
        result.error = f"Request timed out after {TIMEOUT}s"
        print(f"❌ {result.error}")
    except Exception as e:
        result.success = False
        result.error = str(e)
        print(f"❌ Error: {e}")

    return result


async def run_all_tests():
    """Run all test scenarios."""
    print(f"\n{'#'*80}")
    print(f"# MCP Server Qualitative Testing")
    print(f"# Base URL: {BASE_URL}")
    print(f"# Test scenarios: {len(TEST_SCENARIOS)}")
    print(f"# Timestamp: {datetime.now().isoformat()}")
    print(f"{'#'*80}")

    # Check if server is reachable
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{BASE_URL}/health")
            if response.status_code != 200:
                print(f"\n❌ Server health check failed: {response.status_code}")
                return
            print(f"\n✓ Server is healthy")
    except Exception as e:
        print(f"\n❌ Cannot reach server: {e}")
        print(f"\nMake sure the backend is running:")
        print(f"  cd backend/MCP_server_for_apis")
        print(f"  docker compose up --build")
        print(f"  # OR")
        print(f"  uvicorn src.main:app --reload")
        return

    # Run tests
    results: list[TestResult] = []

    for i, scenario in enumerate(TEST_SCENARIOS, 1):
        print(f"\n\n[Test {i}/{len(TEST_SCENARIOS)}]")
        result = await test_chat_endpoint(scenario)
        results.append(result)

        # Small delay between tests to avoid rate limiting
        if i < len(TEST_SCENARIOS):
            await asyncio.sleep(1)

    # Summary
    print(f"\n\n{'#'*80}")
    print(f"# Test Summary")
    print(f"{'#'*80}")

    successful = sum(1 for r in results if r.success)
    failed = len(results) - successful

    print(f"\nTotal tests: {len(results)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")

    # Group by category
    by_category: dict[str, list[TestResult]] = {}
    for result in results:
        category = result.category
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(result)

    print(f"\nBy category:")
    for category, cat_results in by_category.items():
        cat_success = sum(1 for r in cat_results if r.success)
        print(f"  {category}: {cat_success}/{len(cat_results)} successful")

    # Save detailed report
    report_dir = Path(__file__).parent.parent / "reports" / "qualitative"
    report_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    report_file = report_dir / f"test_results_{timestamp}.json"

    report_data = {
        "timestamp": datetime.now().isoformat(),
        "base_url": BASE_URL,
        "summary": {
            "total": len(results),
            "successful": successful,
            "failed": failed,
        },
        "results": [r.to_dict() for r in results]
    }

    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    print(f"\n✓ Detailed report saved to: {report_file}")

    # Create human-readable report
    markdown_file = report_dir / f"test_report_{timestamp}.md"
    generate_markdown_report(results, markdown_file)
    print(f"✓ Human-readable report saved to: {markdown_file}")

    return results


def generate_markdown_report(results: list[TestResult], output_file: Path):
    """Generate a human-readable markdown report."""

    lines = [
        "# MCP Server Qualitative Test Report",
        "",
        f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Base URL:** {BASE_URL}",
        "",
        "## Summary",
        "",
        f"- **Total tests:** {len(results)}",
        f"- **Successful:** {sum(1 for r in results if r.success)}",
        f"- **Failed:** {sum(1 for r in results if not r.success)}",
        "",
    ]

    # Group by category
    by_category: dict[str, list[TestResult]] = {}
    for result in results:
        category = result.category
        if category not in by_category:
            by_category[category] = []
        by_category[category].append(result)

    # Category-wise results
    lines.extend([
        "## Results by Category",
        "",
    ])

    for category, cat_results in by_category.items():
        lines.append(f"### {category}")
        lines.append("")

        for result in cat_results:
            status_icon = "✅" if result.success else "❌"
            lines.append(f"#### {status_icon} {result.query}")
            lines.append("")

            if not result.success:
                lines.append(f"**Error:** {result.error}")
                lines.append("")
                continue

            lines.extend([
                f"**Response time:** {result.response_time_ms}ms",
                f"**Tools used:** {', '.join(result.tools_used) if result.tools_used else 'none'}",
                f"**Providers consulted:** {', '.join(result.providers_consulted) if result.providers_consulted else 'none'}",
                f"**Sources cited:** {len(result.sources)}",
                f"**Response length:** {len(result.response_text)} characters",
                "",
                "**Evaluation:**",
                "",
            ])

            for note in result.evaluation_notes:
                lines.append(f"- {note}")

            lines.append("")

            # Show sources
            if result.sources:
                lines.append("**Sources:**")
                lines.append("")
                for source in result.sources:
                    title = source.get("title", "Unknown")
                    url = source.get("url", "")
                    provider = source.get("provider", "unknown")
                    lines.append(f"- [{title}]({url}) ({provider})")
                lines.append("")

            # Show response preview
            lines.append("**Response preview:**")
            lines.append("")
            preview = result.response_text[:300]
            if len(result.response_text) > 300:
                preview += "..."
            lines.append(f"> {preview}")
            lines.append("")

            lines.append("---")
            lines.append("")

    # Evaluation criteria summary
    lines.extend([
        "## Evaluation Criteria Used",
        "",
    ])

    for scenario in TEST_SCENARIOS:
        lines.append(f"### {scenario['category']}: {scenario['query']}")
        lines.append("")
        for criterion in scenario["evaluation_criteria"]:
            lines.append(f"- {criterion}")
        lines.append("")

    # Write report
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    """Main entry point."""
    asyncio.run(run_all_tests())


if __name__ == "__main__":
    main()
