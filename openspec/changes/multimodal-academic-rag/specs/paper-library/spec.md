## ADDED Requirements

### Requirement: Upload PDF to library

The system SHALL allow the user to upload a PDF file and add it to the personal paper library.

#### Scenario: Successful upload

- **WHEN** the user selects a valid PDF file and confirms upload
- **THEN** the system stores the file, creates a paper record with status `pending`, and returns the paper ID

#### Scenario: Invalid file rejected

- **WHEN** the user uploads a non-PDF file
- **THEN** the system rejects the upload with a clear error message

### Requirement: List and manage papers

The system SHALL display all papers in the library with title, upload date, parse status, and tags.

#### Scenario: View library

- **WHEN** the user opens the library page
- **THEN** the system lists all papers sorted by most recently uploaded

#### Scenario: Delete paper

- **WHEN** the user deletes a paper
- **THEN** the system removes the paper record, associated chunks, figures, vectors, and stored files

### Requirement: Tag papers

The system SHALL allow the user to add and remove tags on any paper (e.g., `NLP`, `待读`, `已读`).

#### Scenario: Add tag

- **WHEN** the user adds a tag to a paper
- **THEN** the tag is persisted and visible in the library list

### Requirement: Display parse status

The system SHALL show indexing status for each paper: `pending`, `processing`, `ready`, `failed`, or `partial`.

#### Scenario: Processing indicator

- **WHEN** a paper is being indexed
- **THEN** the library shows `processing` and the user cannot start Q&A until status is `ready` or `partial`

#### Scenario: Partial parse warning

- **WHEN** indexing completes with warnings (e.g., low-confidence tables)
- **THEN** the paper status is `partial` and warnings are visible on the paper detail view
