# Changelog

## 0.2.0 · Knowledge and Resource Integration

- Route tasks to a public resource index and relevant guides.
- Add conference and document recovery guidance, six templates and bilingual navigation.
- Check source labels and links offline in CI. Run optional checks with `python check_resources.py --task conference`. The probe uses an eight-second timeout per attempt, one retry for selected temporary failures and no redirect following. VERIFIED here means a response was reachable. Review content and destinations before changing index metadata.

## 0.1.0

- Add the Canada Visa DIY Skill, scoped official references, and private case templates.
- Add local case validation, protected PDF handling, translation reconciliation, upload checks, and a public release audit.
- Add a synthetic case workflow, regression tests, Agent evaluation tasks, and Windows/Linux CI.
