# Security Policy

## Supported versions

| Version | Supported |
| --- | --- |
| 1.x | ✅ |

## Reporting a vulnerability

Please **do not** open a public issue for security problems.

Report them privately through one of these channels:

- GitHub Security Advisories: <https://github.com/abodjmal2004/gaza-market-bot/security/advisories/new>
- Telegram: <https://t.me/xw_25aa>

Include a description of the issue, steps to reproduce, the affected version and
any suggested fix. You can expect an acknowledgement within 72 hours and a
status update within 7 days. We will credit you in the release notes unless you
prefer to stay anonymous.

## Scope

This bot handles a Telegram bot token, user data and user-submitted listings, so
the following are treated as high severity:

- Exposure of `BOT_TOKEN`, `DEVELOPER_ID` or the `.env` file
- SQL injection or any way to run arbitrary SQL through the bot
- HTML/parse-mode injection through listing titles, descriptions or report reasons
- Privilege escalation: a regular user reaching admin callbacks or broadcasts
- Denial of service that stops the polling loop or fills the disk

## Security best practices for self-hosting

- Never commit `.env`; restrict file permissions (`chmod 600 .env`).
- Rotate `BOT_TOKEN` with @BotFather immediately if it leaks.
- Keep `DEVELOPER_ID` limited to the maintainer account.
- Back up `barter_hub.db` regularly — it contains all listings and users.
- Keep dependencies up to date and watch Dependabot alerts.
