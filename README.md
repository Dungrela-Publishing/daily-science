# Daily Science News App RSS Feed Registry

This repository stores the public `feeds.json` manifest used by our [Daily Science news app](https://play.google.com/store/apps/details?id=com.daily.science) to discover and display articles from approved publishers. Maintaining this list on GitHub keeps the approval process transparent and gives every publisher a verifiable pull request history.

## Get the App

**[Download Daily Science on Google Play](https://play.google.com/store/apps/details?id=com.daily.science)**

Publishers can also submit or remove a feed from inside the app, after logging in and verifying website ownership.

## How It Works

1. Publishers submit their RSS or Atom feed by opening a pull request that edits `feeds.json`.
2. Maintainers review the feed for scientific credibility, technical validity, and HTTPS compliance.
3. Once merged, the app fetches the updated `feeds.json` file and begins displaying excerpts with canonical links back to the originating website.

Requests sent from the app arrive as pull requests that add a file in `requests/`. Merging one updates `feeds.json` automatically.

## File Structure

- `feeds.json` — The active manifest fetched by the app.
- `README.md` — Submission rules, schema reference, and review guidelines.

## Submission Requirements

Before opening a pull request, confirm that your publication meets these criteria:

- **HTTPS only:** Both `website_url` and `feed_url` must use `https://`.
- **Logo (optional):** Provide a direct `https://` link to a square `1:1` icon (`256×256 px` recommended, `JPG`, `PNG`, `WebP`, or `AVIF`, under 50 KB) hosted on your own domain.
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
  "website_url": "https://observatory.example.org/",
  "logo_url": "https://observatory.example.org/logo.png",
  "feed_url": "https://observatory.example.org/rss.xml",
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
```
> **Note:** Leave `approved_at` as the submission date and `pr_number` as `0`. Maintainers will update those values when merging your pull request.
 
## Website Ownership (app submissions)

The app shows each account a code. Put it in `https://your-site/.well-known/daily-science.txt`, or add `<meta name="daily-science" content="YOUR-CODE">` to your homepage `<head>`. The feed must be on the same domain or be linked from the homepage. Requests that fail this check are marked `[UNVERIFIED]`.

A feed can be listed only once (`www`, a trailing slash and capitals in the domain are ignored). To update a listed feed from the app, verify the same website and send it again with the new details.

## Field Reference

| Field | Description |
| --- | --- |
| `id` | Unique lowercase slug for the publication. |
| `name` | Public display name shown in the app. |
| `website_url` | Homepage URL of the publication (`https://`). |
| `logo_url` | Optional direct `https://` URL to a square (`256×256 px`) publisher icon in `JPG`, `PNG`, `WebP`, or `AVIF` format. |
| `feed_url` | Direct URL to the RSS 2.0 or Atom XML feed (`https://`). |
| `feed_type` | Either `rss2` or `atom`. |
| `status` | `active`, `paused`, or `deprecated`. |
| `categories` | One or more values from the approved category list below. |
| `language` | ISO 639-1 two-letter language code (e.g., `en`). |
| `country` | ISO 3166-1 alpha-2 country code (e.g., `PK`, `US`). |
| `submission.submitted_by` | GitHub username or organization handle of the submitter. |
| `ingestion.poll_interval_minutes` | Suggested polling frequency in minutes. |
| `ingestion.max_items_per_fetch` | Maximum articles pulled per sync cycle. |
| `ingestion.allow_full_text_scrape` | Set to `false` to display feed excerpts only. |
| `ingestion.require_canonical_link` | `true` adds a link to the original article under the full text. Excerpts always link back. |

## Approved Categories

Use only values from this list in the `categories` array:

* Astronomy
* Biology
* Biotechnology
* Chemistry
* Earth Science
* Ecology
* Environmental Science
* General Science
* Genetics
* Health
* Marine Science
* Mathematics
* Medicine
* Physics
* Psychology
* Space Science
* Technology
* Urban Studies

## Updating or Removing a Feed

* **To change a URL or metadata:** Open a pull request updating your existing entry in `feeds.json`.
* **To pause or retire a feed:** Open a pull request changing `status` to `paused` or `deprecated`. Avoid deleting entries directly so the repository retains its audit history.

## Privacy Policy for Contributors

Everything committed to this repository is public and indexed. Do not commit personal email addresses, phone numbers, API keys, or private publisher notes. If you need to share a verification or takedown contact privately, reach out via the contact details listed on our main website.
