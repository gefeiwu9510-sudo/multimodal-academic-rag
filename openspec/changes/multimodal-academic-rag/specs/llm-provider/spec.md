## ADDED Requirements

### Requirement: Selectable LLM provider

The system SHALL allow the user to choose between DeepSeek-V3 and Qwen-Max as the generation backend.

#### Scenario: Switch to DeepSeek

- **WHEN** the user selects DeepSeek-V3 in settings
- **THEN** subsequent Q&A requests use the DeepSeek API (`deepseek-chat` model)

#### Scenario: Switch to Qwen-Max

- **WHEN** the user selects Qwen-Max in settings
- **THEN** subsequent Q&A requests use the DashScope API (`qwen-max` model)

### Requirement: Unified adapter interface

The system SHALL route all LLM calls through a provider adapter implementing an OpenAI-compatible chat completions interface.

#### Scenario: Provider swap without code change

- **WHEN** the provider setting changes
- **THEN** no application code changes are required; only configuration and API endpoint/key differ

### Requirement: Separate API key configuration

The system SHALL support independent API keys for DeepSeek and DashScope configured via environment variables or settings UI.

#### Scenario: Missing API key

- **WHEN** the selected provider's API key is not configured
- **THEN** the system returns a clear error indicating which key is missing

### Requirement: Consistent generation parameters

The system SHALL use temperature 0–0.2 and the same structured JSON output schema regardless of selected provider.

#### Scenario: JSON output from either provider

- **WHEN** either DeepSeek-V3 or Qwen-Max generates an answer
- **THEN** the response conforms to `{answer, citations[], figure_ids[]}` schema

### Requirement: Provider persistence

The system SHALL persist the user's LLM provider choice across sessions.

#### Scenario: Setting survives reload

- **WHEN** the user reloads the application after changing provider
- **THEN** the previously selected provider remains active
