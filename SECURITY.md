# Security policy

Please report a security problem privately through
[GitHub's private vulnerability reporting](https://github.com/Uno-Takashi/MiraBox-Realforce-Keyboard-Plugin/security/advisories/new)
instead of a public issue. Expect a first answer within a week.

The plugin runs locally, makes no network requests and opens no network ports (it connects only to MiraBox Stream
Dock's local WebSocket). It opens only the vendor HID interface of the REALFORCE keyboards in its device table (never
the typing interface, so it sees no keystrokes), and every frame it sends passes a write gate that allows four reads
and four writes and refuses everything else (no factory reset, firmware, bootloader or lighting commands). On Windows
it also looks for REALFORCE CONNECT's processes and named mutexes, read-only, to stand down while that software runs.
It needs no account, token or credential.

Release builds are made by GitHub Actions from tagged commits; each release lists the SHA-256 of its files and
carries build provenance attestations.
