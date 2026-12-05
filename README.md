# Desicord 🇵🇰

<div align="center">

  <h2>A little desi masti for your Discord server.</h2>
  <p>Pakistani jokes • Chai humour • Friendly roasts • Memes • Trivia • Mini-games</p>

</div>

---

## About

**Desicord** is a Pakistani-flavoured Discord entertainment bot built to bring desi humour and casual games to your community. It includes Roman Urdu-style jokes, chai-themed replies, friendly roasts, a configurable meme feed, trivia and a number-guessing game.

## Features

- **Desi fun:** Pakistani-style jokes, chai humour and friendly roasts.
- **Meme Center:** choose multiple meme categories, regions/cultures and preferred languages for each server.
- **Nostalgia & Archive:** includes classic internet meme communities and throwback formats.
- **Community games:** Pakistan/general-knowledge trivia and a number-guessing game.
- **Server-specific preferences:** Meme Center selections are saved separately for each Discord server using SQLite.
- **Slash commands:** commands are available through Discord's application-command interface.

## Commands

| Command | What it does | Who can use it |
| --- | --- | --- |
| `/help` | Shows Desicord's command guide. | Everyone |
| `/joke` | Sends a random Pakistani/desi joke. | Everyone |
| `/meme` | Fetches a non-NSFW image meme using the server's saved Meme Center preferences. Use it inside a server. | Everyone |
| `/meme-settings` | Opens the interactive Meme Center. Select multiple categories, regions/cultures and preferred languages, then save the choices for the server. | Members with **Manage Server** permission |
| `/chai` | Sends a random chai-themed Pakistani humour response. | Everyone |
| `/roast` | Sends a light-hearted roast. You can choose a server member; if you leave the member option blank, it roasts you. | Everyone |
| `/trivia` | Starts a random Pakistan/general-knowledge question for you in the server. | Everyone |
| `/answer` | Submits your answer to your active trivia question. An incorrect answer lets you try again. | Everyone |
| `/guess_start` | Starts your own number-guessing game with a hidden number from 1 to 10. | Everyone |
| `/guess` | Makes a guess in your active number game. Desicord tells you whether to guess higher or lower. | Everyone |

### Using Meme Center

1. A server member with **Manage Server** permission runs `/meme-settings`.
2. Choose one or more meme categories, regions/cultures and preferred languages from the menus.
3. Press **Save preferences**.
4. Anyone in the server can use `/meme` to request a meme from the selected source communities.

The default preferences focus on Pakistani content, with English, Urdu and Roman Urdu selected. Available categories include Gaming, Programming, Anime, School & study, Sports, Dark humour, Wholesome, **Nostalgia & Archive**, Pakistani, Indian, Bangladeshi, Filipino, Western, Russian and Global.

**Meme source note:** the current Meme Center fetches public posts through the free Meme API from selected Reddit communities. Source communities can be unavailable or return no suitable image, so a request may occasionally return no meme. NSFW and spoiler posts are skipped. Language preferences are saved and shown, but the current source-selection system does not verify the actual language of each post; a selected language is therefore a preference, not a guaranteed language filter.

## Ludo mini-game (in development)

Desicord's Ludo feature is being built as a text-channel game; voice-channel access is not required. The planned experience includes:

- Public matches that server members can watch.
- Private matches for invited players, subject to Discord channel/thread permissions.
- Two to four seats, with human players and Desicord-controlled AI opponents.
- A generated visual board with interactive dice and token controls.
- Standard Ludo movement, captures, safe squares, exact home entry and the three-consecutive-sixes turn penalty.

The first development foundation now includes a standalone rules engine and a Pillow board renderer. The Discord lobby, buttons, AI turn automation, persistent match recovery and /ludo commands are not connected yet, so Ludo is not available in the live bot at this stage.

## Setup

### Requirements

- Python 3.10 or newer
- A Discord application and bot token
- Git (optional, for cloning the repository)

### 1. Create your Discord bot

1. Open the [Discord Developer Portal](https://discord.com/developers/applications).
2. Create an application and add a bot user.
3. Copy the bot token and keep it private.
4. Under **OAuth2 → URL Generator**, select `bot` and `applications.commands`.
5. Grant the permissions the bot needs to send messages and use application commands, then use the generated invite URL.

### 2. Download the project

```bash
git clone https://github.com/MuhammedAmeerHamza/Desicord.git
cd Desicord
```

### 3. Install dependencies

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\\Scripts\\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Then install the packages:

```bash
pip install -r requirements.txt
```

### 4. Configure the bot token

Copy `.env.example` to `.env` and set your token:

```env
DISCORD_TOKEN=your_bot_token_here
```

Never commit your real `.env` file or share your token.

### 5. Run Desicord

```bash
python bot.py
```

Desicord syncs global slash commands on startup. Discord can take a little while to display newly synced global commands.

## Project structure

```text
Desicord/
├── bot.py
├── meme_center.py
├── requirements.txt
├── .env.example
└── README.md
```

## Privacy and safety

- Keep your Discord bot token private. If it is exposed, reset it in the Developer Portal immediately.
- Do not commit `.env` or other secret files.
- Meme Center stores server preferences locally in an SQLite database.
- Meme Center skips posts marked NSFW or spoiler by the source API, but external content and source availability can change.
- Roasts are intended to stay light-hearted and should not be used to harass members.

## Project status

Desicord is under active development. Commands and features may change as the project grows. The bot's Top.gg review/listing status is separate from this repository and should not be assumed from the presence of this README.

## Changelog

### Meme Center update

- Added the `/meme-settings` interactive settings command.
- Added per-server category, region/culture and language preferences stored in SQLite.
- Added the **Nostalgia & Archive** category.
- Connected `/meme` to each server's saved preferences.
- Expanded the `/help` command to include the Meme Center.

### Core bot

- Added Pakistani/desi jokes and chai-themed responses.
- Added friendly roasts.
- Added Pakistan/general-knowledge trivia with `/answer`.
- Added a per-user number-guessing game with `/guess_start` and `/guess`.

## Contributing

Suggestions, bug reports and feature ideas are welcome. Please open an issue with clear steps to reproduce a bug or a description of the improvement.

## License

MIT — see [LICENSE](LICENSE).
