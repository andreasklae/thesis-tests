#!/bin/bash
# Manual quality testing script for MCP backend
# Run individual tests and save responses for qualitative evaluation

BASE_URL="http://localhost:8000"
OUTPUT_DIR="../reports/qualitative/manual_$(date +%Y-%m-%d_%H-%M-%S)"

mkdir -p "$OUTPUT_DIR"

echo "================================================================================"
echo "MCP Backend Qualitative Testing - Manual Mode"
echo "================================================================================"
echo ""
echo "Output directory: $OUTPUT_DIR"
echo "Base URL: $BASE_URL"
echo ""

# Function to test a query
test_query() {
    local name="$1"
    local query="$2"
    local sources="$3"

    echo "--------------------------------------------------------------------------------"
    echo "Test: $name"
    echo "Query: $query"
    echo "Sources: $sources"
    echo "--------------------------------------------------------------------------------"

    local output_file="$OUTPUT_DIR/${name// /_}.json"
    local start_time=$(date +%s%3N)

    curl -s -X POST "$BASE_URL/api/chat" \
        -H "Content-Type: application/json" \
        -d "{\"message\": \"$query\", \"sources\": $sources}" \
        -o "$output_file"

    local end_time=$(date +%s%3N)
    local duration=$((end_time - start_time))

    if [ -s "$output_file" ]; then
        echo "✓ Response saved to: $output_file"
        echo "✓ Response time: ${duration}ms"

        # Extract key info
        local response_length=$(jq -r '.response.text | length' "$output_file" 2>/dev/null || echo "0")
        local sources_count=$(jq -r '.sources | length' "$output_file" 2>/dev/null || echo "0")
        local tools_used=$(jq -r '.metadata.tools_used | join(", ")' "$output_file" 2>/dev/null || echo "unknown")

        echo "  Response length: $response_length characters"
        echo "  Sources cited: $sources_count"
        echo "  Tools used: $tools_used"

        # Show preview
        local preview=$(jq -r '.response.text' "$output_file" 2>/dev/null | head -c 200)
        echo ""
        echo "  Preview: $preview..."
        echo ""
    else
        echo "✗ Failed to get response"
        echo ""
    fi

    # Small delay to avoid rate limiting
    sleep 3
}

# Test 1: Simple factual query (Norwegian)
test_query "01_akershus_festning" \
    "Hva er Akershus festning?" \
    '["snl", "wikipedia", "riksantikvaren"]'

# Test 2: Simple factual query (English)
test_query "02_royal_palace" \
    "What is the Royal Palace in Oslo?" \
    '["snl", "wikipedia"]'

# Test 3: Multi-source query
test_query "03_bryggen_bergen" \
    "Hva kan du fortelle meg om Bryggen i Bergen?" \
    '["snl", "wikipedia", "riksantikvaren"]'

# Test 4: Text search query
test_query "04_stavkirker" \
    "Finn stavkirker i Norge" \
    '["riksantikvaren", "snl"]'

# Test 5: Location-based query
test_query "05_oslo_centrum_nearby" \
    "Hva finnes av kulturminner i nærheten av Oslo sentrum? Bruk koordinater 59.9139, 10.7522" \
    '["riksantikvaren"]'

echo "================================================================================"
echo "Testing complete!"
echo "================================================================================"
echo ""
echo "Results saved to: $OUTPUT_DIR"
echo ""
echo "To review:"
echo "  cd $OUTPUT_DIR"
echo "  ls -lh"
echo "  cat *.json | jq ."
echo ""
