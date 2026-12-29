# Changelog

This file lists the changes in each release of brnosaires.com. Each release section opens with one sentence that states the theme of its release line. The newest section is at the top.

## Unreleased

## 0.1.0 (2026-12-23)

Line 0.1 lets an editor do routine edits in `/admin/` without knowledge of the repository.

### Added

- The editor in `/admin/` lists and edits the pages in `content/pages/`, one folder level deep. A save without a change leaves the file unchanged (#74, PR #140).

### Fixed

- A title or a description that holds a colon no longer shows quotes on the site. The new plugin `front_matter_quotes` removes the pair of quotes that the editor adds (#141, PR #146).
- 30 titles and descriptions with an unquoted colon use a full stop now. The editor can read them (#74, PR #140).
- The 24 monthly milonga pages get fenced and quoted headers. The editor no longer breaks them, and each page serves its meta description again (#64, PR #139).
- The footer headings use the base font. Wrapped card titles no longer touch. The brand column aligns with the other footer columns (#68, PR #142).

### Changed

- `CANVAS.md` describes the product. `ROADMAP.md` holds the release lines and their themes (PR #137).
- `AGENTS.md` tells agents to read `CANVAS.md` and `ROADMAP.md` before a product decision. The plan is the labelled issues (PR #138).
- A merge to `main` is a release. The `release` workflow tags the version in `VERSION` and publishes the version section of this file as the release notes.
