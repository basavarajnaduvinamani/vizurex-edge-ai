# T-B2 — BLOCKED pending font clarification

The shell is claimed, but its two supplied specifications disagree on the required font.

- BUILD_INDEX.md Common rules says to keep Barlow, decode the base64 fonts into barlow-*.woff2, include Barlow's SIL OFL text, and never substitute another family.
- T-B2.md step 1 says to replace the base64 fonts with /static/fonts/ibm-plex-*.woff2. Step 2 preloads Plex 400.
- The supplied HTML uses anonymized family aliases VX and VXC.

Please state which font instruction governs and amend the card or common rule accordingly. The six generated demo assets are merged into build/reviewer-v1. T-B1 is done. No shell styling has been committed while this explicit conflict remains.

Cards T-B3 through T-B7 depend on this shell. Continue with the independent T-PUSH task while awaiting clarification.
