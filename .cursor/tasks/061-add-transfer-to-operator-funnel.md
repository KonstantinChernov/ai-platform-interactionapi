# Task 060 Add transfer to operator % to funnels stats

## Scope
- Get column "is_transfered_to_operator" from interaction table
- Add this count to "/funnel-statistics" the same as start_interactions_count  for example
- Count % of calls which were transfered to operator like transfered_to_operator/start_interactions_count * 100%
- Update "/funnel-statistics" response for dayly and summary statistic
- add this task to commit

## Acceptance criteria
- is_transfered_to_operator added to  sql query if it not yet
- "/funnel-statistics" response and all related model are updated
- added all tests for new features