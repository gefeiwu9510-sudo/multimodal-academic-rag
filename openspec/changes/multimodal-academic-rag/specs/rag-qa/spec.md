## ADDED Requirements

### Requirement: Single-paper scoped Q&A

The system SHALL answer questions scoped to one paper using only chunks and figures from that paper.

#### Scenario: Ask about current paper

- **WHEN** the user asks a question in single-paper reading mode
- **THEN** retrieval is filtered to the current `paper_id` only

### Requirement: Library-wide scoped Q&A

The system SHALL answer questions across all papers in the library when in library mode.

#### Scenario: Cross-paper search

- **WHEN** the user asks a question in library mode
- **THEN** retrieval searches all indexed papers and citations include `paper_title` to disambiguate sources

### Requirement: Cross-lingual retrieval

The system SHALL retrieve relevant English paper content when the user asks in Chinese (and vice versa).

#### Scenario: Chinese query over English paper

- **WHEN** the user asks a question in Chinese about an English PDF
- **THEN** the system returns relevant English chunks with comparable quality to same-language queries

### Requirement: Reranked retrieval

The system SHALL recall top-25 vector candidates and rerank to top-5 before generation.

#### Scenario: Rerank improves precision

- **WHEN** retrieval runs for any question
- **THEN** the system applies cross-encoder reranking and passes at most 5 chunks to the LLM

### Requirement: Grounded answer generation

The system SHALL generate answers using only retrieved context and refuse to fabricate facts not present in context.

#### Scenario: Insufficient context

- **WHEN** retrieved chunks do not contain information to answer the question
- **THEN** the system responds that the information is not found in the paper(s)

### Requirement: Structured citation output

The system SHALL return citations as structured JSON including `ref_id`, `type` (`text`|`table`|`figure`), `page`, and `label` where applicable.

#### Scenario: Table citation

- **WHEN** the answer references numeric data from a table
- **THEN** the citation includes `type: table`, `label` (e.g., `Table 2`), and `page`

#### Scenario: Library mode citation includes paper

- **WHEN** the answer cites content in library mode
- **THEN** each citation includes `paper_id` and `paper_title`

### Requirement: Figure linkage for display

The system SHALL determine figure IDs to display based on retrieved chunk `mentioned_labels`, caption similarity, and rerank results—not LLM free generation.

#### Scenario: Figure panel populated

- **WHEN** the user asks about experimental results shown in figures
- **THEN** the response includes up to 5 relevant figure IDs for the thumbnail panel

### Requirement: Bilingual response language

The system SHALL respond in the same language the user used for the question.

#### Scenario: Chinese question Chinese answer

- **WHEN** the user asks in Chinese
- **THEN** the answer text is in Chinese while citations reference original English source locations

### Requirement: Retrieval audit snapshot

The system SHALL store a retrieval snapshot (chunk IDs, scores, figure IDs) with each assistant message for debugging.

#### Scenario: Debug retrieval

- **WHEN** an assistant message is persisted
- **THEN** the message record includes the retrieval snapshot used for that answer
