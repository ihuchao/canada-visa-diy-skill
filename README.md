# Canada Visa DIY Skill

[简体中文](README.zh-CN.md) · [Official sources](skills/canada-visa-diy/references/official-sources.md) · [Project audit](PROJECT_AUDIT.md)

An Agent Skill for self-service Canadian visitor visa applications. It helps applicants and their agents turn source documents into reviewable files, resume the same draft, and track what official evidence actually establishes. The references are detailed in Chinese and the Skill entry point and tooling are in English.

The project supports people preparing their own tourism or genuine conference visits, including students and researchers using documents issued in China. A local fact record and file manifest let you reuse confirmed information across sessions and see which attachment was reviewed.

```mermaid
flowchart LR
  E[Private source evidence] --> F[Fact and evidence records]
  E --> D[Local document preparation]
  F --> R[Draft and upload review]
  D --> R
  R --> H[Applicant signs and submits]
  H --> S[Official receipts and case state]
```

## Essential Resources

[Plan](skills/canada-visa-diy/references/ircc-channel-selection.md) → [Collect](skills/canada-visa-diy/references/document-acquisition-cn.md) → [Translate/PDF](skills/canada-visa-diy/references/document-translation.md) → [Apply](skills/canada-visa-diy/references/portal-workflow.md) → [Biometrics](skills/canada-visa-diy/references/biometrics-and-vfs.md) → [Status/passport](skills/canada-visa-diy/references/post-submission.md)

- IRCC · [Apply](https://www.canada.ca/en/immigration-refugees-citizenship/services/visit-canada/apply-visitor-visa.html) · [Accounts](https://www.canada.ca/en/immigration-refugees-citizenship/services/application/ircc-accounts.html) · [Fees](https://ircc.canada.ca/english/information/fees/fees.asp) · [Processing-times](https://www.canada.ca/en/immigration-refugees-citizenship/services/application/check-processing-times.html) · [Web-form](https://www.canada.ca/en/immigration-refugees-citizenship/corporate/contact-ircc/web-form.html)
- VFS China · [Appointments](https://visa.vfsglobal.com/chn/en/can/book-an-appointment) · [Checklist](https://visa.vfsglobal.com/chn/en/can/attend-centre/what-to-bring) · [Passport](https://visa.vfsglobal.com/chn/en/can/passport-submission)
- Mainland China · [Travel-history](https://s.nia.gov.cn/) · [Tax](https://etax.chinatax.gov.cn/) · [Insurance](https://si.12333.gov.cn/) · [Education](https://www.chsi.com.cn/xlcx/bgcx.jsp)
- [Community sources](skills/canada-visa-diy/references/community-resources.md) · [Conferences](skills/canada-visa-diy/references/conference-travel.md) · [Resource index and verification status](skills/canada-visa-diy/references/resource-index.json)

## Install

Requirements: Python 3.10+ and Git. From the repository root, use a dedicated environment.

```sh
python -m venv .venv
```

Activate it with `. .venv/bin/activate` on macOS/Linux or `.\.venv\Scripts\Activate.ps1` in PowerShell. Then run:

```sh
python -m pip install -e ".[dev]"
python -m pytest
python -m canada_visa_diy.cli --help
```

For a CLI-only installation use `python -m pip install .`. Set up the Python environment in a location that your Agent can access.

- **Codex** · Copy `skills/canada-visa-diy` into your home `.agents/skills/` directory, or into `.agents/skills/` under the repository where you run Codex. Start a fresh session and mention `$canada-visa-diy`. [Codex Skill locations](https://developers.openai.com/codex/skills)
- **Claude Code** · Copy the full Skill folder into `~/.claude/skills/` or the project’s `.claude/skills/`. Call `/canada-visa-diy` in a session with access to the installed CLI. [Claude Code Skills](https://code.claude.com/docs/en/skills)
- **Other agents** · Install the full folder using the host’s Agent Skills discovery instructions. The Agent also needs local shell and file access. Browser assistance depends on the host. [OpenAI Skill format](https://developers.openai.com/api/docs/guides/tools-skills)

## Quick start

Create a new case outside every Git checkout. Replace `../my-visa-case` with your private location as needed. Keep actual source files under `01_Raw/` and see the [case state format](skills/canada-visa-diy/references/case-state.md) before populating the records.

```sh
visa-diy init ../my-visa-case
visa-diy status ../my-visa-case
```

Try the fully fictional workflow first. Run from the repository root, using an unused destination outside Git.

```sh
python examples/run_demo.py ../visa-diy-sample
visa-diy validate ../visa-diy-sample
visa-diy pdf inspect ../visa-diy-sample/03_Upload/sample-packet.pdf
visa-diy translation examples/synthetic-translation.json
visa-diy uploads ../visa-diy-sample
visa-diy status ../visa-diy-sample
```

The mock fixture produces a local review record, two rendered pages and a resumable `READY_FOR_REVIEW` state. All evidence fixtures are fictional. The workflow has no real account, charges or official artifacts.

| Situation | Example prompt |
| --- | --- |
| Starting | “Use the Skill to start a private visitor visa case. Check which IRCC account is applicable and list evidence I still need.” |
| Preparing evidence | “Use the Skill to reconcile my bank and tax figures, preserve originals, check working translations and preflight the files against my current upload slots.” |
| Resuming | “Use the Skill to recover this case and this existing draft. Recheck persisted values and versions, stop at Review, and report the remaining human steps.” |

## Scope and limitations

- Local case/state files, evidence hashes, timeline and funds checks, structured translation validation, per-slot upload preflight, and PDF inspection, merge, rotate, lossless compression, rendering and comparison.
- Browser-guided draft workflow, China-specific evidence collection, and guidance for biometrics, follow-up requests and passport handling. The CLI runs offline and provides no IRCC browser connector.
- Reviewers must confirm legibility, translation compliance, facts, scope and file provenance. Files meeting a byte limit still require visual review. Protected, signed or interactive PDFs remain with their official tools.
- The applicant handles authentication, final signatures, declarations, payment and submission. A click, payment receipt or appointment does not independently verify filing, biometrics completion, or visa issuance.
- This independent project provides workflow tools and references. It is unaffiliated with IRCC, provides no legal service or translation certification, and makes no approval claim.

See the [official rules and their scope](skills/canada-visa-diy/references/official-sources.md). Keep all real records outside Git and CI. [Security and release audit](SECURITY.md)

## Related projects and acknowledgments

[Yuwangzhi/canada-conference-visa-skill](https://github.com/Yuwangzhi/canada-conference-visa-skill/tree/5f25aa292183ca9bd74cbefa759530bfc227c40e) provides both DIY guidance and agency delivery review, with a conference and GCKey emphasis, upload checking, numbered delivery packaging, privacy checks, and templates. It informed the scope comparison. This project implements its own case state, document checks and Portal draft/resumption workflow. The reference implementation and templates were reviewed without copying their code or text.

[MIT License](LICENSE)
