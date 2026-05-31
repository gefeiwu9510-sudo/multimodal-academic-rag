## ADDED Requirements

### Requirement: Async PDF indexing

The system SHALL process uploaded PDFs asynchronously in a background job without blocking the upload response.

#### Scenario: Indexing lifecycle

- **WHEN** a PDF upload completes
- **THEN** the system transitions paper status from `pending` to `processing` to `ready`, `partial`, or `failed`

### Requirement: Extract section-aware text chunks

The system SHALL parse PDFs into text chunks with section title, page range, and body text.

#### Scenario: Chunk metadata

- **WHEN** indexing completes successfully
- **THEN** each text chunk includes `section`, `page_start`, `page_end`, and `mentioned_labels` (e.g., `Figure 3`, `Table 2`)

### Requirement: Extract tables as JSON

The system SHALL extract tables into canonical JSON format with `headers`, `rows`, `label`, `caption`, `page`, and `bbox`.

#### Scenario: Table JSON structure

- **WHEN** a table is detected in a PDF
- **THEN** the system stores a table record with `headers` (2D array), `rows` (2D array), and optional `meta.merged_cells` and `meta.warnings`

#### Scenario: Table indexed as chunk

- **WHEN** a table record is created
- **THEN** the system creates a chunk of type `table` with JSON stored canonically and Markdown derived for embedding text

### Requirement: Extract figures as image assets

The system SHALL extract figures as cropped images with thumbnail, caption, page, label, and normalized bbox.

#### Scenario: Figure asset creation

- **WHEN** a figure is detected in a PDF
- **THEN** the system stores full crop and thumbnail to object storage and creates a figure record with `label`, `caption`, `page`, and `bbox`

### Requirement: Store files in object storage

The system SHALL persist raw PDFs, figure crops, and thumbnails in Aliyun OSS (or configured object storage).

#### Scenario: File retrieval

- **WHEN** the frontend requests a figure thumbnail or PDF
- **THEN** the system serves the file from object storage via signed URL or proxy

### Requirement: Vector indexing

The system SHALL embed all text and table chunks and store vectors in Qdrant linked to chunk IDs.

#### Scenario: Post-index searchability

- **WHEN** paper status becomes `ready`
- **THEN** all chunks for that paper are searchable via vector similarity

### Requirement: Parse quality reporting

The system SHALL report parse statistics after indexing: chunk count, table count, figure count, and any warnings.

#### Scenario: Quality summary

- **WHEN** indexing completes
- **THEN** the paper detail view shows counts and warnings (e.g., `"2 tables with low confidence"`)
