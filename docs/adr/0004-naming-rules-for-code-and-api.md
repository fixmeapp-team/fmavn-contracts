# 0004. Naming rules: code follows the naming skill, the wire follows the API convention

- **Status**: Accepted
- **Date**: 2026-12-05
- **Tickets**: FMG-32, FMG-34, FMG-36

## Context

Every `fmavn-*` repository has a `naming-conventions` Claude Code skill: functions start with a verb, every name has at least two words, no irregular plurals, members ordered by visibility. Those rules make code searchable and unambiguous.

Applied to JSON, they would give `booking_status`, `booking_total` and `booking_code` on a booking resource, where the resource already gives the context. Short names were proposed to save bandwidth; responses are compressed, so the saving is negligible, but short names are still easier to read when the context is clear.

Generated clients copy API names into code, which would then break the two-word rule.

## Decision

- **Code**: names we choose follow the `naming-conventions` skill.
- **Wire** (JSON fields, paths, query parameters, enum values): follow [`api-naming.md`](../conventions/api-naming.md): short, descriptive full words where the resource gives the context (`status`, `total`, `code`), qualified only to tell things apart (`customer_id`, `partner_id`, `scheduled_at`, `started_at`).
- Names fixed by the API contract or generated clients are an exception in the naming skill: code keeps them as they are, and names we write around them still follow the skill.
- Field names are not shortened for bandwidth. Smaller payloads come from returning fewer fields.

## Consequences

- The naming skill in every repository lists the API contract as an exception (FMG-34).
- Mapping layers in the apps translate wire names into domain names where that helps (`status` → `bookingStatus`).
