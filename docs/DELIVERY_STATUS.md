# Delivery status - 2026-11-27

## Current Hongguo maintenance

- Official Hongguo MPV is installed at **0.2.184 / versionCode134**. Publisher APK hash and installed bytes were checked; update retained the original package UID and first-install identity. This release includes the complete episode-directory fix. The old 0.2.136 row below is historical.
- Separate **红果短剧·开发版**, package `rocks.aston.hongguotv.mpv.mars`, is installed at **0.2.184-mars-dev1** with its own signing identity. The original app and data remain separate. Own source, provenance and build recipe are in [HONGGUO_DEVELOPMENT.md](HONGGUO_DEVELOPMENT.md).
- The optional frame-blending switch is default OFF and left OFF after testing. Actual short playback at 1x and 2x reached MPV display-sync mode when enabled; disabling restored the saved four options. Frame generation count remains unavailable. Short comparisons do not establish a visual improvement or solve all high-speed dropped frames.
- Aerial 2.20 was observed installed at the start of this maintenance; the earlier 1.74 source pin remains historical and is not a current installed-version claim. No desktop overwrite or further reboot test was performed.
- Updating every television application remains unfinished. No current official CarCast download was verified, and the Dangbei update download did not complete. CarPlay adaptation stays shelved; no acceptance result for it has changed.

## Historical closeout - 2026-11-01

This is a status-only closeout requested by the user, not authorization to resume adaptation. CarPlay work stays shelved; its unresolved results remain documented rather than marked passed.

| Item | Verified outcome | Remaining boundary |
|---|---|---|
| Aerial desktop | Version1.74 is installed, currently foreground. User confirmed Home returns to the desktop and icon names display normally. | This is an Apple-style Android desktop, not the Apple tvOS operating system. |
| Boot to Aerial | Prior real reboot observations and user confirmation showed automatic entry to Aerial. | No additional reboot was performed for this closeout. |
| Hongguo | MPV0.2.136, versionCode87, package rocks.aston.hongguotv.mpv installed and launched; installed APK bytes verified against the downloaded release. | Real episode playback, audio/sync, continuous episode changes and full remote traversal have NOT passed acceptance. The earlier Up/Down check did not establish movement because the reported focus stayed on the same recommendation node. |
| Source handoff | Own source and reproducible build/test materials are in the user-requested project directory. Last development commit221302b was pushed to the public GitHub repository. | Do not publish target logs, credentials, APKs, system libraries or complete third-party decompilations. This closeout adds only own status documentation. |
| Persistent ADB | User explicitly confirmed the reboot acceptance completed on 2026-11-01. | Recorded as user-confirmed completion; no further reboot or security changes performed for this closeout. |
| AirPlay/screen mirroring | Receiver menus include these modes. | Menu presence does not prove end-to-end iPhone mirroring or casting; no comprehensive acceptance evidence is recorded. |
| CarPlay | SHELVED per user request. Current installed candidate audit44. Preview and test monitoring stopped; television returned to Aerial. | Directions, Siri, audio latency/quality, stale video, all-app coverage and full recovery remain incomplete. No further adaptation is running. |

Repository: https://github.com/Mars535821089-ops/Apple-TV-XiaoMi-MiTV4-ANSM0-601-API23
Branch: codex/tv-carplay-adaptation

Conclusion: desktop setup, Hongguo installation and user-confirmed ADB reboot acceptance are complete. Hongguo playback and full remote acceptance, plus AirPlay/mirroring acceptance, remain unverified. CarPlay is shelved.
