# GitHub Publish Notes

## Repository Description

Local-first AI source scanner plus LaunchMath, a SwiftUI paid-app break-even calculator for indie developers.

## Suggested Topics

- swiftui
- ios
- indie-dev
- app-store
- paid-apps
- break-even
- sqlite
- rss
- agent-skills
- codex

## Suggested Short README Intro

This repo contains two experiments:

1. A lightweight AI source scanning workflow with RSS/Atom/arXiv ingestion, SQLite storage, scoring, daily Markdown reports, local JSON API, and Agent Skill docs.
2. LaunchMath, an offline SwiftUI iOS utility that calculates how many paid App Store downloads are needed to recover fixed costs such as the USD 99 Apple Developer Program fee.

Both are local-first and dependency-light.

## Publish Steps

If terminal GitHub requests reset during TLS handshake, use the macOS system proxy for GitHub CLI commands:

```bash
HTTPS_PROXY=http://127.0.0.1:9674 HTTP_PROXY=http://127.0.0.1:9674 gh auth status
```

If authentication is missing, use official GitHub CLI device-code auth:

```bash
printf 'Y\n' | HTTPS_PROXY=http://127.0.0.1:9674 HTTP_PROXY=http://127.0.0.1:9674 \
gh auth login --hostname github.com --web --git-protocol https
```

Then create and push a repository:

```bash
git add .
git commit -m "Initial open source project"
HTTPS_PROXY=http://127.0.0.1:9674 HTTP_PROXY=http://127.0.0.1:9674 \
gh repo create xinyuan-scan-launchmath --public --source=. --remote=origin --push
```

If the repo already exists:

```bash
git remote add origin https://github.com/YOUR_ACCOUNT/xinyuan-scan-launchmath.git
git push -u origin master
```

## Do Not Publish

Before pushing, verify that no private data was accidentally added:

```bash
git status --short
git diff --cached --stat
git diff --cached
```

The app should stay offline and privacy-preserving unless the product direction changes deliberately.
