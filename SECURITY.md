# Security Policy

## Local-First Design

`claude-shorts-skill` (`minimal-shorts`) processes all video, audio, transcripts, and Xtrox review sessions **100% locally** on your machine using FFmpeg, Pillow, NumPy, and `faster-whisper`. The offline `xtrox/plan-review.html` and `assets/gallery.html` interfaces make zero external network requests.

## Supported Versions

| Version | Supported |
|---|---|
| `1.0.x` | Yes |
| `< 1.0` | No |

## Reporting a Vulnerability

Please report security issues (for example, shell/filter-graph injection via crafted filenames or DOM XSS in offline HTML viewers) privately via [GitHub Security Advisories](https://github.com/Artreeus/claude-shorts-skill/security/advisories/new) rather than opening a public issue. We aim to acknowledge reports within 48 hours.
