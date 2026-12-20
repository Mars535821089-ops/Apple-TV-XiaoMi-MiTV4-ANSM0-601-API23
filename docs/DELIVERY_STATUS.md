# Delivery status - 2026-12-20

## Current Hongguo maintenance - 2026-12-20

Installed developer Hongguo is **0.2.192-mars-dev11/code142**, based on official source bc22d7ae17ac28062966f6055df5a66c422fd49b and adapted source22fa28138cf3ef200091dc90f4982171512bd40c. Signed and TV-pulled APK SHA256 both match **de08e2b91c25d450bf1ed30f294adf46a182edb7b2cd961bd27eaf77d73ecae2**. Original developer UID and first-install record were preserved; the actual Go status endpoint reports the matching dev11 core version. The exact signed APK contains all three owned playback/update classes and their host references.

dev6 separated known dimensions from advertised quality labels but failed the live same-source comparison: it still reported1280×1080 for independently confirmed1280×720 media. dev7 now checks prepared container metadata after successful preparation across sources. The same original TV request returns1280×720 in both Range and full-cache modes while retaining the1080P selection and all360/480/540/720/1080 options. Full core/profile suites and the captured real-header regression passed. This fixes dimensions reporting; it does not create1080P detail absent from the supplied media. Controlled recovery results below were recorded on dev5, not re-executed on dev7.

The installed build retains native hardware output, 1080P preference, actual 2x speed and default-OFF smoothing. It keeps the same-drama artwork through source reset, retains pending full prefetch for automatic continuation, and allows one pending automatic empty-source retry with existing generation/account/cancellation guards. On dev7, natural49→50 and50→51 took1133/1052ms with complete prefetch and no foreground lookup. However,51→52 still stopped on VIDEO_MODEL_EMPTY while the author-rule status was native/revision0/check_failed. An explicit normal rule check restored revision3; explicit retry then recovered the same52. One subsequent cold reentry restored revision3 without another manual check. Later dev9 diagnostics identified a self-test deadline failure; dev10 startup acceptance is recorded below. Natural failure recovery, nonzero output-frame drops and broad long-session acceptance remain open. Details: [development and acceptance evidence](HONGGUO_DEVELOPMENT.md).

Subsequent controlled tests on the installed TV verified one empty-response recovery to the same next episode using a real successful server response, and two consecutive empty responses stopping after one retry with no third request over 34 seconds. After removing injection, explicit same-episode retry resumed real playback. These are controlled client-fault tests; natural upstream-failure recovery and broad long-session acceptance remain separate.

After restoring the author rule and cold reentry, a separate dev7 run on the original sample's series completed25→34: nine natural transitions841–1079ms (median932ms), all fully prefetched with no foreground lookup. A bounded passive observer recorded nine successful preparation responses and restored the original fetch function. Native hardware output,1080P preference and actual2x remained intact; no new source failure appeared in this run. This bounded result does not erase the earlier failure or prove zero physical black frames/output drops. Overall delivery estimate is86% after the dev10 startup checks below; the goal remains open.

dev10 waits for local repair initialization before exposing the UI, independently of remote update completion. The first post-install launch and two fresh-process launches automatically loaded revision3 with no failure record or manual recheck. Original records, quality preference, native output and2x remain preserved. This closes the reproduced startup case within the unchanged validation budget; output drops and broader playback acceptance remain incomplete.

Aerial, other applications, network settings and the shelved CarPlay work are unchanged in this maintenance.

## Historical Hongguo maintenance - 2026-12-19

Official0.2.191/code141/API23 candidate was adapted from source f2d6c7213ea46ff5672bb79e72439363de4a8585 with owned UI source7b376847b474a1fd67c820b53ac70b5d9c62c56b. Signed candidate SHA256 **16191bf26af7852543d9efb118f77799e60e520a57118b48a9635a7cb189a389**. Source, Go tests, owned Python58/UI24/Java84+7314+266, release metadata and exact API23 probes passed.

The TV is now installed at **0.2.191-mars-dev1/code141**. Installed bytes match the signed candidate; UID10037 and the original first-install record were retained. Runtime CoreVersion, native MediaCodec output, 1080P preference, actual2x speed, AudioTrack output, and notice-only official191 update status were verified. Frame blending remains OFF. Aerial and other apps were untouched.

## Historical Hongguo maintenance - 2026-12-14

Only developer Hongguo was upgraded to **0.2.188-mars-dev1/code138**, retaining original developer identity, first-install record and all preferences including1080P, actual2x and danmaku. Installed APK matches SHA256 **47af1985786ca3b740842075843457a3e52fda9d47ac23d2ff4e3496aa0d9fc2**; running GoCore reports188 plus owned source5d9c68c622f707cf96b2e9908c870e7233ecd198. Aerial and other apps were not upgraded.185 developer recovery artifact retained.

Full188 Go, owned Python58/UI24/Java84+7314+266, upstream playback188 and exact signedAPK API23 transport30/watcher15 checks passed. Real episode5 playback, pause/resume, paused seek35+immediate experimentON/OFF, same-source native restore, native contain sizing, history35/resume and realEOF/next episode after normal near-end seek passed. Live official188 notice-only check passed. Frame blending remains failed/defaultOFF; broader acceptance limits remain in [developer documentation](HONGGUO_DEVELOPMENT.md).

## Historical Hongguo maintenance - 2026-11-28

Developer **0.2.185-mars-dev1 / code135** installed over the developer package with original UID, first-install identity and data retained. Installed APK matches signed SHA256 **2e94063ef9d013711d3d522beab17ff2103fbb864e0cd8335cc6b33f9f9b1cde**. Actual GoCore reports185 plus own source commit31f5106a27e12c637e9863c592df3881074fc939. Full185 Go tests and owned checks passed; exact signedAPK API23 guards passed (transport30, watcher15).

Real playback retained1080P preference, actual2x, paired nativeSurface/NDK and original data. Media pause/resume, paused seek35+immediate experimentalON/OFF, same-source native restore, TV contain/window bounds, naturalEOF/next-source and normal season-list entry passed. Live author metadata check confirmed official185 with developer identity and notice-only updates intact. Frame blending remains failed/defaultOFF; this upgrade makes no new interpolation claim. Independent official184 app remains a fallback.

CarPlay remains shelved; broader app updates are still incomplete. See [developer source and acceptance scope](HONGGUO_DEVELOPMENT.md).

## Historical Hongguo maintenance - 2026-11-27

2026-11-27 verified Hongguo delivery: developer candidate0.2.184-mars-dev2 uses paired native Surface/NDK without lowering source quality or actual2x speed; physical user feedback confirms noticeably smoother picture. Same-source smoothing handoff, paused state and contain geometry passed device checks. Frame-blending performance FAILED on this model and remains OFF. Official-author metadata watching is retained as notice-only; a live television request confirmed official0.2.184, and isolated future/replaced/higher-SDK metadata cases passed. The final progress/seek-protected watcher package is installed and byte-verified: SHA256 dcc9c0efd43b3e2e7a35782eba82915cbd2f3c8b4286857c63c6946afae19a26. Paused immediate/delayed seek-switch, fresh-process default, natural EOF/next-source and background/manual-resume checks passed. Original playback quality preference and actual2x were retained. A genuine portrait source was subsequently verified at coded/logical1080x1920 and contained child608x1080, retaining original1080P preference and actual2x. This is not an all-format or measured60fps claim.

- Official Hongguo MPV is installed at **0.2.184 / versionCode134**. Publisher APK hash and installed bytes were checked; update retained the original package UID and first-install identity. This release includes the complete episode-directory fix. The old 0.2.136 row below is historical.
- Separate **红果短剧·开发版**, package `rocks.aston.hongguotv.mpv.mars`, is installed at **0.2.184-mars-dev2** with its own signing identity. The original app and data remain separate. Own source, provenance and build recipe are in [HONGGUO_DEVELOPMENT.md](HONGGUO_DEVELOPMENT.md).
- The optional frame-blending switch is default OFF and left OFF. It switches to the GPU path, restores the saved four options when disabled, and is explicitly marked performance-unaccepted on this model following user-reported stutter. This failed experiment is distinct from the verified native-playback improvement; no AI/MEMC or actual interpolation-frame-rate claim is made.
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

## dev10 output-drop diagnosis

A controlled same-file1920×1080 HEVC/30fps2x compositor experiment measured14/19/22 software VO-drop increments with the full overlay visible/hidden/visible. It did not support hiding the overlay as a performance repair. Full UI, prior programme, cohort completion, preferences and native playback were restored. The installed app is unchanged. Source contracts and limitations are recorded in [performance evidence](HONGGUO_PERFORMANCE.md); physical smoothness and remaining native-pacing work stay open. Overall remains86%.

## dev11 backend comparison

Installed dev11 retains NDK1 by default. The same full local1920×1080 HEVC30fps file at2x measured65/86/49 softwareVO drops across NDK/JNI/NDK windows of~5seconds with unchangedaudio/vo policies and fullUI. JNI was not accepted as an improvement. DefaultNDK1, originalprogramme/records and preferences were restored. ActualAPI23 null/stale-owner guard and backend switching were exercised; no performance repair is claimed from this experiment. [Detailed evidence and limitations](HONGGUO_PERFORMANCE.md). Overall remains86%.
