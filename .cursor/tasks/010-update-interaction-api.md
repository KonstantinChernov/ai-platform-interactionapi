# Task 010 - Update interaction api

Goal
Remove /rasa and /llm endpoint and move logic to /interactions

Scope
- Remove endpoints /rasa and /llm (listing and by id)
- Create only one endpoint for all interactions /interactions and /interactions/{id}
- Add filters from old two endpoints
- Get project by id (passed in filters), get interaction for it
- If project has dialog_type RASA - get rasa_meta for it, if LLM - llm_meta
- The same logic for crm field and deltam_meta and genesys_meta
- Get ONLY necessary metas, dont join everything 

Requirements
- Use data-model.md
- Use docs/adr guidelines
- Swagger/OpenAPI updated with request/response schemas and 400/401 error model

Deliverables
- There is only one edpoint for all interactions /interactions and /interactions/{id}
- Working filters
- Updated models and schemas
- Updated API
- Plan saved to `.cursor/plans/<number>-interactions-list.md` before implementation

Verification
- lint/typecheck/tests pass
- API appears in Swagger