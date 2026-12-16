# Changelog

## 0.1.0 (2026-12-16)

- Initial release with unified `RecallNotice` model and zero-dependency parsers for:
  - EU Safety Gate (`eu_safety_gate`)
  - France RappelConso V2 (`rappelconso`)
  - UK OPSS / GOV.UK (`uk_opss`)
  - Canada Health Canada / CFIA (`canada_recalls`)
  - US NHTSA (`us_nhtsa`: Socrata recent feed, vehicle lookup, and campaign lookup)
- Built-in privacy sanitization (Outlook SafeLinks unwrapping and contact redaction).
- CLI (`open-recalls sources`, `open-recalls fetch`).
