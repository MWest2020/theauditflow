# organisation-style

## ADDED Requirements

### Requirement: Owner sets the organisation's look

The system SHALL let only an owner set the workspace's display name, logo and primary colour, store
them in the database under row-level security, apply them through CSS custom properties, and log each
change.

#### Scenario: Consultant tries to change the colour

- **WHEN** a consultant saves a colour
- **THEN** the API answers 403

### Requirement: Colours meet WCAG AA in both themes

The system SHALL refuse a primary colour, or a given dark-theme colour, when any pair the interface
draws with it is below 4.5:1 in the light or the dark theme, and SHALL say which pair and ratio.

#### Scenario: Light yellow

- **WHEN** an owner saves `#e8c547`
- **THEN** the API answers 422 `contrast_too_low` with the failing ratio, and nothing is stored

### Requirement: Logo cannot carry active content

The system SHALL accept only PNG and JPEG recognised by their signature and SVG rebuilt from an
allowlist without scripts, event handlers, external references or DOCTYPE, at most 200 KB, and SHALL
serve the logo with a sandboxing Content-Security-Policy.

#### Scenario: SVG with a script

- **WHEN** an owner uploads an SVG with a script element and an onload attribute
- **THEN** the stored logo has neither
