"""
CrowdSafe Engine - Social Media Virality Surge Predictor
Analyzes social media posts to predict crowd surge from viral content.
"""

import json
import os
import time
from datetime import datetime

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from crowdsafe.utils.mock_data import generate_mock_social_posts

console = Console()

CELEBRITY_WATCHLIST = ["@BCCI", "@celebrity_influencer", "@virat.kohli", "@rohitsharma45"]


def calculate_engagement_rate(post):
    """Calculate engagement rate from post metrics."""
    reach = post.get("reach", 0)
    if reach == 0:
        return 0
    interactions = post.get("retweet_count", 0) + post.get("likes", 0)
    return (interactions / reach) * 100


def calculate_virality(post):
    """
    Calculate virality score for a social media post.

    Formula:
      virality = (reach * 0.4) + (retweet_count * 0.4) + (engagement_rate * 0.2) + (50 if celebrity else 0)
    Normalized to 0-100.
    """
    reach = post.get("reach", 0)
    retweets = post.get("retweet_count", 0)
    engagement_rate = calculate_engagement_rate(post)
    is_celebrity = post.get("is_celebrity", False)

    raw_score = (reach * 0.4) + (retweets * 0.4) + (engagement_rate * 0.2) + (50 if is_celebrity else 0)

    max_possible = (5000000 * 0.4) + (100000 * 0.4) + (100 * 0.2) + 50
    normalized = min(100, (raw_score / max_possible) * 100)

    if post.get("username", "") in CELEBRITY_WATCHLIST:
        normalized = min(100, normalized + 30)

    return round(normalized, 1)


def estimate_crowd_surge(virality):
    """Estimate additional crowd surge based on virality score."""
    if virality > 70:
        return int((virality / 100) * 50000)
    return 0


def detect_fake_posts(post):
    """Flag posts where is_verified=False but claims to be official organizer."""
    if not post.get("is_verified", True) and post.get("claimed_organizer", False):
        return True
    return False


def analyze_post(post):
    """Analyze a single social media post and return analysis dict."""
    virality = calculate_virality(post)
    surge = estimate_crowd_surge(virality)
    is_fake = detect_fake_posts(post)
    engagement_rate = calculate_engagement_rate(post)

    return {
        "post_id": post.get("post_id", ""),
        "platform": post.get("platform", ""),
        "username": post.get("username", ""),
        "hashtags": post.get("hashtags", []),
        "reach": post.get("reach", 0),
        "virality": virality,
        "estimated_surge": surge,
        "engagement_rate": round(engagement_rate, 2),
        "is_celebrity": post.get("is_celebrity", False),
        "is_fake": is_fake,
        "linked_event": post.get("linked_event", ""),
    }


def run_social_surge_analysis(posts=None, simulate_realtime=False):
    """
    Run social media surge analysis on a list of posts.

    Args:
        posts: Optional list of post dicts. Uses mock data if None.
        simulate_realtime: If True, process posts with delays to simulate a live feed.

    Returns:
        List of analysis results.
    """
    if posts is None:
        posts = generate_mock_social_posts()

    sorted_posts = sorted(posts, key=lambda p: p.get("timestamp", ""))
    results = []

    console.print("\n[bold cyan]=== CrowdSafe Social Media Surge Predictor ===[/bold cyan]\n")

    for post in sorted_posts:
        analysis = analyze_post(post)
        results.append(analysis)

        ts = post.get("timestamp", "unknown")
        platform = post.get("platform", "")
        username = post.get("username", "")
        hashtags = " ".join(post.get("hashtags", []))

        console.print(f"[dim][{ts}] {platform} - {username}[/dim]")
        console.print(f"  Hashtags: {hashtags}")
        console.print(f"  Reach: {analysis['reach']:,} | Engagement: {analysis['engagement_rate']}%")
        console.print(f"  Virality Score: [bold]{analysis['virality']:.1f}/100[/bold]")

        if analysis["virality"] > 70:
            surge = analysis["estimated_surge"]
            alert = Panel(
                Text(
                    f"[bold red]POST ALERT[/bold red]: '{hashtags}' reaching {analysis['reach']:,} people\n"
                    f"Estimated additional crowd surge: [bold]+{surge:,}[/bold]\n"
                    f"Immediate coordination required",
                    style="red",
                ),
                title="[bold red]SURGE ALERT[/bold red]",
                border_style="red",
            )
            console.print(alert)

        if analysis["is_fake"]:
            fake_panel = Panel(
                Text(
                    f"[bold yellow]FAKE POST DETECTED[/bold yellow]\n"
                    f"User: {username}\n"
                    f"Claims to be official organizer but is NOT verified.\n"
                    f"Risk: May cause uncoordinated crowd movement.",
                    style="yellow",
                ),
                title="[bold yellow]INTEGRITY ALERT[/bold yellow]",
                border_style="yellow",
            )
            console.print(fake_panel)

        console.print("")

        if simulate_realtime:
            time.sleep(0.5)

    summary_table = Table(title="Social Media Analysis Summary", show_header=True, header_style="bold cyan")
    summary_table.add_column("Post ID")
    summary_table.add_column("Platform")
    summary_table.add_column("Username")
    summary_table.add_column("Virality", justify="right")
    summary_table.add_column("Est. Surge", justify="right")
    summary_table.add_column("Fake?", justify="center")

    for r in results:
        fake_str = "[red]YES[/red]" if r["is_fake"] else "[green]No[/green]"
        surge_str = f"+{r['estimated_surge']:,}" if r["estimated_surge"] > 0 else "-"
        summary_table.add_row(
            r["post_id"],
            r["platform"],
            r["username"],
            f"{r['virality']:.1f}",
            surge_str,
            fake_str,
        )

    console.print(summary_table)

    total_surge = sum(r["estimated_surge"] for r in results)
    console.print(f"\n[bold]Total Estimated Crowd Surge: +{total_surge:,} people[/bold]\n")

    return results


if __name__ == "__main__":
    run_social_surge_analysis(simulate_realtime=True)
