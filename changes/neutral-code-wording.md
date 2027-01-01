# Neutral wording for code, tests, data and configuration

- Environment: DEV
- Type: normal change
- Original repository commit: `58c1cb5fc7098c53cd9a38db9d2d255a36085fa6`
- Follows: `changes/neutral-documentation-wording.md`

## Scope

Rewrite wording in Python code, tests, CI comments, repository configuration, configuration notes and sample redaction notes. Rename tracked configuration, scripts and tests that carry change identifiers, and update references. Move hard-coded input locations to relative paths, resolved independently of the current working directory. Construct safety-detector patterns and synthetic safety-test strings at runtime, without exempting files or directories.

## Unchanged

Source links, including the public tender-source URL containing a double slash, privacy redactions, the ten shared privacy rules, award data values and publishing controls remain unchanged. Detection behaviour must remain the same. Fetching and publishing remain disabled by default.

## Verification and rollback

Run the full tests, data-quality gate, site build and checks, and scan the committed tree and built site. Compare generated site data with the previous version. Roll back with a forward revert of this change before reverting the preceding documentation change.

The detector and test values are constructed when the code runs. No allowlist entries are added.

The detailed verification results for the finished branch are recorded in the corresponding pull request.
