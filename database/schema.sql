-- Only for a new dedicated schema.
CREATE TABLE IF NOT EXISTS `sys_role` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `sys_user` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `sys_organization` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `profile_rule` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `customer_source` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `customer_profile` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `crm_lead` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created),KEY ix_created(created),KEY ix_page(owner,created,rid),KEY ix_recent(created,rid)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `crm_follow_up` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created),KEY ix_created(created),KEY ix_page(owner,created,rid),KEY ix_recent(created,rid)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `knowledge_base` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `chat_session` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `chat_message` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `course_project` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `event_lecture` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `event_registration` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_info` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_score` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_admin_service` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_psych_profile` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_psych_record` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created),KEY ix_created(created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_psych_alert` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_feedback_ticket` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created),KEY ix_created(created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `application_progress` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `employee_daily_report` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created),KEY ix_created(created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `onboarding_guide` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `todo_item` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `report_generation` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `report_schedule` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `intent_config` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `overseas_life_knowledge` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `academic_deadline` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `notification_log` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `customer_identity` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `org_membership` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `access_grant` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `access_audit` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `service_event` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `profile_assessment` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `answer_evidence` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `consult_case` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `student_application` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `academic_reminder` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `client_organization` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `client_contact` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `service_order` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `order_participant` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `fee_standard_item` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `order_fee_item` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `fee_verification` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `delivery_milestone` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `acceptance_record` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `class_group` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `class_enrollment` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `lesson_session` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `attendance_record` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `completion_record` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `study_trip` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `trip_stop` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `contest_entry` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `contest_member` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `contest_review` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `training_room` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `trip_checkin` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `delivery_asset` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `prospect_profile` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created),KEY ix_page(owner,created,rid),KEY ix_recent(created,rid)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `formal_customer_profile` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created),KEY ix_page(owner,created,rid),KEY ix_recent(created,rid)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `prospect_assignment` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `contact_permission` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `agent_route_version` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `agent_review_event` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `conversion_weight_version` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `sales_attribution` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `faq_version` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `intake_batch` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `intake_item` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
CREATE TABLE IF NOT EXISTS `handoff_case` (
      rid CHAR(24) CHARACTER SET ascii PRIMARY KEY,
      owner VARCHAR(96) NOT NULL, state VARCHAR(40) NOT NULL,
      revision INT UNSIGNED NOT NULL DEFAULT 1, data JSON NOT NULL,
      refkey VARCHAR(190) NULL,created DATETIME(6) NOT NULL,updated DATETIME(6) NOT NULL,
      UNIQUE KEY ux_ref(refkey),KEY ix_owner(owner,state,updated),KEY ix_state(state,created)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
