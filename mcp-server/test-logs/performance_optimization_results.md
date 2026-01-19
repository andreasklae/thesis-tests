# Agent Performance Optimization Analysis

**Date:** 2026-01-13  
**Branch:** `perf/agent-optimization`

## Executive Summary

The agent system was experiencing slow response times (15-35 seconds). After thorough analysis, the bottleneck was identified as **OpenAI API calls accounting for 97% of total time**. A new two-model architecture was implemented, achieving **54% faster total time** and **77% faster time-to-first-token**.

---

## Problem Analysis

### Initial Performance Baseline

| Test Case | Total Time | Tool Time | OpenAI Time | First Token |
|-----------|------------|-----------|-------------|-------------|
| Simple query | 16.9s | 1.0s | 15.8s | 9.1s |
| Medium query | 27.1s | 0.5s | 26.6s | 14.5s |
| Complex query | 26.5s | 0.4s | 26.1s | 13.9s |
| **Average** | **23.5s** | **0.7s** | **22.9s** | **12.5s** |

**Key Finding:** OpenAI API calls account for **97% of total response time**.

### Time Breakdown Analysis

```
┌─────────────────────────────────────────────────────────────────────┐
│                    CURRENT AGENT TIME BREAKDOWN                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ████████████████████████████████████████████████████████████████   │
│  │                    OpenAI API (97%)                          │   │
│  │  ┌────────┐ ┌────────┐ ┌────────────────────────────────┐   │   │
│  │  │ Call 1 │ │ Call 2 │ │         Call 3 (Stream)        │   │   │
│  │  │  2-4s  │ │  2-4s  │ │          5-15s                 │   │   │
│  │  └────────┘ └────────┘ └────────────────────────────────┘   │   │
│  └──────────────────────────────────────────────────────────────┘   │
│  ██                                                                  │
│  │Tool│ (3%)                                                         │
│  └────┘                                                              │
└─────────────────────────────────────────────────────────────────────┘
```

### Root Cause: Multiple OpenAI Round-Trips

The V1 agent uses a ReAct (Reason-Act) loop:

```
┌──────────────────────────────────────────────────────────────────┐
│                      V1 ARCHITECTURE (Slow)                       │
└──────────────────────────────────────────────────────────────────┘

     User Query
          │
          ▼
    ┌───────────────────┐
    │ OpenAI Call #1    │  ◄── NON-STREAMING
    │ (Tool Selection)  │      2-4 seconds
    │ Model: gpt-4o     │
    └─────────┬─────────┘
              │
              ▼
    ┌───────────────────┐
    │ Execute Tools     │  ◄── FAST (parallel)
    │ (Wikipedia, SNL)  │      0.3-1.5 seconds
    └─────────┬─────────┘
              │
              ▼
    ┌───────────────────┐
    │ OpenAI Call #2    │  ◄── NON-STREAMING  
    │ (Process Results) │      2-4 seconds
    │ May call more     │      + possible loops!
    │ tools...          │
    └─────────┬─────────┘
              │
              ▼ (may loop back)
              │
    ┌───────────────────┐
    │ OpenAI Call #3+   │  ◄── STREAMING
    │ (Final Response)  │      5-15 seconds
    └─────────┬─────────┘
              │
              ▼
         Response

    TOTAL: 15-35 seconds
    First Token: 10-20 seconds
```

---

## Solution: Two-Model Architecture

### V2 Architecture Design

```
┌──────────────────────────────────────────────────────────────────┐
│                      V2 ARCHITECTURE (Fast)                       │
└──────────────────────────────────────────────────────────────────┘

     User Query
          │
          ▼
    ┌───────────────────┐
    │ gpt-4o-mini       │  ◄── FAST MODEL
    │ (Tool Selection)  │      1-2 seconds
    │ Router only       │      No response generation
    └─────────┬─────────┘
              │
              ▼
    ┌───────────────────┐
    │ Execute Tools     │  ◄── PARALLEL
    │ (All at once)     │      0.3-1 seconds
    └─────────┬─────────┘
              │
              ▼
    ┌───────────────────┐
    │ gpt-4o            │  ◄── STREAMING
    │ (Final Response)  │      5-10 seconds
    │ Quality model     │
    └─────────┬─────────┘
              │
              ▼
         Response

    TOTAL: 8-13 seconds
    First Token: 3-5 seconds
```

### Key Differences

| Aspect | V1 (Current) | V2 (New) |
|--------|--------------|----------|
| Tool selection model | gpt-4o | gpt-4o-mini |
| OpenAI calls | 2-4 | 2 |
| Tool rounds | Multiple possible | Single |
| Streaming | Only final response | Throughout |
| First token | 10-20s | 3-5s |

---

## Performance Results

### Head-to-Head Comparison

```
┌─────────────────────────────────────────────────────────────────────┐
│                    PERFORMANCE COMPARISON                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  Total Time (seconds)                                                │
│  ─────────────────────────────────────────────────────────────────  │
│                                                                      │
│  V1: ████████████████████████████████████████████████████  25.6s    │
│  V2: ████████████████████████  11.7s  (-54%)                        │
│                                                                      │
│  Time to First Token                                                 │
│  ─────────────────────────────────────────────────────────────────  │
│                                                                      │
│  V1: ████████████████████████████████████████  16.6s                │
│  V2: █████████  3.7s  (-77%)                                        │
│                                                                      │
└─────────────────────────────────────────────────────────────────────┘
```

### Test Results

| Query | V1 Total | V2 Total | Improvement |
|-------|----------|----------|-------------|
| "Hva er Oslo?" | 25.0s | 10.5s | 58% faster |
| "Fortell om Nidarosdomen" | 26.1s | 12.8s | 51% faster |
| **Average** | **25.6s** | **11.7s** | **54% faster** |

### Quality Comparison

| Metric | V1 | V2 |
|--------|----|----|
| Response length | 1362 chars | 1617 chars |
| Sources extracted | 2 | 3 |
| Markdown formatting | ✓ | ✓ |
| Norwegian language | ✓ | ✓ |

**Quality is maintained or improved** while achieving significant speed gains.

---

## Architecture Diagram

```
                           ┌─────────────────────────────────────────┐
                           │            USER REQUEST                  │
                           │  "Fortell om Nidarosdomen"              │
                           └───────────────┬─────────────────────────┘
                                           │
                    ┌──────────────────────┴──────────────────────┐
                    │                                              │
                    ▼                                              ▼
    ┌───────────────────────────┐              ┌───────────────────────────┐
    │     V1: gpt-4o (slow)     │              │   V2: gpt-4o-mini (fast)  │
    │     "Which tools?"        │              │     "Which tools?"        │
    │         2-4s              │              │         1-2s              │
    └───────────┬───────────────┘              └───────────┬───────────────┘
                │                                          │
                ▼                                          ▼
    ┌───────────────────────────┐              ┌───────────────────────────┐
    │      Tool Execution       │              │      Tool Execution       │
    │   ┌─────┐ ┌─────┐        │              │   ┌─────┐ ┌─────┐        │
    │   │ SNL │ │ Wiki│ 0.5s   │              │   │ SNL │ │ Wiki│ 0.5s   │
    │   └─────┘ └─────┘        │              │   └─────┘ └─────┘        │
    └───────────┬───────────────┘              └───────────┬───────────────┘
                │                                          │
                ▼                                          │
    ┌───────────────────────────┐                          │
    │     V1: gpt-4o            │                          │
    │   "Process results,       │                          │
    │    maybe more tools?"     │                          │
    │         2-4s              │                          │
    └───────────┬───────────────┘                          │
                │ (may loop!)                              │
                ▼                                          ▼
    ┌───────────────────────────┐              ┌───────────────────────────┐
    │     V1: gpt-4o            │              │      V2: gpt-4o           │
    │   Generate Response       │              │   Generate Response       │
    │     (streaming)           │              │     (streaming)           │
    │       5-15s               │              │       5-10s               │
    └───────────┬───────────────┘              └───────────┬───────────────┘
                │                                          │
                ▼                                          ▼
    ┌───────────────────────────┐              ┌───────────────────────────┐
    │     TOTAL: 15-35s         │              │     TOTAL: 8-13s          │
    │  First Token: 10-20s      │              │  First Token: 3-5s        │
    └───────────────────────────┘              └───────────────────────────┘
```

---

## Implementation Details

### New Files

- `src/agent/runner_v2.py` - Two-model architecture implementation

### Key Changes

1. **Router Phase**: Uses `gpt-4o-mini` with a minimal prompt focused only on tool selection
2. **Single Tool Round**: No iterative loops - all tools executed in one batch
3. **Responder Phase**: Uses `gpt-4o` with tool results pre-injected as context

### Configuration

The V2 agent can be enabled by:

```python
# In main.py
from src.agent.runner_v2 import AgentRunnerV2

runner = AgentRunnerV2(api_key)  # Instead of AgentRunner
```

---

## Recommendations

### Immediate Action
1. **Switch to V2 architecture** - 54% faster with maintained quality

### Future Optimizations
1. **Response caching** - Cache common queries (e.g., "Hva er Oslo?")
2. **Tool result caching** - Already implemented, but can be extended
3. **Model fine-tuning** - Fine-tune mini model for better tool selection
4. **Streaming router** - Stream tool selection for even faster perceived start

### Trade-offs to Consider
- V2 cannot handle complex multi-round reasoning
- V2 uses slightly more API calls in some cases (router + responder)
- Cost is similar (mini is 15x cheaper, offsetting the extra call)

---

## Conclusion

The two-model architecture successfully addresses the performance bottleneck:

| Metric | Before | After | Change |
|--------|--------|-------|--------|
| Total time | 25.6s | 11.7s | **-54%** |
| First token | 16.6s | 3.7s | **-77%** |
| Quality | Good | Good | **Maintained** |

The improvement in **time-to-first-token** (77% faster) significantly improves perceived performance, making the agent feel much more responsive to users.
