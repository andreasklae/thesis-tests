# Testing & Evaluation Thesis Notes

This file contains case studies and draft material specific to testing, debugging, and evaluation.

## Related Notes
- **General thesis notes:** [../thesis-notes.md](../thesis-notes.md)
- **Backend notes:** [../backend/thesis-notes-backend.md](../backend/thesis-notes-backend.md)
- **Frontend notes:** [../frontend/thesis-notes-frontend.md](../frontend/thesis-notes-frontend.md)

---

## Case study 4: Production debugging session (2026-01-12)

This case study documents a debugging session where AI-generated code was tested against a live production deployment, revealing multiple bugs that were invisible during development.

### Context

The chat agent API was built in a previous session and deployed to Azure Container Apps. Initial testing revealed that while the endpoint responded, it returned errors or fallback responses instead of actual tool results.

### Bugs discovered

Five distinct bugs were found, each invisible to local testing:

| # | Bug | Root cause | Detection method |
|---|-----|-----------|-----------------|
| 1 | `registry.tools` attribute error | Used wrong API (`.tools` vs `.list_tools()`) | Runtime error in logs |
| 2 | `get_tool()` method missing | Used wrong method name (`.get_tool()` vs `.get()`) | Runtime error in logs |
| 3 | Handler argument unpacking | `**arguments` instead of `arguments` | Runtime error: "unexpected keyword argument" |
| 4 | Pydantic JSON serialization | `TextContent` objects not serializable | Runtime error: "not JSON serializable" |
| 5 | API key trailing newline | Copy-paste included `\n` character | Runtime error: "Illegal header value" |

### Why these bugs escaped earlier testing

1. **Bugs 1-3**: The agent module was new code not covered by existing unit tests. The MCP tool handlers expected `arguments: dict` but the agent passed `**arguments`.

2. **Bug 4**: Local Python testing doesn't serialize responses to JSON; only the actual HTTP response path revealed this.

3. **Bug 5**: Environment variable was set via Azure CLI with trailing newline from copy-paste. This is invisible in most tools.

### Debugging infrastructure challenges

**Azure Container Apps caching:**
- CI/CD deploys with `:latest` tag
- Azure caches images aggressively
- Fix deployed to GitHub, but old container kept running
- Required explicit `az containerapp update --image <registry>/<image>:<sha>` to force new revision

**Log visibility:**
- Container scales to 0 when idle (serverless)
- Must make request first to wake container
- Then fetch logs within seconds before they rotate
- Structured JSON logs helped identify exact error locations

### The debugging loop

Each bug followed the same pattern:
1. Make HTTP request to production endpoint
2. Observe error in response (often generic "Chat processing failed")
3. Fetch container logs within seconds
4. Find specific Python exception and line number
5. Fix code locally
6. Commit and push
7. Wait for CI/CD
8. Force Azure to pull new image
9. Test again

Total iterations: 5 (one per bug)
Total time: ~45 minutes

### Comparison with other case studies

| Dimension | Case 1-2 | Case 3 | Case 4 |
|-----------|---------|--------|--------|
| Bug type | Logic/assumptions | Minor | Integration |
| Detection | Production 404/500 | Immediate | Production errors |
| Root cause | External API contracts | Directory path | Internal API mismatches |
| Fix complexity | Medium | Trivial | Simple |
| Iterations | 1 | 0 | 5 |

### Key insight: Integration testing gap

The AI correctly implemented:
- The MCP server with tool registry
- The agent runner with OpenAI integration
- The tool handlers with Pydantic models

But the **integration points** between these components had mismatches:
- Agent called registry with wrong method names
- Agent passed arguments in wrong format
- Agent didn't handle Pydantic serialization

Each component worked correctly in isolation. The bugs existed only at the boundaries.

### Implications for AI-assisted development

1. **Component isolation creates blind spots**: AI generates components that work in isolation but may not integrate correctly.

2. **Production is the real test**: Local testing with mocks can't catch integration bugs. The production environment revealed all five bugs.

3. **Infrastructure adds friction**: Each fix required CI/CD + manual Azure deployment + container startup time. This slows the debugging loop significantly.

4. **Structured logging is essential**: JSON logs with request IDs and stack traces made debugging possible. Without them, the errors would have been opaque.

5. **Human oversight remains critical**: The AI wrote the bugs, but also fixed them quickly when directed. The human role was recognizing that failures were code bugs (not infrastructure) and initiating targeted debugging.

### Quotable insight

> The AI built five components that each worked perfectly in isolation. The bugs existed only at the boundaries—where the agent called the registry, where arguments were passed to handlers, where Pydantic models met JSON serialization. Integration testing is where AI-generated code most needs human verification.

---

## Case study 8: Output quality through comprehensive testing (2026-01-13)

This case study documents the value of systematic testing in discovering and fixing subtle output quality issues.

### The testing approach

A comprehensive CLI test suite was developed with 15 questions designed to stress-test the system:

| Difficulty | Examples |
|------------|----------|
| Easy | "What is the Nidaros Cathedral?" |
| Medium | "Find Viking heritage sites near Tønsberg" |
| Hard | "Compare Norse mythology to Greek mythology" |
| Edge cases | Hallucination resistance, unknown topics, English queries |

Each test evaluated:
- Tool selection accuracy
- Response quality
- Source citation correctness
- URL validity
- Hallucination detection

### Bugs discovered

**1. Duplicate source titles**

The source extraction code was using the search query as the title for all results:

```python
# Bug: All SNL results got the same title
title = arguments.get("query") + " – Store norske leksikon"
```

This produced:
```
Djengis Khan – Store norske leksikon → snl.no/Djengis_Khan
Djengis Khan – Store norske leksikon → snl.no/mongolias_historie  ← Wrong!
```

**Fix:** Parse article name from URL slug:

```python
url_match = re.search(r'snl\.no/([^?#]+)', url)
article_name = unquote(url_match.group(1)).replace('_', ' ')
title = f"{article_name} – Store norske leksikon"
```

**2. Markdown formatting inconsistencies**

Frontend developer reported rendering issues. Root cause: LLM was generating inconsistent markdown:
- Nested bullets inside numbered lists
- Inline source links (duplicating structured data)
- Multiple consecutive blank lines

**Fix:** Added explicit formatting rules to system prompt. More maintainable than post-processing.

### Why manual spot-testing missed these bugs

1. **Single-article queries work fine**: The duplicate title bug only appears when a tool returns multiple articles
2. **Raw markdown looks acceptable**: Formatting issues only surface when rendered
3. **Occasional failures blend in**: Without systematic tracking, 1-in-5 failures seem like API glitches

### Testing as specification

The test suite serves as executable specification:

```python
test_cases = [
    {
        "question": "Fortell om Djengis Khan",
        "expected_tools": ["snl-search"],
        "expected_sources": ["snl"],
        # Implicitly: each source should have unique, correct title
    },
    # ...
]
```

When bugs are fixed, the test cases document the expected behavior for regression prevention.

### AI collaboration pattern

This session demonstrated an effective pattern:

1. **Human identifies symptom**: "Source titles are duplicated"
2. **AI traces to root cause**: Finds exact line in `_extract_sources_from_tool_results`
3. **AI proposes fix**: URL parsing instead of query-based titles
4. **Human approves approach**: Confirms the fix makes sense
5. **AI implements and tests**: Writes code and verification test

The human's domain knowledge (noticing the bug in output) combined with the AI's code comprehension (tracing through 700 lines of runner.py) is more effective than either alone.

### Quotable insight

> Comprehensive testing discovered bugs that months of manual usage might not have surfaced. The "test too much rather than too little" philosophy paid off—each additional test case added only minutes but revealed real issues.

---

## Reflection: AI-assisted development patterns (testing focus)

### Frontend/Backend separation

This project uses clear separation:

| Repository | Purpose | Testing approach |
|------------|---------|------------------|
| `backend/MCP_server_for_apis/` | Backend API, agent | Integration testing against real APIs |
| `frontend/MCP-kulturarv-interface/` | React frontend, UI/UX | Visual testing, accessibility checks |

Benefits:
- Independent testing strategies
- Clear API contract verification
- Parallel testing velocity

### Effective testing patterns observed

1. **Diagnostic-first**: Create measurement scripts before changing code
2. **Comparative testing**: Test multiple approaches side-by-side
3. **Systematic over ad-hoc**: Structured test suites with expected outcomes
4. **Real APIs over mocks**: Integration tests catch what unit tests miss

### When testing catches AI bugs

- External API integration assumptions
- Integration boundary mismatches
- Output quality issues (formatting, attribution)
- Edge cases not covered in happy-path testing

### When human judgment is essential

- Defining test scenarios that matter
- Recognizing subtle quality issues
- Prioritizing which bugs to fix
- Deciding when quality is "good enough"

---

## Testing philosophy established

Based on the case studies, the following testing philosophy emerged:

### Empirical validation over documentation trust

- Don't assume APIs behave as documented
- Test with real data, not just mocks
- Multiple test scenarios (easy, medium, hard, edge cases)

### Systematic over ad-hoc testing

- Structured test suite with expected outcomes
- Document actual behavior vs expected behavior
- Reproducible test cases

### Real API testing, not just mocks

- Mocks can encode same incorrect assumptions as production code
- Integration tests catch issues unit tests miss
- External API quirks only visible with real calls

### Test coverage achieved

| Area | Coverage |
|------|----------|
| Tool execution | ✅ All 15 tools tested |
| Source types | ✅ Wikipedia, SNL, OGC, ArcGIS |
| Query types | ✅ Factual, spatial, text search |
| Error handling | ✅ Missing data, invalid input |
| Streaming | ✅ SSE events, token streaming |
| Frontend | ✅ UI rendering, interactions |

### Key insight

**Testing as specification:** The test suite became the de facto specification for expected behavior. When implementation didn't match test expectations, we updated implementation (not tests).

This is especially important for AI-assisted development where AI might generate code that "works" but doesn't match actual requirements.
