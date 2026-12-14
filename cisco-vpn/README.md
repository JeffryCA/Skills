# Cisco VPN

Connect, check status, or disconnect on macOS with Cisco Secure Client and [uv](https://docs.astral.sh/uv/getting-started/installation/). The skill supports English prompts for a password and an optional six-digit authenticator code. Browser sign-in and push approval require Cisco’s app.

## Install

From the repository root, run these commands once.

```sh
mkdir -p ~/.codex/skills ~/.local/bin
ln -s "$PWD/cisco-vpn" ~/.codex/skills/cisco-vpn
ln -s "$PWD/cisco-vpn/scripts/cisco-vpn" ~/.local/bin/cisco-vpn
export PATH="$HOME/.local/bin:$PATH"
```

Keep the checkout in place. Start a new Codex session to use `$cisco-vpn`. If your shell doesn’t include `~/.local/bin` on its PATH, add the export line to your shell profile.

## Set up a shortcut

Run `cisco-vpn setup` privately in Terminal. Choose your VPN and group, then enter the credentials you use in Cisco. For automatic codes, look for the manual setup key beside the QR code during authenticator enrollment. The setup key differs from the changing six-digit code.

**Storage** — Each shortcut saves your password and optional authenticator key together in plaintext at `~/.config/cisco-vpn/NAME.json`. Only your account has file permissions by default. Anyone who can read the file gets both factors. Use automatic codes only if your organization allows it. Keep credentials out of chat and Git.

## Use

Replace `work` with your shortcut name.

```sh
cisco-vpn connect work
cisco-vpn status
cisco-vpn disconnect work
```

Run `cisco-vpn info work` to check the saved settings or `cisco-vpn forget work` to delete the shortcut. See [agent instructions](SKILL.md) for connection checks.
