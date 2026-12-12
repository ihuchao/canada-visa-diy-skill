# Project audit

Canada Visa DIY Skill v0.1.0. A local-first toolchain for self-service visitor visa applicants, including evidence preparation, current portal review and case recovery.

## Reference review

Reviewed Yuwangzhi/canada-conference-visa-skill at [5f25aa292183ca9bd74cbefa759530bfc227c40e](https://github.com/Yuwangzhi/canada-conference-visa-skill/tree/5f25aa292183ca9bd74cbefa759530bfc227c40e), including both READMEs, the MIT license, Skill, four reference guides, assets, three scripts and test suite. It supports GCKey-oriented DIY and agency handoffs. Its script suite checks post-assembly files, builds numbered agency delivery archives and scans publication inputs for identifiers. This implementation adds structured transcription comparison, PDF preparation, provenance-aware case state, tailored upload manifests and resumed portal reviews. No reference code, text, or assets are redistributed.

Generalized handling patterns from a private case include source/translation pairing, exact refund arithmetic, structured layouts, verification of replaced attachments, and separate local and official status checks. The private evidence establishes filing, receipt of the biometric instruction letter and an appointment confirmation. Biometric completion and visa issuance were not verified. No private records were used as fixtures or copied into the project.

## Verification

See [official sources](skills/canada-visa-diy/references/official-sources.md) for date, channel, scope and applicability. The simulated portal has no real account or payments. 34 local pytest cases passed on Windows/Python 3.12, including the complete synthetic run from initialization to a recoverable READY_FOR_REVIEW. The official skill-creator validator passed. Tests check evidence, formatting, protected PDF types, version checks, privacy catches and human handoff. A single Skill-present synthetic walkthrough reviewed channel ambiguity, asset duplication, refund signs, translation eligibility and payment reconciliation. Its findings prompted an explicit translation-applicability gate and a documented no-retry-before-reconciliation step. Agent model comparisons are **NOT EVALUATED**. Live IRCC form automation, OCR/form generation, translation certification, digital signature validation and lossy compression are outside this release.

## Publication

Authenticated publication owner: `ihuchao`. [Repository](https://github.com/ihuchao/canada-visa-diy-skill). The release is gated by an explicit 52-file allowlist and worktree, index and all-ref history audits. The release tree contains only UTF-8 source, documentation, blank templates and synthetic text fixtures. No candidate images, binary documents or archives were present. Manual inspection and the scanner are complementary. See the repository Actions and Releases for live publication status.
