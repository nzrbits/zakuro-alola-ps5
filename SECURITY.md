# Security and privacy

This project builds native code from a local game image and uses publicly fetched build tools. Use a computer, Docker installation and game copy you trust. Malformed files can crash a parser or generated program. A successful format check does not authenticate an image.

## Keep private

- Base games, updates, keys, decrypted content, generated C files, static archives, Docker images and finished apps.
- Save files, cheats, account data, console identifiers, device addresses and the local build receipt.
- Full build logs, console logs and screenshots containing names or paths. Share a short, redacted error only.

The public preparation stage uses the internet. Private builds use a local Docker Unix socket and pass the image into an unprivileged container with networking disabled. Input and output directories are never mounted. Saves and cheats are optional host-side copies. The launcher has no console client and never sends an app to a remote service.

Use a trusted local Docker context. A Unix socket can itself point to a proxy. The launcher cannot audit the Docker daemon or guarantee secure erasure of temporary disk blocks, caches or backups. The output folder contains the full private image and game-derived code. Back it up and store it accordingly.

## Reporting a problem

If GitHub's private vulnerability reporting option is available, use **Security → Report a vulnerability**. Otherwise ask the maintainer for a private channel without disclosing sensitive details. Include the affected commit, the step that failed and a minimal synthetic example. Never send a game, executable, key or personal save.

For ordinary bugs use the [issue template](.github/ISSUE_TEMPLATE/bug.md). Stop using a build that causes instability and keep a separate copy of the last working profile.
