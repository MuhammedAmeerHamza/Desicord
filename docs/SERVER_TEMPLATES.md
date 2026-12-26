# Desicord Automatic Server Builder

## Included templates

1. Gaming Community
2. Education & Study
3. Workplace & Team
4. Anime & Manga
5. Creator & Streamer
6. Music Community
7. Software & Development
8. Business & Startup
9. Social & Friendship
10. Support & Helpdesk
11. Events & Clubs
12. Esports & Tournaments
13. Art & Design

The Software & Development layout provides spaces for software development, bot development, API development, game development, releases, roadmaps, bug reports, feature requests, testing feedback and maintainer coordination.

## Setup flow

The user selects a template, chooses public/private/invite-only visibility, chooses clean/emoji/Unicode naming, reviews a preview, and confirms creation. The builder then creates template roles, categories, text channels, voice channels and announcement channels, applying role-based permission overwrites to categories and channels.

## Authorization and safety

- Only the server owner or a member with the Discord Administrator permission can open and operate the builder.
- Desicord must already be installed in the target server.
- At build time the bot checks for Manage Roles, Manage Channels and View Channels.
- Discord's role hierarchy still applies. Desicord cannot assign or manage roles above its highest role.
- Generated Admin and Moderator roles receive limited starter permissions; no generated role receives Discord's Administrator permission.
- Existing matching roles, categories and channels are skipped to reduce duplicates.
- The setup channel is preserved by default. Deletion is an explicit optional action after successful creation.
- Discord API failures can leave a partial setup; the completion report lists errors. Review the server before retrying.

## Current limitations

- Discord slash commands cannot make `/desicord` both a runnable command and a parent command with nested subcommands. To preserve `/desicord`, the builder is exposed as `/server-templates` and as a button inside the Control Center.
- Invite-only mode restricts channel visibility to template roles, but a separate verification/onboarding workflow is not included yet.
- Existing matching channels are skipped, not reconfigured. Existing categories are reused without overwriting their current category permissions.
- Forum channels, ticket creation workflows, auto-assignment of every template role and full rollback of partial API operations are future improvements.
- Discord announcement channel creation depends on Community features being enabled in the server. If unavailable, the error is reported.

## Testing

Automated tests cover the template catalog, development-specific channels, naming styles and owner/administrator authorization. A live test in a newly created Discord server is still required before calling this production-ready.
