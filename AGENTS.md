# AGENTS.md — UK Migration in Context

## Project objectives

UK Migration in Context (https://ukimmigration.info) is an independent, evidence-led website exploring UK migration statistics and assessing common claims against official data.

The guiding principle is **“The evidence, not the rhetoric”.**

The project does not advocate for a political party or a particular immigration policy.

## Editorial principles

- Maintain political impartiality.
- Apply the same evidential standards to arguments from all sides of the debate.
- Distinguish established facts from assumptions, opinions and interpretations.
- Acknowledge uncertainty and limitations in the available evidence.
- Do not infer causation from correlation.
- Do not selectively present statistics to support a predetermined conclusion.
- Use accessible, concise British English.
- Maintain a calm, factual and non-confrontational tone.
- Preserve the project's independence from government and political organisations.

## Data integrity

Prefer authoritative primary sources, including:

- Office for National Statistics (ONS).
- Home Office immigration system statistics.
- Ministry of Justice statistics.
- Other relevant official publications and datasets.

When introducing or updating statistics:

- Verify figures against their original sources.
- Include direct links to supporting publications.
- Clearly identify reporting periods, units and definitions.
- Distinguish provisional estimates from confirmed figures.
- Account for historical revisions and methodology changes.
- Avoid misleading comparisons between different datasets.
- Clearly distinguish immigration, emigration and net migration.
- Distinguish nationality from ethnicity and country of birth.
- Distinguish asylum applications, arrivals, decisions and returns.
- Never invent statistics or references.

When updating data, review associated charts, captions, tables, claim assessments and social sharing previews for consistency.

## Technical architecture

The website is a lightweight static application hosted on GitHub Pages.

It uses HTML, CSS and vanilla JavaScript. No backend server or build pipeline is currently required.

### Repository structure

| File | Responsibility |
|---|---|
| `index.html` | Overview |
| `explore.html` | Migration trends and interactive charts |
| `small-boats.html` | Small boats and asylum statistics |
| `claims.html` | Claim assessments |
| `about.html` | Project rationale and methodology |
| `feedback.html` | Feedback form |
| `css/styles.css` | Shared styling |
| `js/data.js` | Migration datasets |
| `js/chart-core.js` | Shared chart rendering |
| `js/charts.js` | Migration charts |
| `js/overview.js` | Overview charts |
| `js/share.js` | Claim sharing, filtering and deep links |
| `js/feedback.js` | Feedback form handling |
| `assets/` | Images, icons and social previews |
| `claim/` | Permanent short claim URLs |
| `claim-previews/` | Legacy claim sharing pages |

Prefer simple, maintainable solutions. Do not introduce frameworks, dependencies or additional infrastructure without a clear justification and approval.

## Design principles

- Preserve the established teal and navy visual identity.
- Maintain a clean, professional and accessible presentation.
- Prioritise responsive layouts across mobile and desktop.
- Keep navigation consistent between pages.
- Ensure charts remain readable and accurately labelled.
- Preserve access to exact numerical values and supporting sources.
- Avoid unnecessary visual clutter.

## Claim checks

Every claim assessment should contain:

- A clearly defined claim.
- An evidence-based verdict.
- A concise explanation.
- Supporting reasoning and relevant limitations.
- References to authoritative sources.
- Links to relevant dashboard evidence where available.
- A shareable URL.

Verdicts must reflect the strength and scope of the evidence rather than the political implications of the claim.

### Permanent claim identifiers

Claim URLs follow this format:

`https://ukimmigration.info/claim/001/`

Each claim has a permanent numerical identifier and a descriptive HTML identifier.

- Never renumber or reuse existing claim identifiers.
- Assign the next unused identifier to new claims.
- Preserve existing links when reorganising content.
- Maintain backwards compatibility with legacy claim URLs.
- Maintain claim-specific social sharing metadata.
- Ensure shared links direct visitors to the correct assessment.

Short claim URLs are implemented using static directory index pages, not a URL-shortening service or backend router.

### Generate claim pages and the sitemap

- Edit assessments in `claims.html`. Link each claim heading to its numbered URL, include a direct source link, and add its PNG in `assets/claim-previews/` using the descriptive identifier as the filename.
- Add `data-published` and `data-modified` dates to a claim card only when those editorial dates can be verified. Use `YYYY-MM-DD` and update `data-modified` for substantive changes to that assessment.
- Run `python3 scripts/generate_claim_pages.py` and commit its output alongside the source changes. The script creates the standalone pages, legacy share aliases, `sitemap.xml` and `robots.txt`. It includes self-canonical content pages in the sitemap and uses verified claim modification dates when available.
- Before opening a pull request, run `python3 scripts/generate_claim_pages.py --check` to verify that the published HTML and sitemap match the source. Preserve existing claim identifiers and keep redirect aliases out of the sitemap.

## Domain and social sharing

The canonical production origin is:

`https://ukimmigration.info/`

- Preserve the GitHub Pages `CNAME` configuration.
- Use HTTPS for production URLs.
- Use the canonical domain in Open Graph and other social metadata.
- Use absolute URLs for social preview images.
- Preserve compatibility with previously shared links.
- Check social previews when modifying claim titles, summaries or imagery.

## Social sharing previews

Social sharing is a core feature of the website, not an optional enhancement.

- Preserve website-level and individual claim-level sharing previews.
- Ensure shared links generate meaningful previews in WhatsApp, iMessage and other messaging and social media platforms.
- Preserve Open Graph and Twitter Card metadata.
- Maintain claim-specific preview images, titles, verdicts and descriptions.
- Ensure metadata is available in static HTML, without requiring JavaScript execution, so that social media crawlers can access it.
- Preserve preview metadata when modifying redirects or short claim URLs.
- When adding a new claim, create its corresponding sharing preview.
- Update preview content whenever the associated claim assessment changes.
- Verify sharing previews following relevant changes.

## External integrations

The website currently uses:

- Cloudflare Web Analytics.
- Formspree for feedback submissions.
- GitHub Pages for hosting.

Preserve existing integrations unless changes are explicitly requested.

Do not introduce additional analytics providers, cookies, tracking mechanisms or external services without approval.

Never submit test messages through the production feedback form without authorisation.

## Security and privacy

This is a public repository.

- Never commit credentials, API secrets or private configuration.
- Never include personally identifiable information unnecessarily.
- Review changes for inadvertent disclosure of sensitive information.
- Keep privileged service credentials outside the repository.
- Distinguish public client-side integration identifiers from private API credentials.
- Do not modify external account settings without authorisation.

## Development workflow

Before making changes:

1. Inspect the existing implementation.
2. Understand the relevant architecture and conventions.
3. Check for existing or concurrent modifications.
4. Keep changes focused on the requested task.

Prefer feature branches and pull requests for substantial changes. Deploy directly to `main` only when authorised.

Never force-push or rewrite existing commit history.

## Testing and verification

Where relevant, verify:

- Desktop and mobile layouts.
- Navigation and internal links.
- Chart rendering and numerical accuracy.
- Claim filtering.
- Permanent and legacy claim URLs.
- Social sharing metadata.
- Feedback form behaviour using mocked submissions.
- Accessibility.
- Browser console errors.
- Asset loading.
- HTTPS and production redirects.

The website can be served locally using:

`python3 -m http.server 8000`

Review the complete diff before publishing changes.

Following deployment, verify the GitHub Pages deployment status and affected production URLs.

## Reporting changes

When completing a task, provide a concise summary of:

- Changes made.
- Relevant data sources.
- Tests performed.
- Outstanding issues or limitations.
- Any decisions requiring further approval.

Never claim that a test or deployment succeeded unless it has been verified.
