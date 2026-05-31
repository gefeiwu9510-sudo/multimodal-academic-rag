## ADDED Requirements

### Requirement: In-app PDF rendering

The system SHALL render the uploaded PDF inside the application using pdf.js without requiring external download.

#### Scenario: Open paper reader

- **WHEN** the user opens a paper in reading mode
- **THEN** the PDF displays in the left panel with page navigation controls

### Requirement: Citation-driven page jump

The system SHALL navigate the PDF viewer to the cited page when the user clicks a citation link.

#### Scenario: Jump to cited page

- **WHEN** the user clicks a citation with `page: 6`
- **THEN** the PDF viewer scrolls to page 6

### Requirement: Bounding box highlight

The system SHALL overlay a highlight rectangle on the cited region when bbox metadata is available.

#### Scenario: Highlight figure region

- **WHEN** the user clicks a Figure citation with bbox metadata
- **THEN** the viewer shows a visible highlight box over the figure area on that page

#### Scenario: Highlight table region

- **WHEN** the user clicks a Table citation with bbox metadata
- **THEN** the viewer shows a visible highlight box over the table area on that page

### Requirement: Figure thumbnail panel

The system SHALL display retrieved figure thumbnails below the answer with page number labels.

#### Scenario: Thumbnail click navigates

- **WHEN** the user clicks a figure thumbnail in the answer panel
- **THEN** the PDF viewer jumps to that figure's page and highlights its bbox

### Requirement: Split reading layout

The system SHALL provide a split view with PDF viewer on one side and chat plus figure panel on the other.

#### Scenario: Reader layout

- **WHEN** the user enters single-paper reading mode
- **THEN** the UI shows PDF viewer and Q&A panel simultaneously without full-page reload
