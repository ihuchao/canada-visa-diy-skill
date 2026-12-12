# Private case state

Choose a user-authorized directory outside every Git checkout. Keep credentials, cookies, security answers and payment details out of the case. Restrict access, encrypt storage as appropriate and back up privately. Never send the directory to a public tool or CI.

| File under State | How to use it |
| --- | --- |
| case_facts.json | Each fact has a stable key, typed value, evidence ID, exact locator, status, user confirmation, ISO timestamp and optional conflict notes. `VERIFIED` requires an actual source file and pinned hash. `USER_CONFIRMED` can document facts available only from the applicant. |
| evidence_manifest.json | Map stable evidence IDs to a relative path, kind, verified flag and SHA-256. A compliance or special-form review record carries `subject_sha256` for the exact upload copy. Use new IDs for corrected evidence. |
| application_state.json | Stage, timestamp, synthetic flag and transition ledger. Use `visa-diy record-stage CASE STAGE EVIDENCE_ID` after verifying the evidence and matching its applicant/case. |
| upload_manifest.json | Record the live per-slot formats and byte limit, exact file and expected SHA-256/version, original and translation page maps, whether translation applies and why, formal translation evidence and actual visual-review hash. See the asset. |
| decision_log.jsonl | Append one JSON object per material decision. Include timestamp, field/slot, prior and new evidence IDs, reason, user confirmation and observed result. A chat transcript is unnecessary. |

The [case schema](../scripts/case.schema.json) defines the case-facts structure. Populate `required_fields` from the live checklist. Use `consistency_groups` for normalized values intended to be identical, such as applicant and passport name. Keep transliterations and addresses from different time periods out of identity groups unless they should agree. The timeline takes an inclusive month window. An ongoing activity covers through that window's end, and one-month overlaps can represent a within-month handover. Record the precision in notes. Dates in facts use ISO form and money uses decimal strings.

For state events, verify the source visually, set `verified: true`, and record its hash locally. The CLI checks presence, hash, event kind and allowed transition. It cannot authenticate an official file or prove the applicant acted. Skip biometrics stages when an official instruction or status indicates they are unnecessary. An appointment change requires a new confirmation, and cancellation returns to BIL with cancellation evidence. The decision, passport request, dispatch, issuance and return are distinct evidence. If a state check fails, recover the original hashed file or reconcile from official records before recording more events. Verify no process is active before removing a lock left by a crash.
