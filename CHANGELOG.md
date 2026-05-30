# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [Unreleased]

### Added
- Initial public reference release
- Full migration from monolithic f-string templates to Jinja2 + partials
- External CSS and JavaScript assets
- Mobile-responsive interface using Tailwind + media queries
- Multiple FFmpeg encoding profiles (including legacy G.711 μ-law)
- "Play as Transmitted" audio simulation with horn-appropriate EQ
- Calendar-based scheduling with 400-day lookahead
- Improved database migrations and time normalization
- Documentation folder with deployment and multicast notes
- SECURITY.md, CONTRIBUTING.md, and .gitattributes

### Changed
- Default zones are now generic placeholders (users must configure their own multicast addresses)
- Removed organization-specific branding, logos, and audio files from the public version
- README completely rewritten for a reference implementation audience

## [0.1.0] - 2026-05-30

- Initial commit of the sanitized public version of the Bell System application.