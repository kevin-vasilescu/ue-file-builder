# Data format

## Project file (`<device>.ue.json`)

UTF-8 JSON (a BOM is tolerated) with `schema` 1, `device`, optional `settings`, `user_groups`, `tasks`, `hazards` and `studies`. Ids match `[A-Za-z0-9_.-]+` and are unique within their list; mitigation ids are unique across the file.

Settings and defaults: `min_participants_per_group` 15, `acceptable_max` 4, `unacceptable_min` 10. They must satisfy 1 <= acceptable_max < unacceptable_min <= 25.

Each hazard has severity and probability from 1 to 5. `residual_probability` is required when the hazard has mitigations, defaults to probability otherwise, and must not exceed probability. Mitigation types are inherent_safety, protective_measure and information_for_safety.

## Results file (`results.csv`)

UTF-8 (BOM and CRLF tolerated) with the header `study,participant,group,task,outcome,note`. Outcomes are success, difficulty, close_call, use_error, assist and not_attempted. A participant belongs to one group per study, and each (study, participant, task) appears once. Non-success outcomes should carry a note; a missing note is a warning. Participant ids must be codes, never names.

The fictional PenFlow example is in `tests/fixtures/small/`.
