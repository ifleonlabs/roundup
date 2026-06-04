# Security

## Reporting a vulnerability

Please report security issues privately via a [GitHub security advisory](https://github.com/ifleonlabs/roundup/security/advisories/new) rather than a public issue.

## Notes

roundup is a **single-user, local tool** with no authentication — run it on your own machine or behind your own access control.

- **SSRF awareness.** roundup fetches the source URLs you configure. Only add sources you trust; if you expose roundup to others, restrict which hosts can be fetched (e.g. via an egress proxy/allowlist), since a configured URL could point at internal addresses.
- **Security headers** on every response: `Content-Security-Policy` (self + Google Fonts only), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Strict-Transport-Security`.
- **Outbound fetches go through apikit** with a timeout and bounded retries; one failing feed is isolated and never breaks a refresh.
- **No secrets in the repo.** `.env` is gitignored; `.env.example` documents the variables.
- **Health endpoint** `/api/health` for container/orchestrator probes.

## Automated scanning (CI)

On every push/PR, GitHub Actions runs **pip-audit** + **bandit** (Python), **npm audit** (frontend), and **CodeQL** (Python + JS/TS). **Dependabot** opens dependency-update PRs.

## Deployment notes

- There is no auth — if you expose it beyond localhost, put it behind a reverse proxy with authentication and TLS (the HSTS header assumes HTTPS).
