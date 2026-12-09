# Desicord Server Dashboard — Sapphire-Inspired Functional Blueprint

This document is an implementation blueprint for Desicord. It describes publicly observable feature categories and expected workflows of established Discord management bots such as Sapphire. It is not Sapphire's private source code, internal architecture, or a claim of affiliation.

## Product principles

1. **Guild isolation:** every setting, record, notification subscription, scheduled task and moderation case is scoped by Discord guild ID.
2. **Authorization on every request:** never rely on hiding a server in the browser. Re-check the OAuth user's guild membership and Administrator/Manage Server permission for every guild API call.
3. **Real controls only:** a UI control is enabled only when a persisted backend setting and bot handler exist. Unsupported features are labelled unavailable, not preview.
4. **Least privilege:** request only OAuth scopes and Discord bot permissions needed by enabled features.
5. **Resource-aware:** one bot process, SQLite, bounded queues, event-driven handlers and conservative polling. No busy loops.
6. **Auditable moderation:** record moderator, target, action, reason, timestamp and outcome without retaining message content unnecessarily.
7. **Fail safely:** invalid configuration, missing permissions or API outages must not silently report success.

## Dashboard information architecture

### 1. Overview
- Guild identity, bot connection and required-permission status.
- Live member, role, text-channel and voice-channel counts where Discord supplies them.
- Module status derived from saved settings and bot capability checks.
- Recent moderation events and service health.

### 2. Moderation
- Ban, unban, kick, timeout/untimeout and message purge.
- Warning records and case history.
- Optional moderator role restrictions and log destination.
- Reason fields, confirmation for destructive actions, permission and role-hierarchy checks.
- Safe handling for missing Manage Messages, Moderate Members, Kick Members or Ban Members permissions.

### 3. Auto Moderation
- Repeated-message and message-burst detection with per-member/per-guild windows.
- Discord invite filtering, configurable blocked phrases, excessive mentions and optional link rules.
- Configurable action: delete, warn, timeout; thresholds, exemptions for roles/channels and cooldowns.
- Never apply a rule to bots, webhooks, exempt channels or configured trusted roles.
- Avoid storing full message contents; store a short rule identifier and action record.

### 4. Welcome and goodbye
- Independent enable switches for join and leave messages.
- Separate destination channels and templates.
- Supported placeholders: {user}, {username}, {server}, {member_count}.
- Optional direct message, subject to Discord privacy settings and DM availability.
- Preview and validation before saving.

### 5. Roles
- Join auto-role, optional delay and multiple roles.
- Role assignment must respect Manage Roles and bot role hierarchy.
- Reaction/button/dropdown roles with message, channel, role and exclusive-group configuration.
- Remove-on-leave and role cleanup policies.
- Never grant Administrator or managed/integration roles automatically.

### 6. Logging
- Configurable log channel and event toggles.
- Member join/leave, message delete/edit (content logging opt-in and privacy notice), nickname changes, role changes, channel changes, bans and moderation actions.
- Avoid logging secrets, OAuth tokens or private message content.

### 7. Leveling and rewards
- Per-guild enable switch, XP range and cooldown with safe bounds.
- Per-guild ignored channels/roles and level-up destination/template.
- Per-level role rewards, duplicate prevention and role hierarchy checks.
- Existing XP records and /rank, /leaderboard commands must be preserved.

### 8. Social and creator notifications
- Each subscription stores provider, creator/channel identifier, destination guild/channel, enabled state and last-delivered item ID.
- YouTube: public channel RSS feed polling is suitable for new-upload notices; deduplicate by video ID.
- Twitch: live notifications require Twitch application credentials and API token handling.
- Instagram and TikTok: do not promise arbitrary public-handle monitoring. Use only permitted official APIs or a supported provider with explicit credentials and terms compliance. No scraping or credential collection.
- Per-subscription polling interval, backoff, error status and duplicate suppression.

### 9. Scheduled messages
- One-time and recurring schedules, timezone, destination channel, message, next-run timestamp and owner.
- Validate channel access; bounded scheduler; idempotent delivery; pause/delete controls.
- Persist schedules so restarts do not lose them.

### 10. Server settings and access
- Display current bot permissions and missing permissions.
- Module configuration export/import with schema validation.
- Guild owner/admin access only; optional Manage Server requirement.
- Revoke access immediately when the user loses permission or the bot leaves the guild.

## Data model (SQLite)

Every guild-owned table must include guild_id in its primary key or lookup index:
- guild_dashboard_settings(guild_id, settings_json, updated_at, updated_by)
- moderation_cases(guild_id, case_id, actor_id, target_id, action, reason, created_at, outcome)
- moderation_warnings(guild_id, target_id, case_id, created_at, reason)
- role_panels(guild_id, panel_id, channel_id, message_id, config_json)
- notification_subscriptions(guild_id, subscription_id, provider, creator_id, channel_id, enabled, last_item_id, last_checked_at, status)
- scheduled_messages(guild_id, schedule_id, channel_id, content, timezone, schedule_json, next_run_at, enabled, created_by)
- dashboard_sessions(session_id, user_id, encrypted/managed OAuth token data, expiry)

Use parameterized SQL, SQLite busy_timeout, migrations and bounded retention for old logs.

## API contract

All guild endpoints require a valid dashboard session and fresh authorization against Discord's /users/@me/guilds response. The requested guild must also be present in the bot's live guild cache.

- GET /api/guilds — manageable guilds with the bot installed.
- GET /api/guilds/{guild_id}/overview — live guild stats and capability status.
- GET /api/guilds/{guild_id}/config — persisted configuration plus permitted channel/role choices.
- PUT /api/guilds/{guild_id}/config — validate and persist allowed settings.
- GET/POST/DELETE /api/guilds/{guild_id}/moderation/cases — case history and actions.
- CRUD /api/guilds/{guild_id}/notifications — provider subscriptions.
- CRUD /api/guilds/{guild_id}/schedules — scheduled messages.
- CRUD /api/guilds/{guild_id}/role-panels — reaction/button role panels.

Return 401 for missing/expired sessions, 403 for lost guild permission, 404 when bot is absent, 400 for invalid data and 502/503 for upstream or capability failures. Never trust a guild ID supplied by the browser without authorization.

## Delivery and acceptance criteria

A module is complete only when:
1. Its dashboard controls load saved values from the backend.
2. Saving validates permissions and persists the configuration.
3. The bot handler reads that exact guild's settings and executes the behavior.
4. The setting survives bot restart.
5. Another guild cannot read or mutate it.
6. Tests cover authorization, invalid values, missing permissions and successful behavior.
7. UI status reflects the actual backend state, not hardcoded labels.

## External limitations

Discord permissions, intents, role hierarchy, API rate limits and user privacy settings affect what the bot can do. Social platforms have different API access policies; unsupported monitoring must remain clearly unavailable. A working deployment also requires the hosting environment to contain the correct OAuth credentials and the bot to have the necessary Discord intents and permissions.
