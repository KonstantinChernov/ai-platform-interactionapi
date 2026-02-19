// Monitoring Backend Core - DBML schema (valid for dbdiagram.io)

// === ENUMS ===

Enum entity_type {
  VOICE
  CHAT
}

Enum source_type {
  ROBOT
  OPERATOR
}

Enum dialog_type {
  RASA
  LLM
}

Enum crm_type {
  DELTAM
  GENESYS
}

Enum speaker_role {
  USER
  BOT
  OPERATOR
}

Enum global_user_role {
  ADMIN
  USER
  VIEWER
}

Enum project_role {
  OWNER
  EDITOR
  VIEWER
}

// === TABLES ===

Table project {
  id uuid [pk, default: `uuid_generate_v4()`]
  name varchar(255) [not null]
  description text
  archived boolean [not null, default: false]
  parent_id uuid [ref: > project.id]
  crm crm_type
  dialog_type dialog_type
  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    parent_id [name: 'ix_project_parent_id']
    archived [name: 'ix_project_archived']
    name [name: 'ix_project_name']
    crm [name: 'ix_project_crm']
    dialog_type [name: 'ix_project_dialog_type']
  }
}

Table channel {
  id uuid [pk, default: `uuid_generate_v4()`]
  name varchar(255) [not null]

  aiph_project varchar(255)
  mapping varchar(255)
  agent varchar(255)
  script varchar(255)

  is_operator boolean [not null, default: false]
  is_test boolean [not null, default: false]
  is_active boolean [not null, default: true]

  project_id uuid [not null, ref: > project.id]
  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    project_id [name: 'ix_channel_project_id']
    is_active [name: 'ix_channel_is_active']
    (project_id, name) [name: 'ix_channel_project_name']
  }
}

Table interaction {
  id uuid [pk, default: `uuid_generate_v4()`]

  type entity_type [not null]
  source source_type [not null]
  crm_type crm_type

  project_id uuid [not null, ref: > project.id]
  channel_id uuid [ref: > channel.id]

  aiph_call_id varchar(255)
  aiph_rps_id varchar(255)
  aiph_rasa_id varchar(255)
  aiph_scenario_path varchar(500)
  aiph_channel varchar(255)

  status varchar(50)
  meta_data jsonb
  metric_steps jsonb
  events jsonb

  start_time timestamptz
  end_time timestamptz

  audio_url varchar(500)
  hangup_reason varchar(100)
  result_call text
  duration integer

  phone_number varchar(50)
  payload_name varchar(255)

  is_interrupted boolean [not null, default: false]
  is_fallback boolean [not null, default: false]
  is_empty boolean [not null, default: false]
  is_problem boolean [not null, default: false]
  is_error boolean [not null, default: false]

  error_type varchar(100)
  error_message varchar(500)

  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  rating varchar(10)
  feedback text
  feedback_created_at timestamptz [not null, default: `now()`]
  feedback_updated_at timestamptz [not null, default: `now()`]

  indexes {
    project_id [name: 'ix_interaction_project_id']
    start_time [name: 'ix_interaction_start_time']
    (project_id, start_time) [name: 'ix_interaction_project_start']
    (project_id, status, start_time) [name: 'ix_interaction_project_status_start']
    (project_id, phone_number, start_time) [name: 'ix_interaction_project_phone_start']
    (project_id, channel_id, start_time) [name: 'ix_interaction_project_channel_start']

    type [name: 'ix_interaction_type']
    source [name: 'ix_interaction_source']
    status [name: 'ix_interaction_status']

    aiph_call_id [name: 'ix_interaction_aiph_call_id']
    aiph_rps_id [name: 'ix_interaction_aiph_rps_id']
    aiph_rasa_id [name: 'ix_interaction_aiph_rasa_id']
    duration [name: 'ix_interaction_duration']
    hangup_reason [name: 'ix_interaction_hangup_reason']
    phone_number [name: 'ix_interaction_phone_number']
  }
}

Table message {
  id bigint [pk, increment]
  interaction_id uuid [not null, ref: > interaction.id]
  aiph_message_id uuid
  message_time timestamptz [not null, default: `now()`]
  role speaker_role
  content text
  meta_data jsonb
  feedback text
  rating varchar(10)
  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    interaction_id [name: 'ix_message_interaction_id']
    message_time [name: 'ix_message_message_time']
    (interaction_id, message_time) [name: 'ix_message_interaction_time']
    aiph_message_id [name: 'ix_message_aiph_message_id']
  }
}

Table interaction_quality_control {
  id bigint [pk, increment]
  interaction_id uuid [not null, ref: > interaction.id]
  reviewer_id uuid

  asr_score numeric
  asr_comment text
  asr_select numeric

  tts_score numeric
  tts_comment text
  tts_select numeric
  tts_error_type text
  tts_error_comment text
  tts_variable_handling boolean [not null, default: true]
  missing_tts_variables jsonb

  script_score numeric
  script_comment text
  script_select numeric
  script_error_type text
  script_error_comment text
  scenario_issue boolean
  scenario_issue_details text

  ai_score numeric
  ai_reasoning text

  call_result_correct boolean [not null, default: true]
  is_missing_greeting_farewell boolean [not null, default: false]
  manual_comments text

  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    interaction_id [name: 'ix_interaction_qc_interaction_id']
    reviewer_id [name: 'ix_interaction_qc_reviewer_id']
  }
}

Table deltam_meta {
  id bigint [pk, increment]
  interaction_id uuid [not null, unique, ref: - interaction.id]
  loan_id varchar(255)
  loan_name varchar(255)
  loan_sum varchar(255)
  meta_data jsonb
  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    interaction_id [name: 'ix_deltam_meta_interaction_id']
    loan_id [name: 'ix_deltam_meta_loan_id']
  }
}

Table genesys_meta {
  id bigint [pk, increment]
  interaction_id uuid [not null, unique, ref: - interaction.id]
  genesys_id varchar(255)
  genesys_name varchar(255)
  genesys_campaign varchar(255)
  genesys_call_uuid varchar(255)
  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    interaction_id [name: 'ix_genesys_meta_interaction_id']
    genesys_campaign [name: 'ix_genesys_meta_campaign']
    genesys_call_uuid [name: 'ix_genesys_meta_call_uuid']
    genesys_id [name: 'ix_genesys_meta_genesys_id']
  }
}

Table llm_meta {
  id bigint [pk, increment]
  interaction_id uuid [not null, unique, ref: - interaction.id]
  is_autoban boolean [not null, default: false]
  is_autocensor boolean [not null, default: false]
  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    interaction_id [name: 'ix_llm_meta_interaction_id']
    is_autoban [name: 'ix_llm_meta_is_autoban']
    is_autocensor [name: 'ix_llm_meta_is_autocensor']
  }
}

Table rasa_meta {
  id bigint [pk, increment]
  interaction_id uuid [not null, unique, ref: - interaction.id]
  rasa_steps jsonb
  created_at timestamptz [not null, default: `now()`]
  updated_at timestamptz [not null, default: `now()`]

  indexes {
    interaction_id [name: 'ix_rasa_meta_interaction_id']
  }
}
