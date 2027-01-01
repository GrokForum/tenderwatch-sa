# Neutral wording for documentation and change records

- Environment: DEV
- Type: normal change
- Pre-change commit: `58c1cb5fc7098c53cd9a38db9d2d255a36085fa6`

## Classification

The existing build and publishing tools generate and publish the register site. They do not provide an approved way to publish edits to historical change records and repository documentation. This batch therefore follows the normal change process.

## Scope

Rewrite public wording in the repository's Markdown documentation, including change and process records and the status history. Replace process discussion with neutral descriptions of the resulting rules and events, replace local filesystem paths with relative paths or neutral descriptions, and use plain descriptions instead of change identifiers. Rename documentation records to descriptive names and update links between documents.

This change also updates the few existing code and test references to renamed documents, so the documentation change works on its own. All other configuration, data files, code, tests and CI are handled in a separate change based on this one. That later change renames code and configuration files together with the documentation references to them.

## Unchanged

The ten shared privacy rules, source links, privacy redactions, data values, dates, commits and factual history remain. No change record is deleted. No site is published and no publishing setting changes.

## Verification and rollback

Run the full test suite, data-quality and site checks, and a scan of the full committed tree and built site. Compare source links and privacy text before and after. Roll back with a forward revert of this change, after reverting the dependent code change if that has also been applied.

The detailed verification results for the finished branch are recorded in the corresponding pull request.
