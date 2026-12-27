# Science News RSS Feed Registry

This repository stores the public `feeds.json` manifest used by our science news app to discover and display articles from approved publishers. Maintaining this list on GitHub keeps the approval process transparent and gives every publisher a verifiable pull request history.

## How It Works

1. Publishers submit their RSS or Atom feed by opening a pull request that edits `feeds.json`.
2. Maintainers review the feed for scientific credibility, technical validity, and HTTPS compliance.
3. Once merged, the app fetches the updated `feeds.json` file and begins displaying excerpts with canonical links back to the originating website.

## File Structure

- `feeds.json` — The active manifest fetched by the app.
- `README.md` — Submission rules, schema reference, and review guidelines.

## Submission Requirements

Before opening a pull request, confirm that your publication meets these criteria:

- **HTTPS only:** Both `website_url` and `feed_url` must use `https://`.
- **Valid feed format:** Supports RSS 2.0 (`rss2`) or Atom (`atom`).
- **Original science reporting:** Feeds should focus on science, health, medicine, or technology news.
- **No personal emails:** Do **not** include personal email addresses in `feeds.json`. Use your GitHub username in `submitted_by` instead. Private contact details, if needed for verification, are handled outside this repository.
- **Unique slug:** The `id` field must be lowercase, alphanumeric, hyphenated, and unique.

## Example Entry

Add your publication to the `feeds` array in `feeds.json` following this structure:

```json
{
  "id": "example-observatory",
  "name": "Example Observatory Dispatch",
  "website_url": "[https://observatory.example.org/](https://observatory.example.org/)",
  "feed_url": "[https://observatory.example.org/rss.xml](https://observatory.example.org/rss.xml)",
  "feed_type": "atom",
  "status": "active",
  "categories": [
    "Astronomy",
    "Physics",
    "Space Science"
  ],
  "language": "en",
  "country": "US",
  "submission": {
    "submitted_by": "your-github-username",
    "approved_at": "2026-12-27T00:00:00Z",
    "pr_number": 0
  },
  "ingestion": {
    "poll_interval_minutes": 60,
    "max_items_per_fetch": 15,
    "allow_full_text_scrape": false,
    "require_canonical_link": true
  }
}
