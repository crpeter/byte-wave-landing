# IndexNow notifications

After the built-in **pages build and deployment** workflow succeeds on `main`,
**Notify IndexNow** submits changed canonical URLs to Bing. No Bing login,
paid plugin, or repository secret is required. The generated ownership key is
intentionally served as a public root-level text file.

The first successful submission includes the four refreshed Muse guides and
their four blog indexes, plus any pages changed since the configured baseline.
Later submissions compare the deployed Git revision with the last successfully
submitted revision. Source edits work even when two edits share the same
`lastmod` date. Additions, deletions, permalink changes, and pages becoming
`noindex` are included. Unchanged pages are not routinely resubmitted.

Blog-card changes target the affected article and language's blog index.
Homepage-preview data targets that language's homepage. Other shared language
data conservatively notifies that language's pages; shared layout, include,
CSS, JavaScript, configuration, robots, or sitemap edits can notify all pages.
Replacing a media binary alone is not a page-source change; update its page or
data reference as part of that publication.

## Operation and recovery

- The workflow runs only after successful production deployment, never from a
  PR. Its separate PR test job makes no live submissions.
- It checks that the deployed key file matches before submitting. URLs are
  deduplicated and sent in batches of at most 10,000.
- The Actions summary and `indexnow-state` artifact contain the URL list and
  HTTP receipts. `200` means received; `202` means received with ownership
  verification pending. Neither response guarantees crawling or indexing.
- The checkpoint advances only after every batch is received. A failed request
  can be retried with **Actions → Notify IndexNow → Run workflow → main** once
  that revision is deployed. Subsequent deployments also retry outstanding
  changes. A partially accepted batch may be sent again on retry.
- A late event for an older deployment fails without submitting or advancing
  the checkpoint. This avoids announcing an obsolete deployment.
- Checkpoints are retained for 90 days. If none remains, the workflow compares
  against the installation baseline and repeats the initial URLs. This may
  repeat older change notifications, but avoids silently dropping changes.
- Read submission activity in Bing Webmaster Tools under **IndexNow**.

Local preview, with no requests to Bing or the live site:

```sh
python3 -m pip install PyYAML==6.0.3
python3 scripts/test_indexnow.py
python3 scripts/indexnow.py --dry-run
# Compare two specific full commit SHAs without the initial eight URLs:
python3 scripts/indexnow.py --dry-run --base BEFORE_SHA --revision AFTER_SHA
```

The script can fetch missing Git commits from the public repository during a
dry run. Sparse checkout avoids downloading the site's video library. GitHub
checks and deployments run in the background; no polling is needed.

References: [IndexNow protocol](https://www.indexnow.org/documentation) and
[GitHub workflow_run events](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run).
