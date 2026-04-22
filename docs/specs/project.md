# Project Specification: Core Web Vitals Tracker

## Overview
This project is a Python utility designed to take a list of target URLs and calculate modern web performance metrics (Core Web Vitals). The collected data will be automatically exported to a CSV file stored in a local `data/` directory for further analysis.

## Target Metrics
The tool will capture the following modern performance measures:
- **TTFB (Time to First Byte):** Measures server response time.
- **LCP (Largest Contentful Paint):** Measures loading performance (when the largest text or image is painted).
- **CLS (Cumulative Layout Shift):** Measures visual stability (unexpected layout shifts).
- **INP (Interaction to Next Paint):** Measures responsiveness to user interactions. 
- **FCP (First Contentful Paint):** *Recommended addition.* Measures when the first piece of DOM content is rendered.
- **TBT (Total Blocking Time):** *Recommended addition.* Measures load responsiveness. This is crucial for synthetic (lab) testing, as INP relies on real user interactions.

## Core Workflows
1. **Input:** Read a list of URLs (e.g., from a flat text file or hardcoded list).
2. **Processing:** Iterate through the URLs and query performance metrics.
3. **Output:** Generate a timestamped CSV file in the `data/` folder containing the results.

## Technical Approach Considerations
Because metrics like LCP, CLS, and INP require a full browser rendering engine (and cannot be fetched via simple HTTP requests like `requests` or `httpx`), the project should utilize one of the following approaches:
- **Option A (Recommended): Google PageSpeed Insights API.** Easiest to implement. It can return both real-world field data (CrUX) for INP/LCP/CLS and synthetic lab data (Lighthouse) in a single API call.
- **Option B: Playwright + Lighthouse.** Runs a local headless browser. Great for testing internal or local URLs that the Google API cannot reach.

## Output Schema (CSV)
The output file (e.g., `data/timings_YYYYMMDD_HHMMSS.csv`) should contain the following columns:
- `timestamp`: Time the test was run.
- `url`: The target URL.
- `ttfb_ms`: Time to First Byte in milliseconds.
- `fcp_ms`: First Contentful Paint in milliseconds.
- `lcp_ms`: Largest Contentful Paint in milliseconds.
- `cls_score`: Cumulative Layout Shift score.
- `inp_ms`: Interaction to Next Paint in milliseconds (if available).
- `tbt_ms`: Total Blocking Time in milliseconds.
