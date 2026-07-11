# Security Policy

## Reporting a vulnerability

Please **do not** open a public issue for security-sensitive reports (leaked tokens, unsafe defaults, supply-chain concerns).

Email or private message the maintainer via GitHub: [@mythkiven](https://github.com/mythkiven).

## Secrets

- Never commit Figma Personal Access Tokens or proxy credentials.
- Use `config.example.json` / `proxy_config.example.json` only; real files are gitignored.
- Rotate any token that may have been exposed in chat logs or screenshots.

## Scope

This repository generates **baseline UI code** and fetches Figma design data with tokens you provide. Review generated Swift before shipping to production.
