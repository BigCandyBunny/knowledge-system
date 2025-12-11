#!/usr/bin/env python3
"""
Batch download articles from the Medium reading list HTML file.
Uses crawl4ai for browser-based scraping with progress tracking and resumability.

Features:
- Progress tracking via JSON file (survives restarts)
- Configurable batch sizes
- Rate limiting between requests
- Automatic retry on failure
- Uses fit_markdown for cleaner output
"""

import argparse
import asyncio
import json
import re
import time
from datetime import datetime
from pathlib import Path

from bs4 import BeautifulSoup
from crawl4ai import AsyncWebCrawler

# Default paths
DATA_DIR = Path(__file__).parent / "data"
HTML_PATH = DATA_DIR / "downloaded_articles_html" / "*.html"
OUTPUT_DIR = DATA_DIR / "notion_reading_list.html"
PROGRESS_FILE = DATA_DIR / "download_progress.json"


def extract_all_urls(html_path: Path) -> list[dict]:
    """Extract all article URLs and titles from the reading list HTML."""
    with open(html_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    soup = BeautifulSoup(html_content, "html.parser")
    articles = []

    for i, li in enumerate(soup.find_all("li", {"data-field": "post"})):
        anchor = li.find("a")
        if anchor and anchor.get("href"):
            url = anchor["href"]
            title = anchor.get_text(strip=True)
            articles.append(
                {
                    "id": i,
                    "url": url,
                    "title": title,
                }
            )

    return articles


def sanitize_filename(title: str) -> str:
    """Convert title to a safe filename."""
    safe = re.sub(r'[<>:"/\\|?*]', "", title)
    safe = re.sub(r"\s+", "_", safe)
    return safe[:100]


def load_progress(progress_file: Path) -> dict:
    """Load download progress from JSON file."""
    if progress_file.exists():
        with open(progress_file, "r") as f:
            return json.load(f)
    return {
        "completed": [],  # List of completed article IDs
        "failed": [],  # List of {id, url, error, attempts}
        "started_at": None,
        "last_updated": None,
        "stats": {
            "total_downloaded": 0,
            "total_failed": 0,
            "total_bytes": 0,
        },
    }


def save_progress(progress: dict, progress_file: Path):
    """Save download progress to JSON file."""
    progress["last_updated"] = datetime.now().isoformat()
    with open(progress_file, "w") as f:
        json.dump(progress, f, indent=2)


def get_pending_articles(articles: list[dict], progress: dict) -> list[dict]:
    """Get articles that haven't been downloaded yet."""
    completed_ids = set(progress["completed"])
    return [a for a in articles if a["id"] not in completed_ids]


async def download_single_article(
    crawler: AsyncWebCrawler,
    article: dict,
    output_dir: Path,
    delay: float = 2.0,
) -> tuple[bool, str | None, int]:
    """
    Download a single article.
    Returns: (success, error_message, content_length)
    """
    url = article["url"]
    title = article["title"]

    # Rate limiting delay
    await asyncio.sleep(delay)

    try:
        result = await crawler.arun(url=url)

        if result.success:
            # Use fit_markdown for cleaner output (removes boilerplate)
            # crawl4ai 0.7.x: markdown is now an object with .fit_markdown and .raw_markdown
            if hasattr(result.markdown, "fit_markdown"):
                content = result.markdown.fit_markdown or result.markdown.raw_markdown
            else:
                content = result.markdown  # Fallback for older versions

            if not content or len(content.strip()) < 100:
                return False, "Content too short (possibly paywalled)", 0

            md_content = f"# {title}\n\n"
            md_content += f"**Source:** {url}\n\n"
            md_content += f"**Downloaded:** {datetime.now().isoformat()}\n\n"
            md_content += "---\n\n"
            md_content += content

            filename = sanitize_filename(title) + ".md"
            output_path = output_dir / filename

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(md_content)

            return True, None, len(md_content)
        else:
            return False, result.error_message, 0

    except Exception as e:
        return False, str(e), 0


async def download_batch(
    articles: list[dict],
    output_dir: Path,
    progress: dict,
    progress_file: Path,
    delay: float = 2.0,
    max_retries: int = 2,
) -> dict:
    """Download a batch of articles with progress tracking."""

    batch_stats = {"downloaded": 0, "failed": 0, "skipped": 0}

    async with AsyncWebCrawler() as crawler:
        for article in articles:
            article_id = article["id"]
            title = (
                article["title"][:50] + "..."
                if len(article["title"]) > 50
                else article["title"]
            )

            print(f"[{article_id}] {title}")

            # Check if already completed
            if article_id in progress["completed"]:
                print(f"  ⏭️  Already downloaded, skipping")
                batch_stats["skipped"] += 1
                continue

            # Try to download with retries
            success = False
            error = None
            attempts = 0

            for attempt in range(max_retries + 1):
                attempts = attempt + 1
                success, error, content_len = await download_single_article(
                    crawler, article, output_dir, delay
                )

                if success:
                    break
                elif attempt < max_retries:
                    print(f"  ⚠️  Attempt {attempts} failed: {error}, retrying...")
                    await asyncio.sleep(delay * 2)  # Extra delay before retry

            if success:
                print(f"  ✅ Downloaded ({content_len:,} bytes)")
                progress["completed"].append(article_id)
                progress["stats"]["total_downloaded"] += 1
                progress["stats"]["total_bytes"] += content_len
                batch_stats["downloaded"] += 1
            else:
                print(f"  ❌ Failed after {attempts} attempts: {error}")
                # Track failed article
                progress["failed"].append(
                    {
                        "id": article_id,
                        "url": article["url"],
                        "title": article["title"],
                        "error": error,
                        "attempts": attempts,
                        "failed_at": datetime.now().isoformat(),
                    }
                )
                progress["stats"]["total_failed"] += 1
                batch_stats["failed"] += 1

            # Save progress after each article
            save_progress(progress, progress_file)

    return batch_stats


def print_summary(progress: dict, total_articles: int):
    """Print download summary."""
    completed = len(progress["completed"])
    failed = len(progress["failed"])
    remaining = total_articles - completed

    print("\n" + "=" * 50)
    print("DOWNLOAD SUMMARY")
    print("=" * 50)
    print(f"Total articles:     {total_articles:,}")
    print(
        f"Downloaded:         {completed:,} ({100 * completed / total_articles:.1f}%)"
    )
    print(f"Failed:             {failed:,}")
    print(f"Remaining:          {remaining:,}")
    print(f"Total bytes:        {progress['stats']['total_bytes']:,}")

    if progress["started_at"]:
        print(f"Started:            {progress['started_at']}")
    if progress["last_updated"]:
        print(f"Last updated:       {progress['last_updated']}")
    print("=" * 50)


def main():
    parser = argparse.ArgumentParser(
        description="Batch download Medium articles with progress tracking",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python download_articles.py --batch-size 10       # Download 10 articles
  python download_articles.py --batch-size 50       # Download 50 articles  
  python download_articles.py --status              # Show progress status
  python download_articles.py --reset               # Reset progress and start over
  python download_articles.py --list-failed         # Show failed downloads
        """,
    )
    parser.add_argument(
        "--batch-size",
        "-b",
        type=int,
        default=10,
        help="Number of articles to download in this batch (default: 10)",
    )
    parser.add_argument(
        "--delay",
        "-d",
        type=float,
        default=2.0,
        help="Delay between requests in seconds (default: 2.0)",
    )
    parser.add_argument(
        "--status",
        "-s",
        action="store_true",
        help="Show current progress status and exit",
    )
    parser.add_argument(
        "--reset", action="store_true", help="Reset progress and start fresh"
    )
    parser.add_argument(
        "--list-failed", action="store_true", help="List all failed downloads"
    )
    parser.add_argument(
        "--retry-failed", action="store_true", help="Retry only the failed downloads"
    )

    args = parser.parse_args()

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Extract all URLs from HTML
    if not HTML_PATH.exists():
        print(f"Error: HTML file not found: {HTML_PATH}")
        return

    all_articles = extract_all_urls(HTML_PATH)
    total_articles = len(all_articles)
    print(f"Found {total_articles:,} articles in reading list\n")

    # Load or reset progress
    if args.reset:
        if PROGRESS_FILE.exists():
            PROGRESS_FILE.unlink()
        print("Progress reset. Starting fresh.\n")

    progress = load_progress(PROGRESS_FILE)

    # Handle status request
    if args.status:
        print_summary(progress, total_articles)
        return

    # Handle list-failed request
    if args.list_failed:
        if not progress["failed"]:
            print("No failed downloads.")
        else:
            print(f"Failed downloads ({len(progress['failed'])}):\n")
            for f in progress["failed"]:
                print(f"  [{f['id']}] {f['title'][:60]}...")
                print(f"       Error: {f.get('error', 'Unknown')}")
                print()
        return

    # Get pending articles
    if args.retry_failed:
        # Retry failed articles
        failed_ids = {f["id"] for f in progress["failed"]}
        pending = [a for a in all_articles if a["id"] in failed_ids]
        # Clear failed list for retry
        progress["failed"] = [
            f for f in progress["failed"] if f["id"] not in failed_ids
        ]
        print(f"Retrying {len(pending)} failed articles...\n")
    else:
        pending = get_pending_articles(all_articles, progress)

    if not pending:
        print("All articles have been downloaded!")
        print_summary(progress, total_articles)
        return

    # Select batch
    batch = pending[: args.batch_size]

    print(f"Downloading batch of {len(batch)} articles...")
    print(f"(Remaining after this batch: {len(pending) - len(batch)})\n")

    # Initialize started_at if first run
    if not progress["started_at"]:
        progress["started_at"] = datetime.now().isoformat()

    # Download batch
    start_time = time.time()
    batch_stats = asyncio.run(
        download_batch(
            batch, OUTPUT_DIR, progress, PROGRESS_FILE, delay=args.delay, max_retries=2
        )
    )
    elapsed = time.time() - start_time

    # Print batch summary
    print(f"\nBatch complete in {elapsed:.1f}s")
    print(f"  Downloaded: {batch_stats['downloaded']}")
    print(f"  Failed: {batch_stats['failed']}")
    print(f"  Skipped: {batch_stats['skipped']}")

    # Print overall summary
    print_summary(progress, total_articles)


if __name__ == "__main__":
    main()
