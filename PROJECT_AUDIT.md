# Project audit

## 0.2.0 · Knowledge and Resource Integration

Baseline commit `0882f6c7699ea5561c9d594fcc3b0c9893b15ce1`. Rechecked the [upstream Skill, license and four guides](https://github.com/Yuwangzhi/canada-conference-visa-skill/tree/5f25aa292183ca9bd74cbefa759530bfc227c40e) on 2026-12-12. The original local case and PDF tools already cover preparation, review and recovery. The missing pieces were scoped external discovery, conference-specific evidence checks and exception handling. The new guides and templates independently express those workflows. No third-party assets, code or template text were imported.

The [index](skills/canada-visa-diy/references/resource-index.json) has 61 entries. Compared by normalized destination with the prior guides, IRCC accounts for 31 entries (14 additions), VFS China 9 (7 additions) and mainland services and documentation 15 (11 additions). Four institutional examples, one community reference and one local observation are separate. The New Portal target was confirmed from the official sign-in link but its dynamic screen needs review. The national social insurance and individual tax portals also require manual review. Their public instruction pages provide alternative guidance. The optional conference transport probe reached the IRCC event page and flagged the organizer and repository for review. Both were reviewed independently through public content and the pinned checkout.

Local verification covered 45 tests, Skill validation and a synthetic case restored at READY_FOR_REVIEW. The release candidate uses an explicit 64-file text allowlist. Public CI runs offline resource assertions. Live availability and the contents of personalized accounts are outside those assertions.

## 0.1.0 · Initial release record

Canada Visa DIY Skill v0.1.0. A local-first toolchain for self-service visitor visa applicants, including evidence preparation, current portal review and case recovery.

## Reference review

Reviewed Yuwangzhi/canada-conference-visa-skill at [5f25aa292183ca9bd74cbefa759530bfc227c40e](https://github.com/Yuwangzhi/canada-conference-visa-skill/tree/5f25aa292183ca9bd74cbefa759530bfc227c40e), including both READMEs, the MIT license, Skill, four reference guides, assets, three scripts and test suite. It supports GCKey-oriented DIY and agency handoffs. Its script suite checks post-assembly files, builds numbered agency delivery archives and scans publication inputs for identifiers. This implementation adds structured transcription comparison, PDF preparation, provenance-aware case state, tailored upload manifests and resumed portal reviews. No reference code, text, or assets are redistributed. The reference tests cover file size, protected and rotated files, delivery archive construction, and privacy detection. In a Windows test run, seven of its eight tests passed, with one path lookup expecting a forward slash where the script emitted the Windows path separator.

Generalized handling patterns from a private case include source/translation pairing, exact refund arithmetic, structured layouts, verification of replaced attachments, and separate local and official status checks. The private evidence establishes filing, receipt of the biometric instruction letter and an appointment confirmation. Biometric completion and visa issuance were not verified. No private records were used as fixtures or copied into the project.

## Verification

See [official sources](skills/canada-visa-diy/references/official-sources.md) for date, channel, scope and applicability. The simulated portal has no real account or payments. 34 local pytest cases passed on Windows/Python 3.12, including the complete synthetic run from initialization to a recoverable READY_FOR_REVIEW. The official skill-creator validator passed. Tests check evidence, formatting, protected PDF types, version checks, privacy catches and human handoff. A single Skill-present synthetic walkthrough reviewed channel ambiguity, asset duplication, refund signs, translation eligibility and payment reconciliation. Its findings prompted an explicit translation-applicability gate and a documented no-retry-before-reconciliation step. Agent model comparisons are **NOT EVALUATED**. Live IRCC form automation, OCR/form generation, translation certification, digital signature validation and lossy compression are outside this release.

## Publication

| Item | Verified result |
| --- | --- |
| Owner and visibility | Authenticated CLI owner `ihuchao`, public repository, default branch `main`. [GitHub repository](https://github.com/ihuchao/canada-visa-diy-skill) |
| Release revision | `881a53b42b8bd2009b2cba9b0560e7c1abaeb1f7`. [GitHub commit](https://github.com/ihuchao/canada-visa-diy-skill/commit/881a53b42b8bd2009b2cba9b0560e7c1abaeb1f7) |
| Release CI | All four jobs passed on Ubuntu and Windows with Python 3.10 and 3.12. Each ran the tests and the three independent privacy scans. [GitHub Actions run](https://github.com/ihuchao/canada-visa-diy-skill/actions/runs/48931896413) |
| GitHub Release | `v0.1.0` is public and tagged at the audited revision. The release has no added assets. [GitHub Release](https://github.com/ihuchao/canada-visa-diy-skill/releases/tag/v0.1.0) |

The release tree matched the explicit 52-file allowlist locally and remotely. Worktree, index and all-reachable-history scans returned no findings. Inputs reviewed for release were UTF-8 source, documentation, blank templates and synthetic text fixtures. No candidate images, binary documents or archives were present. A supplemental offline comparison against 30 markers derived from the private archive returned zero public-file matches. No marker values were retained in this project. Manual inspection and automated checks establish the scope of this review without guaranteeing exhaustive detection.
