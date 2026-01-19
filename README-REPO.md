# Thesis Testing Artifacts

**Repository for Master's Thesis Testing Data**
**Project:** Multimodal LLMs in Cultural Heritage Tourism (UiO Informatics, 2026-2027)
**Author:** Andreas Klæboe
**Supervisors:** Shaukat Ali (Simula), Tor Skeie (UiO)

## Purpose

This repository contains testing artifacts, methodologies, and results for the thesis project exploring:
1. **Track 1:** Multimodal LLM applications in cultural heritage tourism
2. **Track 2:** LLMs as tools in the software engineering process (meta-research)

**Intended use:** Citation and reference in thesis for reproducibility and transparency.

## Important Note on Reproducibility

⚠️ **These tests are NOT directly runnable without:**
- Azure OpenAI API keys
- External API credentials (Riksantikvaren, Wikipedia, SNL)
- Running backend server infrastructure

**However**, the code and results are included to:
- Document testing methodology
- Demonstrate research rigor
- Allow thesis reviewers to understand the testing process
- Provide empirical data for analysis

## Repository Structure

```
testing/
├── README.md                  # Testing directory documentation
├── README-REPO.md             # This file (repository context)
├── diary-testing.md           # Testing development diary
├── thesis-notes-testing.md    # Testing case studies
│
├── qualitative/               # Qualitative testing (quality assessment)
│   ├── scripts/               # Test scripts (require API keys)
│   ├── data/                  # Raw test data (JSON responses)
│   └── reports/               # Analysis reports
│
├── automated/                 # Automated test suites (future)
├── performance/               # Performance testing (future)
├── user-studies/              # User evaluation studies (future)
└── evaluation/                # Evaluation metrics (future)
```

## Test Types

### Qualitative Testing

**Purpose:** Assess subjective quality metrics (accuracy, usefulness, source attribution, response structure)

**Methodology:**
- Real backend server with Azure OpenAI integration
- Test queries across different categories (factual, spatial, multi-source, ambiguous)
- Manual analysis of response quality, source relevance, and performance

**Key Findings:**
- Source attribution bug discovered (2026-01-19)
- Performance issues identified (rate limiting)
- Both fixed and verified (2026-01-20)

**Data:**
- `qualitative/data/YYYY-MM-DD/` - Full response JSONs
- `qualitative/reports/YYYY-MM-DD/` - Analysis reports

### MCP Server Testing

**Purpose:** Integration testing of MCP (Model Context Protocol) server with tool providers

**Test Logs:** `mcp-server/` (moved from `backend/MCP_server_for_apis/artifacts/`)
- Agent interaction tests
- Comprehensive tool testing
- Performance optimization results

### RAG System Testing (Future)

**Purpose:** Test retrieval-augmented generation system

**Data:** Chat logs and evaluation metrics (to be added)

## Using This Repository

### For Thesis Citation

Cite specific test results:
```
Klæboe, A. (2027). Qualitative Testing Results - Source Attribution Fix.
Thesis Testing Artifacts. Retrieved from
https://github.com/andreasklae/thesis-tests/tree/main/qualitative/reports/2026-01-20
```

### For Understanding Methodology

1. Read test scripts in `*/scripts/` to understand methodology
2. Review `diary-testing.md` for development narrative
3. Check `thesis-notes-testing.md` for case studies
4. Examine `*/reports/` for analysis and findings

### For Reproducing Tests

**Requirements:**
- Running backend server (see main project repository)
- API keys configured in `.env` (not included)
- Python 3.12+, Docker, npm (depending on test type)

**Steps:**
1. Clone main project: [provide URL]
2. Set up API keys following main project README
3. Navigate to test scripts directory
4. Run tests: `python test_chat_quality.py` (example)

**Note:** Results will vary based on:
- Model versions (gpt-4o, gpt-4o-mini)
- External API data changes
- API rate limits and availability

## Key Test Results

### 2026-01-19: Initial Qualitative Testing
- **Discovered:** Source attribution bug, rate limiting issues
- **Content Quality:** 5/5 (excellent)
- **Source Attribution:** 1/5 (CRITICAL BUG)
- **Performance:** 1/5 (150-200s response times)

### 2026-01-20: Verification Testing (After Fixes)
- **Source Attribution:** ✅ Fixed - correct sources cited
- **Performance:** ✅ Improved - gpt-4o-mini for routing
- **Content Quality:** ✅ Maintained at 5/5
- **Status:** Ready for deployment

## Related Links

- **Main Project Repository:** [GitHub URL]
- **Thesis Document:** [Document URL when available]
- **Project Documentation:** See main repository CLAUDE.md

## Testing Philosophy

From project case studies:

1. **Empirical Validation Over Documentation Trust**
   - Don't assume APIs behave as documented
   - Test with real data, not just mocks

2. **Systematic Over Ad-Hoc Testing**
   - Structured test suites with expected outcomes
   - Document actual vs expected behavior

3. **Real APIs Over Mocks**
   - Mocks can encode same incorrect assumptions as production code
   - Integration tests catch issues unit tests miss

## License

This repository is part of a Master's thesis at University of Oslo.

**Data:** Test results and analysis available for academic use with attribution.
**Code:** Test scripts provided for transparency and methodology documentation.

## Contact

**Andreas Klæboe**
Master's Student, Informatics
University of Oslo
[Contact information]

**Supervisors:**
- Shaukat Ali (shaukat@simula.no) - Primary supervisor
- Tor Skeie (tskeie@ifi.uio.no) - Co-supervisor
