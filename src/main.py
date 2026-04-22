import os
import csv
import asyncio
import argparse
from datetime import datetime
from typing import List, Dict, Any

import httpx
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from tracker import CoreWebVitalsTracker

# Load environment variables
load_dotenv()
API_KEY = os.getenv("PAGESPEED_API_KEY")

console = Console()

def save_to_csv(results: List[Dict[str, Any]], out_dir: str, prefix: str):
    """Saves the results to a timestamped CSV file."""
    os.makedirs(out_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = os.path.join(out_dir, f"{prefix}{timestamp}.csv")
    
    if not results:
        return

    fieldnames = [
        "timestamp", "url", "title", "ttfb_ms", "fcp_ms", 
        "lcp_ms", "cls_score", "tbt_ms", "inp_ms", "status"
    ]
    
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
            safe_row = {field: row.get(field, "") for field in fieldnames}
            writer.writerow(safe_row)
    
    console.print(f"\n[green]Results saved to {filename}[/green]")

def display_table(results: List[Dict[str, Any]]):
    """Displays results in a summary table."""
    table = Table(title="Core Web Vitals Summary")
    table.add_column("URL", style="cyan")
    table.add_column("Title", style="magenta", max_width=30, no_wrap=True, overflow="ellipsis")
    table.add_column("TTFB (ms)", justify="right")
    table.add_column("LCP (ms)", justify="right")
    table.add_column("Status", justify="center")

    for r in results:
        table.add_row(
            r["url"],
            r.get("title", "Unknown"),
            f"{r.get('ttfb_ms', 0):.0f}" if r.get("ttfb_ms") else "-",
            f"{r.get('lcp_ms', 0):.0f}" if r.get("lcp_ms") else "-",
            r["status"]
        )
    console.print(table)

def display_verbose(result: Dict[str, Any]):
    """Displays a single result in a friendly, detailed format."""
    content = (
        f"[bold cyan]URL:[/bold cyan] {result['url']}\n"
        f"[bold magenta]Title:[/bold magenta] {result.get('title', 'Unknown')}\n"
        f"[bold]Status:[/bold] {result['status']}\n"
        "─" * 40 + "\n"
        f"Time to First Byte:      {result.get('ttfb_ms', 0):.0f} ms\n"
        f"First Contentful Paint:  {result.get('fcp_ms', 0):.0f} ms\n"
        f"Largest Contentful Paint:{result.get('lcp_ms', 0):.0f} ms\n"
        f"Cumulative Layout Shift: {result.get('cls_score', 0):.3f}\n"
        f"Total Blocking Time:     {result.get('tbt_ms', 0):.0f} ms\n"
        f"Interaction to Next Paint: {result.get('inp_ms', 0) if result.get('inp_ms') else 'N/A'} ms"
    )
    console.print(Panel(content, title="Performance Details", expand=False))

async def main():
    parser = argparse.ArgumentParser(description="Track Core Web Vitals.")
    parser.add_argument("--url", type=str, help="Single URL to process")
    parser.add_argument("--file", type=str, default="urls.txt", help="File containing URLs (default: urls.txt)")
    parser.add_argument("--limit", type=int, default=5, help="Max concurrent requests (default: 5)")
    parser.add_argument("--out-dir", type=str, default="data", help="Output directory (default: data)")
    parser.add_argument("--prefix", type=str, default="timings_", help="CSV filename prefix (default: timings_)")
    parser.add_argument("--verbose", action="store_true", help="Output detailed results to console")
    
    args = parser.parse_args()

    tracker = CoreWebVitalsTracker(api_key=API_KEY, max_concurrent=args.limit)
    results = []

    if args.url:
        async with httpx.AsyncClient() as client:
            console.print(f"[cyan]Processing single URL: {args.url}...[/cyan]")
            result = await tracker.fetch_metrics(client, args.url)
            results.append(result)
    else:
        try:
            with open(args.file, "r") as f:
                urls = [line.strip() for line in f if line.strip()]
            if not urls:
                console.print(f"[yellow]No URLs found in {args.file}[/yellow]")
                return
            results = await tracker.run_batch(urls)
        except FileNotFoundError:
            console.print(f"[red]File not found: {args.file}[/red]")
            return

    if args.verbose:
        for r in results:
            display_verbose(r)
    else:
        display_table(results)

    save_to_csv(results, args.out_dir, args.prefix)

if __name__ == "__main__":
    asyncio.run(main())
