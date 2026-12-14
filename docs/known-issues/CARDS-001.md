# CARDS-001 · Physical Cards creation against strict card_id

Open legacy compatibility issue. Independent of employee enrollment. See [M5.4 evidence](../../review/m54/VALIDATION.md).

The original PHP creation flow can insert NULL before a first scan. The baseline cards.card_id NOT NULL rejects that pending record with MariaDB 1048. A disposable nullable variant passing does not establish compatibility with the baseline.

Reproduce only in an isolated checkout using Python 3.13 and disposable MariaDB and PHP binaries:

    python -B review/m54/physical.py <mariadb-bin-directory> <php-executable>

Before closing, review the intended pending-card representation separately. Exercise pending creation, scan assignment with synthetic data, uniqueness, editing, deletion and rollback against both schema variants. Retain existing identifiers and permissions. Any schema or migration proposal needs separate approval. M5.6 makes no SQL or physical workflow change.
