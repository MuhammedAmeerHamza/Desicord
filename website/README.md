# Desicord Website

This folder contains the PHP website and dashboard for Desicord. It is separate from the Python Discord bot in the repository root.

## Hosting target
- Domain: https://desicord.unaux.com (enable and verify HTTPS before OAuth setup)
- Hosting: ProFreeHost
- Document root: htdocs
- Database: existing MySQL database on the hosting account
- Bot runtime: existing Python bot on FadeHost

## Planned architecture
- PHP 8-compatible server-rendered pages and JSON endpoints
- MySQL with PDO and prepared statements
- Discord OAuth2 Authorization Code flow; validate state and verify the user's guild permissions server-side
- Session cookies marked Secure, HttpOnly and SameSite=Lax when HTTPS is active
- Per-guild settings stored in MySQL
- Bot reads settings from authenticated API endpoints using a separate shared API secret stored only in server environment/configuration
- Manual payment submissions with pending/approved/rejected states; admin approval required before entitlements change
- Plan entitlements enforced on the server, never only in browser JavaScript

## Planned phases
1. Public landing page and shared responsive styling
2. Secure configuration, database schema and health check
3. Discord OAuth2 login and eligible server list
4. Guild dashboard and settings editor
5. Bot-to-dashboard API integration
6. Free / Pro / Premium plan entitlements
7. Manual payment submission and admin review
8. Admin panel, audit logs, testing and deployment

## Security rules
- Never commit Discord bot tokens, OAuth client secrets, database passwords, or API secrets.
- Keep private configuration outside the public web root when the host permits; otherwise deny direct access using server configuration and verify it.
- Do not accept a guild ID from the browser without rechecking the user's Discord permissions.
- Do not activate paid features from a client-side claim or unverified screenshot.
- Validate and limit uploaded images; store uploads outside executable PHP paths where possible.

## Current status
Phase 1 scaffold. Authentication, live guild counts, payment processing and dashboard controls are not implemented yet.
