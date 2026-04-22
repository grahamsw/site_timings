import os
import csv
import asyncio
import re
from datetime import datetime
from typing import List, Dict, Any, Optional

import httpx
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.progress import Progress

# Load environment variables
load_dotenv()

API_KEY = os.getenv("PAGESPEED_API_KEY")
API_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

console = Console()

class CoreWebVitalsTracker:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.results_dir = "data"
        os.makedirs(self.results_dir, exist_ok=True)

    async def fetch_metrics(self, client: httpx.AsyncClient, url: str) -> Dict[str, Any]:
        """Fetches the page title and PageSpeed Insights data for a single URL."""
        # 1. Fetch the actual page to get the title
        title = "Unknown"
        try:
            page_resp = await client.get(url, timeout=15.0, follow_redirects=True)
            match = re.search(r'<title[^>]*>(.*?)</title>', page_resp.text, re.IGNORECASE | re.DOTALL)
            if match:
                # Clean up newlines or excessive whitespace in the title
                title = re.sub(r'\s+', ' ', match.group(1).strip())
            else:
                title = "No Title Found"
        except Exception as e:
            title = f"Error fetching title: {str(e)}"

        # 2. Fetch the Core Web Vitals via PageSpeed Insights
        params = {
            "url": url,
            "category": "PERFORMANCE",
            "strategy": "mobile",  # Core Web Vitals are mobile-first
        }
        if self.api_key:
            params["key"] = self.api_key

        try:
            response = await client.get(API_URL, params=params, timeout=60.0)
            response.raise_for_status()
            data = response.json()
            
            # Extract metrics from Lighthouse Audit data
            audits = data.get("lighthouseResult", {}).get("audits", {})
            
            metrics = {
                "timestamp": datetime.now().isoformat(),
                "url": url,
                "title": title,
                "ttfb_ms": audits.get("server-response-time", {}).get("numericValue"),
                "fcp_ms": audits.get("first-contentful-paint", {}).get("numericValue"),
                "lcp_ms": audits.get("largest-contentful-paint", {}).get("numericValue"),
                "cls_score": audits.get("cumulative-layout-shift", {}).get("numericValue"),
                "tbt_ms": audits.get("total-blocking-time", {}).get("numericValue"),
                "inp_ms": data.get("loadingExperience", {}).get("metrics", {}).get("INTERACTION_TO_NEXT_PAINT_MS", {}).get("percentile"),
                "status": "success"
            }
            return metrics
        except Exception as e:
            console.print(f"[red]Error fetching metrics for {url}: {str(e)}[/red]")
            return {
                "timestamp": datetime.now().isoformat(),
                "url": url,
                "title": title,
                "status": f"error: {str(e)}"
            }

    def save_to_csv(self, results: List[Dict[str, Any]]):
        """Saves the results to a timestamped CSV file with a descriptive secondary header."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(self.results_dir, f"timings_{timestamp}.csv")
        
        if not results:
            return

        # Define explicit column order
        fieldnames = [
            "timestamp", "url", "title", "ttfb_ms", "fcp_ms", 
            "lcp_ms", "cls_score", "tbt_ms", "inp_ms", "status"
        ]
        
        # Second row explaining acronyms
        descriptions = {
            "timestamp": "Timestamp",
            "url": "URL",
            "title": "Page Title",
            "ttfb_ms": "Time to First Byte (ms)",
            "fcp_ms": "First Contentful Paint (ms)",
            "lcp_ms": "Largest Contentful Paint (ms)",
            "cls_score": "Cumulative Layout Shift",
            "tbt_ms": "Total Blocking Time (ms)",
            "inp_ms": "Interaction to Next Paint (ms)",
            "status": "Run Status"
        }

        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerow(descriptions)
            
            for row in results:
                # Ensure we handle rows that might be missing metrics due to errors
                safe_row = {field: row.get(field, "") for field in fieldnames}
                writer.writerow(safe_row)
        
        console.print(f"\n[green]Results saved to {filename}[/green]")

    async def run(self, urls: List[str]):
        """Main execution loop."""
        results = []
        async with httpx.AsyncClient() as client:
            with Progress() as progress:
                task = progress.add_task("[cyan]Processing URLs...", total=len(urls))
                
                for url in urls:
                    metrics = await self.fetch_metrics(client, url)
                    results.append(metrics)
                    progress.update(task, advance=1)

        self.display_results(results)
        self.save_to_csv(results)

    def display_results(self, results: List[Dict[str, Any]]):
        """Displays results in a rich table."""
        table = Table(title="Core Web Vitals Results")
        table.add_column("URL", style="cyan")
        table.add_column("Title", style="magenta", max_width=30, no_wrap=True, overflow="ellipsis")
        table.add_column("TTFB (ms)", justify="right")
        table.add_column("LCP (ms)", justify="right")
        table.add_column("CLS", justify="right")
        table.add_column("Status", justify="center")

        for r in results:
            table.add_row(
                r["url"],
                r.get("title", "Unknown"),
                f"{r.get('ttfb_ms', 0):.0f}" if r.get("ttfb_ms") else "-",
                f"{r.get('lcp_ms', 0):.0f}" if r.get("lcp_ms") else "-",
                f"{r.get('cls_score', 0):.3f}" if r.get("cls_score") else "-",
                r["status"]
            )
        
        console.print(table)

async def main():
    # Read URLs from file
    try:
        with open("urls.txt", "r") as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        console.print("[red]urls.txt not found. Please create it with one URL per line.[/red]")
        return

    if not urls:
        console.print("[yellow]No URLs found in urls.txt[/yellow]")
        return

    if not API_KEY:
        console.print("[yellow]Warning: PAGESPEED_API_KEY not found in .env. Running without key (limited quota).[/yellow]")

    tracker = CoreWebVitalsTracker(api_key=API_KEY)
    await tracker.run(urls)

if __name__ == "__main__":
    asyncio.run(main())
