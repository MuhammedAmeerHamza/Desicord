# Desicord Next.js Website

This is the new Next.js website for Desicord. It is kept separate from the Python bot and the legacy PHP website.

## Stack

- Next.js App Router
- TypeScript
- Custom responsive CSS and Lucide icons
- OpenNext adapter for Cloudflare Workers

## Local development

```bash
npm install
npm run dev
```

## Cloudflare Workers

Build and preview:

```bash
npx opennextjs-cloudflare build
npx wrangler dev
```

Deploy:

```bash
npx opennextjs-cloudflare build
npx opennextjs-cloudflare deploy
```

In Cloudflare Workers Builds, use this directory as the project root:

- Root directory: `desicord-next`
- Build command: `npx opennextjs-cloudflare build`
- Deploy command: `npx opennextjs-cloudflare deploy`

The public homepage intentionally shows placeholders for live statistics until the Desicord bot API is connected. Do not replace them with invented figures.

## Important

Do not commit Discord bot tokens, OAuth client secrets, database passwords, API signing secrets, or other credentials. Add those as Cloudflare secrets after the authentication and API routes are implemented.
