---
status: draft
last_reviewed: 2026-12-21
---

# 0004: No source files are stored; quotes, metadata and hashes are

Decision status: proposed.

## Context

NFO-004 asks for a zero-retention option: source documents processed in memory, only metadata and
results kept. FO-015 requires the quote a finding rests on. FO-011 wants to skip unchanged documents.
NFO-013 wants 30 days of backups. A background job must survive a retry (NFO-009). These pull in
different directions.

## Decision

1. **Raw files are never persisted**, in any mode. Connector files are fetched into worker memory,
   extracted and dropped. A retry fetches again from the source.
2. **Uploads** have no source to fetch from again. They wait in an encrypted spool that is outside the
   write-ahead log and base backups, are deleted after extraction, and in any case after 24 hours.
   A lost or expired spool entry means uploading again.
3. **Kept by default:** extracted text, metadata, content hashes, claims, verified quotes, findings,
   decisions and notes. Text is kept so that a second standard, a contradiction check or a re-run does
   not need the source again.
4. **Zero-retention mode** (per workspace, production phase): extracted text is deleted when a scan
   closes. Kept: metadata, hashes, quotes with anchors, findings, decisions. Consequences, shown to
   the admin who turns it on: every scan fetches everything again; an unchanged document (same hash)
   is not re-assessed and its findings are marked "carried over from scan N"; contradiction checks see
   only documents fetched in the current scan.
5. **Quotes are customer content.** They are capped (600 characters each, three per finding, 40 claims
   per document) so the store of quotes cannot approach a copy of the document.
6. **Backups** hold what the database holds, for 30 days. A deletion removes data from the live
   database at once; it leaves backups when they expire. A content-free tombstone outside the database
   makes a restore delete it again. The stated promise is therefore "deleted from the live system now,
   from backups within the backup retention period".
7. **Wording.** "Source files are not stored" is true and may be said. "Nothing is stored" and
   "zero data retention" without qualification are false and are not used, on screen, in exports or on
   the website. The model provider's retention is a separate statement (ADR 0003).

## Rejected

- **Store nothing at all.** Then FO-015 cannot be met and the auditor cannot review a finding later.
- **Keep the source files, encrypted.** Simplest for retries, page images and re-extraction; turns the
  product into a copy of the customer's document store, which is what it promises not to be.
- **Keep files until the scan ends, on a volume.** State on disk, and files in volume snapshots.
- **Exclude quotes from backups.** Needs a second store with its own backup rules.

## Consequences

- No page preview of the original; the anchor tells the auditor where to look in their own system.
- A changed extractor cannot be applied to old documents without the source.
- Hashes and similarity fingerprints of deleted documents are deleted with them.
