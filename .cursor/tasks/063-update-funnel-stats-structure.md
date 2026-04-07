# Task 063 Update dayly funnel-stats structure

## Scope
- change format of dayly section for funnel-statistic
- new format is: 
"daily": [
  {
    "date": "2026-04-07",
    "campaigns": {
      "first_campaign_name": { ... },
      "second_campaign_name": { ... },
      "compilation": { ... }
    }
  }
]
- inside the  { ... } same structure as it was without field campaign and date: 
    {"start_interactions_count": 0,
      "active_interactions_count": 0,
      "active_rate_percent": 100,
      "link_provided_count": 0,
      "phone_provided_count": 0,
      "like": 0,
      "dislike": 0,
      "transfered_to_operator_count": 0,
      "transfered_to_operator_rate_percent": 100,
      "cr_ppot_percent": 100}
- Update "/funnel-statistics" response for dayly statistic
- add this task to commit

## Acceptance criteria
- new structure is compilated successfuly
- "/funnel-statistics" response and all related model are updated
- added all tests for new features
- update old tests related to funnel-statistic endpoind and related models
