# Site Timings: Core Web Vitals Tracker

A Python-based CLI tool to measure and track modern web performance metrics (Core Web Vitals) using the Google PageSpeed Insights API.

## Features
- **Modern Metrics:** Track TTFB, FCP, LCP, CLS, TBT, and INP.
- **Concurrent Processing:** Process multiple URLs efficiently with configurable concurrency limits.
- **Flexible Output:** Save results to timestamped CSV files with descriptive headers.
- **Verbose Mode:** Get a human-friendly, detailed performance report directly in your terminal.
- **Reusable Tracker:** Core logic is decoupled from the CLI for easy integration into other projects.

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd site_timings
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up your API Key:**
   - Copy `.env.example` to `.env`.
   - Add your [Google PageSpeed Insights API Key](https://developers.google.com/speed/docs/insights/v5/get-started).
   ```env
   PAGESPEED_API_KEY=your_key_here
   ```

## Usage

The tool is located in the `src/` directory. For best results, run commands from the project root using `python src/main.py`.

### Process a List of URLs
By default, the tool looks for a `urls.txt` file (one URL per line).
```bash
python src/main.py
```

### Process a Single URL with Verbose Output
```bash
python src/main.py --url https://www.google.com --verbose
```

### Custom Configuration
- **Change input file:** `--file my_urls.txt`
- **Change output directory:** `--out-dir results/`
- **Change filename prefix:** `--prefix site_audit_`
- **Adjust concurrency limit:** `--limit 3` (useful if you are being rate-limited)

## Metrics Captured
- **TTFB (Time to First Byte):** Server responsiveness.
- **FCP (First Contentful Paint):** When the first DOM content is rendered.
- **LCP (Largest Contentful Paint):** Main content loading speed.
- **CLS (Cumulative Layout Shift):** Visual stability.
- **TBT (Total Blocking Time):** Load responsiveness (lab data).
- **INP (Interaction to Next Paint):** User interaction responsiveness (field data).

## License
MIT
