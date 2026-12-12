# Security and publication

Keep applications, downloaded notices, screenshots and source documents in a private directory outside Git. Keep passwords, payment details, tokens, cookies, recovery codes and browser traces out of case files. The CLI reads local inputs and never transmits files.

Before public release, verify every intended file against `PUBLIC_FILES`. Audit the worktree, Git index and every revision reachable from local refs. Supply additional local private watchwords with `--blacklist` and keep that list outside the repository. Tool results contain diagnostic codes rather than detected values. Store inspection reports privately if they contain case details.

```sh
visa-diy audit . --mode worktree --allowlist PUBLIC_FILES
visa-diy audit . --mode index --allowlist PUBLIC_FILES
visa-diy audit . --mode history --allowlist PUBLIC_FILES
```

Check false negatives manually. PDFs, Office files, scanned pages, signatures and other binary artifacts can contain visual or hidden information. V0.1.0 publishes text source, docs and synthetic fixtures only. Runtime PDFs are generated under a private output directory. Any unexpected or unaudited candidate file blocks release. Check developer and committer metadata for private email before pushing.

Report vulnerabilities using GitHub’s private vulnerability reporting if available, or open a minimal issue requesting a private contact channel. Leave out attachments and applicant details.
