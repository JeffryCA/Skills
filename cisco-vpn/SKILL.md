---
name: cisco-vpn
description: Discover saved Cisco Secure Client or AnyConnect VPN profiles on macOS, guide private setup, and connect, check or disconnect a named VPN shortcut.
---

Use scripts/cisco-vpn relative to this skill. Requires uv and the Cisco VPN CLI on the Mac. Run as the logged-in user. Prefer an existing organization-specific shortcut when explicitly requested.

- Explain setup choices in everyday language. List the available options with numbers and explain what each does before asking the user to choose. If the list is unavailable, explain where to find it in Cisco.
- Run `discover` for saved Cisco destinations and `status` for current state. A saved default is a hint. Ask which gateway they use when ambiguous. Don't infer a group from the last connection.
- For initial setup, identify the organization's official VPN and MFA instructions. Explain where to obtain the VPN username, password and authenticator enrollment. Give the user the absolute command for `setup` to run privately in Terminal. Never request secrets in chat, inspect credential files, inspect enrollment screens or record terminal input.
- Setup saves a named shortcut in a private plaintext file under `~/.config/cisco-vpn/`. Ask for the shortcut name if unknown. Use `info NAME` to check its destination, configured group and login mode. Only configure unattended sign-in with a password alone or a password and automatically generated code. Run setup again for shortcuts made before file storage. Automatic codes require permission to store both factors together and a standard six-digit SHA-1 TOTP key with a 30-second period. If a code is required and the enrollment key is unavailable, stop setup. Never reset existing MFA to obtain a key.
- Run `connect NAME` or `disconnect NAME` only as requested. Check `status` afterwards. Matching is by exact gateway, not group. If multiple groups share a gateway, confirm the active group in Cisco before disconnecting. Leave other tunnels alone.
- Stop after a failed attempt. For browser SSO, push, certificate warnings, unsupported prompts or a profile label that differs from the connected address, use Cisco's own UI. Never accept a certificate warning on the user's behalf.
- `forget NAME` deletes the local shortcut only. Use on explicit request.
