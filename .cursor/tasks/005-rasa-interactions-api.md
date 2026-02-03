# Task 003 - Rasa interactions API

Goal
Implement get api for rasa interactions

Scope
- Implement GET, GET(listing) for rasa interactions
- IMplement filters by project, channel, date (start-end), phone number, status, source, result_call, all rasa fields
- Tables: project, channel, interaction, interaction_quality_control, message, rasa_meta
- For listing return short information abouut interaction, for concrete - full data 

Requirements
- Use docs/adr guidelines
- Swagger/OpenAPI updated with request/response schemas and 400/401 error model

Deliverables
- API route(s): GET `interactions/rasa`, GET `interactions/rasa/{id}`,
- Plan saved to `.cursor/plans/<number>-interactions-list.md` before implementation

Verification
- lint/typecheck/tests pass
- API appears in Swagger