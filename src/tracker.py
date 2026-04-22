import os
import asyncio
import re
from datetime import datetime
from typing import List, Dict, Any, Optional

import httpx
from rich.console import Console
from rich.progress import Progress

console = Console()

class CoreWebVitalsTracker:
    def __init__(self, api_key: Optional[str] = None, max_concurrent: int = 5):
        self.api_key = api_key
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.api_url = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"

    async def fetch_metrics_with_semaphore(self, client: httpx.AsyncClient, url: str) -> Dict[str, Any]:
        """Wrapper to fetch metrics while respecting the concurrency limit."""
        async with self.semaphore:
            return await self.fetch_metrics(client, url)

    async def fetch_metrics(self, client: httpx.AsyncClient, url: str) -> Dict[str, Any]:
        """Fetches the page title and PageSpeed Insights data for a single URL."""
        # 1. Fetch the actual page to get the title
        title = "Unknown"
        try:
            page_resp = await client.get(url, timeout=15.0, follow_redirects=True)
            match = re.search(r'<title[^>]*>(.*?)</title>', page_resp.text, re.IGNORECASE | re.DOTALL)
            if match:
                title = re.sub(r'\s+', ' ', match.group(1).strip())
            else:
                title = "No Title Found"
        except Exception as e:
            title = f"Error fetching title: {str(e)}"

        # 2. Fetch the Core Web Vitals via PageSpeed Insights
        params = {
            "url": url,
            "category": "PERFORMANCE",
            "strategy": "mobile",
        }
        if self.api_key:
            params["key"] = self.api_key

        try:
            response = await client.get(self.api_url, params=params, timeout=120.0)
            response.raise_for_status()
            data = response.json()
            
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
            return {
                "timestamp": datetime.now().isoformat(),
                "url": url,
                "title": title,
                "status": f"error: {str(e)}"
            }

    async def run_batch(self, urls: List[str]) -> List[Dict[str, Any]]:
        """Executes metrics collection for a list of URLs concurrently."""
        results = []
        async with httpx.AsyncClient() as client:
            with Progress() as progress:
                task = progress.add_task(f"[cyan]Processing {len(urls)} URLs...", total=len(urls))
                coroutines = [self.fetch_metrics_with_semaphore(client, url) for url in urls]
                
                for future in asyncio.as_completed(coroutines):
                    metrics = await future
                    results.append(metrics)
                    progress.update(task, advance=1)
        return results
