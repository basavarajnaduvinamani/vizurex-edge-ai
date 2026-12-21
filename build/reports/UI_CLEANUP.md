# UI cleanup

The cleanup keeps the simulated lot, bench, NCR, and audit workflows on the same routes. The classic scorer remains separate.

## Validation

- Seven Python tests passed, including the structural clutter test.
- Desktop and mobile Playwright walkthroughs passed before the final bench layout adjustment. The final captures are stored with the before and after sets.
- The walkthrough checks visible primary and secondary actions, navigation size and link styles, the footer, and repeated captions.
- Deployment withheld because the visual checklist has open items. The preceding production deployment was `https://visurex-onboarding-asdalyc1c-basavarajnaduvinamani34-1831.vercel.app`.

## Desktop comparisons

| Screen | Before | After |
| --- | --- | --- |
| sign in | [Before](shots/ui-before/desktop-sign-in.png) | [After](shots/ui-after/desktop-sign-in.png) |
| lead today | [Before](shots/ui-before/desktop-lead-today.png) | [After](shots/ui-after/desktop-lead-today.png) |
| bench | [Before](shots/ui-before/desktop-bench.png) | [After](shots/ui-after/desktop-bench.png) |
| flag check | [Before](shots/ui-before/desktop-flag-check.png) | [After](shots/ui-after/desktop-flag-check.png) |
| ncr draft | [Before](shots/ui-before/desktop-ncr-draft.png) | [After](shots/ui-after/desktop-ncr-draft.png) |
| part evidence | [Before](shots/ui-before/desktop-part-evidence.png) | [After](shots/ui-after/desktop-part-evidence.png) |
| register | [Before](shots/ui-before/desktop-register.png) | [After](shots/ui-after/desktop-register.png) |

## Screenshot review

Reviewed the full desktop set. Signed-in screens lose the recurring banner and footer. Sign-in hides two secondary roles. Today and weekly pages surface the counts. The bench moves decision controls beside the photo and collapses repeated reference text. The flag check uses the right sheet. Register, part, and NCR screens use clickable rows and retain detail on the destination page. Secondary controls for decisions, imports, audit, and printing use disclosures. The classic screenshot records the unchanged separate scorer.

## Design checklist

| Item | Result | Evidence or gap |
| --- | --- | --- |
| 1. Hang-tag size and marks | Incomplete | Walkthrough captures Okay and Look here. The Retake and Manual states need separate visual evidence. |
| 2. Greyscale distance | Incomplete | No four-state distance comparison was recorded. |
| 3. Minimum type size | Incomplete | The bench uses larger decision labels. Smaller metadata still needs review. |
| 4. Contrast | Incomplete | Axe contrast evidence was not recorded. |
| 5. Confirmed states | Pass | Decision buttons stay neutral. Accepted and rejected pills and the defect strip mark recorded outcomes. Check fully is a part instruction. |
| 6. Plain bench copy | Pass | Bench hides model scores and uses short decision labels. |
| 7. Target size | Incomplete | Bench controls are 64 px or taller. A sweep of all other targets was not recorded. |
| 8. Layout stability | Incomplete | No measured layout shift across all tag states. |
| 9. Stable banner | Incomplete | The bench reserves space for the capture banner. The five-state comparison was not recorded. |
| 10. Keyboard traversal | Incomplete | The walkthrough covers shortcuts and Escape. Full keyboard traversal was not recorded. |
| 11. Flag sheet focus | Incomplete | The native modal returns focus on Escape. Full focus trap cycling was not recorded. |
| 12. Space guard | Incomplete | Checked on Look here. Retake was not elicited. |
| 13. Hover access | Pass | Menus, actions, and links are accessible through click and keyboard. |
| 14. Surface styling | Pass | Flat surfaces use hairline borders and no gradients. |
| 15. Sentence case | Incomplete | Application labels were reviewed in the captures. A full automated copy audit was not recorded. |
| 16. Reduced motion | Pass | The walkthrough uses reduced motion, and application layout adds no animated transitions. |
| 17. Mobile width | Pass | The 390 px walkthrough checks horizontal overflow. |
| 18. Empty states | Incomplete | Several empty states still need a copy and action review. |
| 19. A4 print output | Incomplete | Print styling remains in place. Physical layout and pagination were not checked. |
| 20. Self-hosted type | Incomplete | Plex Sans is local. The condensed font requirement remains open. |
