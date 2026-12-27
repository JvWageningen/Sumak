## User impact

What changes for users? Include a brief example and any migration or rollback steps.

## Evidence

Which checks passed? Include a failure case and any unverified behavior.
For performance changes, compare the same workload before and after.

## Documentation

Update the README and CHANGELOG.md for user-visible changes. Describe changes to
network access, data retention or configuration if applicable.

## Project checks

Test concurrent edits using separate temporary accounts. Check recipe isolation and serving conversions. Keep model calls mocked and test migrations on a disposable library.
