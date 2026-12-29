-- RegIntel 360 schema, baseline v1.1. Educational demonstrator; not a validated system.
-- v1.1 only tightens v1.0 rules. STRICT tables (SQLite 3.37+) reject text in number columns. See CHANGELOG.md.
PRAGMA foreign_keys = ON;

-- Regulatory and public-data claims (Phase 2 plus addendum)
CREATE TABLE evidence_claim (
  "claim_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(claim_id)<>''),
  "jurisdiction" TEXT,
  "topic" TEXT,
  "regulatory_claim" TEXT,
  "exact_section_or_page" TEXT,
  "source_title" TEXT,
  "official_source_url" TEXT,
  "document_version" TEXT,
  "date_checked" TEXT,
  "legal_status" TEXT,
  "verification_status" TEXT NOT NULL CHECK(verification_status IN ('VERIFIED_DIRECT','VERIFIED_EXTRACT','SECONDARY_ONLY','UNVERIFIED')),
  "notes" TEXT,
  "data_class" TEXT NOT NULL CHECK(data_class='PUBLIC_EVIDENCE'),
  "confirmed_by_me" TEXT NOT NULL CHECK(confirmed_by_me IN ('No','Yes'))
) STRICT;

-- Frozen fictional device profile
CREATE TABLE device_profile (
  "field_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(field_id)<>''),
  "field" TEXT,
  "frozen_value" TEXT,
  "basis_or_rationale" TEXT,
  "linked_claims" TEXT,
  "status" TEXT
) STRICT;

-- Classification and pathway comparison
CREATE TABLE class_pathway (
  "row_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(row_id)<>''),
  "aspect" TEXT,
  "us_fda" TEXT,
  "eu_mdr" TEXT,
  "india_cdsco" TEXT,
  "requirement_type" TEXT,
  "linked_claims" TEXT,
  "status" TEXT
) STRICT;

-- EU Rule 7 decision steps
CREATE TABLE eu_class_decision (
  "step" INTEGER PRIMARY KEY,
  "question" TEXT,
  "finding_for_ri360_pivc" TEXT,
  "result" TEXT,
  "source" TEXT,
  "linked_claims" TEXT
) STRICT;

-- QMSR, ISO 13485, India and MDR process map
CREATE TABLE qms_process (
  "process_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(process_id)<>''),
  "process" TEXT,
  "iso_13485_2016_clause" TEXT,
  "us_qmsr_or_cfr" TEXT,
  "india_fifth_schedule" TEXT,
  "eu_mdr" TEXT,
  "app_module" TEXT,
  "clause_check" TEXT,
  "priority" TEXT
) STRICT;

-- Candidate standards and applicability
CREATE TABLE standard (
  "std_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(std_id)<>''),
  "standard" TEXT,
  "subject_in_own_words" TEXT,
  "us_status" TEXT,
  "eu_status" TEXT,
  "applicability_to_ri360_pivc" TEXT,
  "rationale" TEXT,
  "open_check" TEXT
) STRICT;

-- Simulated readiness checklist (Phase 2 status preserved)
CREATE TABLE readiness_item (
  "item_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(item_id)<>''),
  "jurisdiction" TEXT,
  "item" TEXT,
  "basis" TEXT,
  "type" TEXT,
  "evidence_needed" TEXT,
  "simulated_status" TEXT NOT NULL CHECK(simulated_status IN ('NOT STARTED','NOT PERFORMED','SIMULATED DRAFT PLANNED')),
  "linked_claims" TEXT
) STRICT;

-- Issues from Phase 2 and Phase 3
CREATE TABLE issue (
  "issue_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(issue_id)<>''),
  "type" TEXT,
  "issue" TEXT,
  "effect" TEXT,
  "action" TEXT,
  "status" TEXT
) STRICT;

-- Public report counts by year
CREATE TABLE openfda_by_year (
  "year" INTEGER PRIMARY KEY,
  "total_reports" INTEGER,
  "malfunction" INTEGER,
  "injury" INTEGER,
  "death" INTEGER,
  "other_or_blank" INTEGER,
  "retraction_problem" INTEGER,
  "activation_problem" INTEGER,
  "date_retrieved" TEXT,
  "source_last_updated" TEXT,
  "data_class" TEXT NOT NULL CHECK(data_class='PUBLIC_EVIDENCE')
) STRICT;

-- Public product problem counts
CREATE TABLE openfda_problem (
  "product_problem" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(product_problem)<>''),
  "reports_2021_2025" INTEGER,
  "date_retrieved" TEXT,
  "source_last_updated" TEXT,
  "data_class" TEXT NOT NULL CHECK(data_class='PUBLIC_EVIDENCE')
) STRICT;

-- Extraction method rules
CREATE TABLE openfda_method (
  "step" INTEGER PRIMARY KEY,
  "topic" TEXT,
  "rule" TEXT,
  "reason_or_limit" TEXT
) STRICT;

-- Provenance class definitions
CREATE TABLE data_provenance (
  "data_class" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(data_class)<>''),
  "meaning" TEXT,
  "examples" TEXT,
  "id_prefix" TEXT,
  "colour_in_app" TEXT,
  "mandatory_label" TEXT,
  "rules" TEXT
) STRICT;

-- Deferred comparator devices
CREATE TABLE comparator (
  "device" TEXT NOT NULL CHECK(TRIM(device)<>''),
  "jurisdiction" TEXT NOT NULL CHECK(TRIM(jurisdiction)<>''),
  "provisional_class" TEXT,
  "basis" TEXT,
  "source_url" TEXT,
  "status" TEXT,
  "open_point" TEXT,
  PRIMARY KEY(device,jurisdiction)
) STRICT;

-- Your reading tasks
CREATE TABLE verification_task (
  "order" INTEGER PRIMARY KEY,
  "read_this" TEXT,
  "where" TEXT,
  "confirm_that" TEXT,
  "minutes" INTEGER,
  "blocks_next_phase" TEXT,
  "done" TEXT,
  "my_notes" TEXT
) STRICT;

-- Severity scale
CREATE TABLE severity_level (
  "severity" INTEGER PRIMARY KEY CHECK(severity BETWEEN 1 AND 5),
  "name" TEXT NOT NULL,
  "criterion" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION')
) STRICT;

-- Probability scale
CREATE TABLE probability_level (
  "probability" INTEGER PRIMARY KEY CHECK(probability BETWEEN 1 AND 5),
  "name" TEXT NOT NULL,
  "criterion" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION')
) STRICT;

-- Chance that the hazardous situation leads to harm
CREATE TABLE p2_level (
  "p2_class" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(p2_class)<>''),
  "shift" INTEGER NOT NULL CHECK(shift BETWEEN 0 AND 2),
  "meaning" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION')
) STRICT;

-- 25-cell acceptability lookup
CREATE TABLE risk_matrix (
  "severity" INTEGER NOT NULL REFERENCES severity_level(severity),
  "probability" INTEGER NOT NULL REFERENCES probability_level(probability),
  "level" TEXT NOT NULL CHECK(level IN ('ACCEPTABLE','REDUCE_FURTHER','UNACCEPTABLE')),
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION'),
  PRIMARY KEY(severity,probability)
) STRICT;

-- Risk register
CREATE TABLE risk_scenario (
  "risk_id" TEXT NOT NULL PRIMARY KEY CHECK(risk_id LIKE 'SIM-%'),
  "title" TEXT NOT NULL,
  "hazard" TEXT NOT NULL,
  "use_condition" TEXT NOT NULL CHECK(use_condition IN ('NORMAL_USE','FORESEEABLE_MISUSE','FAULT')),
  "sequence_of_events" TEXT NOT NULL,
  "hazardous_situation" TEXT NOT NULL,
  "harm" TEXT NOT NULL,
  "affected_person" TEXT NOT NULL,
  "severity" INTEGER NOT NULL REFERENCES severity_level(severity),
  "p1_initial" INTEGER NOT NULL REFERENCES probability_level(probability),
  "p2_class" TEXT NOT NULL REFERENCES p2_level(p2_class),
  "probability_initial" INTEGER NOT NULL REFERENCES probability_level(probability),
  "level_initial" TEXT NOT NULL,
  "priority" TEXT NOT NULL CHECK(priority IN ('HIGH','MEDIUM','LOW')),
  "p1_target" INTEGER NOT NULL,
  "probability_target" INTEGER NOT NULL,
  "level_target" TEXT NOT NULL,
  "residual_status" TEXT NOT NULL CHECK(residual_status='TARGET_NOT_DEMONSTRATED'),
  "benefit_risk_status" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Proposed risk controls
CREATE TABLE risk_control (
  "control_id" TEXT NOT NULL PRIMARY KEY CHECK(control_id LIKE 'SIM-%'),
  "description" TEXT NOT NULL,
  "control_type" TEXT NOT NULL CHECK(control_type IN ('INHERENT_DESIGN','PROTECTIVE_MEASURE','INFORMATION_FOR_SAFETY')),
  "status" TEXT NOT NULL CHECK(status='PROPOSED'),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- User needs
CREATE TABLE user_need (
  "un_id" TEXT NOT NULL PRIMARY KEY CHECK(un_id LIKE 'SIM-%'),
  "need" TEXT NOT NULL,
  "profile_field_id" TEXT NOT NULL REFERENCES device_profile(field_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Design inputs
CREATE TABLE design_input (
  "di_id" TEXT NOT NULL PRIMARY KEY CHECK(di_id LIKE 'SIM-%'),
  "requirement" TEXT NOT NULL,
  "std_id" TEXT REFERENCES standard(std_id),
  "criterion_source" TEXT NOT NULL,
  "criterion_status" TEXT NOT NULL CHECK(criterion_status='TO_BE_DEFINED'),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Design output placeholders
CREATE TABLE design_output (
  "do_id" TEXT NOT NULL PRIMARY KEY CHECK(do_id LIKE 'SIM-%'),
  "title" TEXT NOT NULL,
  "status" TEXT NOT NULL CHECK(status IN ('PLACEHOLDER','PROPOSED_BY_CAPA')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Proposed verification
CREATE TABLE verification_activity (
  "ver_id" TEXT NOT NULL PRIMARY KEY CHECK(ver_id LIKE 'SIM-%'),
  "title" TEXT NOT NULL,
  "method" TEXT NOT NULL CHECK(method IN ('TEST','ANALYSIS','INSPECTION','DEMONSTRATION')),
  "result_status" TEXT NOT NULL CHECK(result_status IN ('NOT_PERFORMED','TEST_FIXTURE_PASS','TEST_FIXTURE_FAIL')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Proposed validation
CREATE TABLE validation_activity (
  "val_id" TEXT NOT NULL PRIMARY KEY CHECK(val_id LIKE 'SIM-%'),
  "title" TEXT NOT NULL,
  "result_status" TEXT NOT NULL CHECK(result_status IN ('NOT_PERFORMED','TEST_FIXTURE_PASS','TEST_FIXTURE_FAIL')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Risk to control, with probability credit
CREATE TABLE link_risk_control (
  "risk_id" TEXT NOT NULL REFERENCES risk_scenario(risk_id),
  "control_id" TEXT NOT NULL REFERENCES risk_control(control_id),
  "p1_credit" INTEGER NOT NULL CHECK(p1_credit BETWEEN 0 AND 2),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(risk_id,control_id)
) STRICT;

-- User need to design input
CREATE TABLE link_need_input (
  "un_id" TEXT NOT NULL REFERENCES user_need(un_id),
  "di_id" TEXT NOT NULL REFERENCES design_input(di_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(un_id,di_id)
) STRICT;

-- Design input to output
CREATE TABLE link_input_output (
  "di_id" TEXT NOT NULL REFERENCES design_input(di_id),
  "do_id" TEXT NOT NULL REFERENCES design_output(do_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(di_id,do_id)
) STRICT;

-- Design input to verification
CREATE TABLE link_input_verification (
  "di_id" TEXT NOT NULL REFERENCES design_input(di_id),
  "ver_id" TEXT NOT NULL REFERENCES verification_activity(ver_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(di_id,ver_id)
) STRICT;

-- User need to validation
CREATE TABLE link_need_validation (
  "un_id" TEXT NOT NULL REFERENCES user_need(un_id),
  "val_id" TEXT NOT NULL REFERENCES validation_activity(val_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(un_id,val_id)
) STRICT;

-- Control to design input
CREATE TABLE link_control_input (
  "control_id" TEXT NOT NULL REFERENCES risk_control(control_id),
  "di_id" TEXT NOT NULL REFERENCES design_input(di_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(control_id,di_id)
) STRICT;

-- Control to verification
CREATE TABLE link_control_verification (
  "control_id" TEXT NOT NULL REFERENCES risk_control(control_id),
  "ver_id" TEXT NOT NULL REFERENCES verification_activity(ver_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(control_id,ver_id)
) STRICT;

-- Control to validation
CREATE TABLE link_control_validation (
  "control_id" TEXT NOT NULL REFERENCES risk_control(control_id),
  "val_id" TEXT NOT NULL REFERENCES validation_activity(val_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(control_id,val_id)
) STRICT;

-- FMEA lines linked to risks
CREATE TABLE fmea_line (
  "fmea_id" TEXT NOT NULL PRIMARY KEY CHECK(fmea_id LIKE 'SIM-%'),
  "item" TEXT NOT NULL,
  "function" TEXT NOT NULL,
  "failure_mode" TEXT NOT NULL,
  "local_effect" TEXT NOT NULL,
  "cause" TEXT NOT NULL,
  "risk_id" TEXT NOT NULL REFERENCES risk_scenario(risk_id),
  "control_id" TEXT NOT NULL REFERENCES risk_control(control_id),
  "severity" INTEGER NOT NULL CHECK(severity BETWEEN 1 AND 5),
  "occurrence" INTEGER NOT NULL CHECK(occurrence BETWEEN 1 AND 5),
  "detection" INTEGER NOT NULL CHECK(detection BETWEEN 1 AND 5),
  "action_priority" TEXT NOT NULL CHECK(action_priority IN ('HIGH','MEDIUM','LOW')),
  "rpn_reference" INTEGER NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Simulated complaints; fields follow US-10
CREATE TABLE complaint (
  "complaint_id" TEXT NOT NULL PRIMARY KEY CHECK(complaint_id LIKE 'SIM-%'),
  "device_name" TEXT NOT NULL,
  "date_received" TEXT NOT NULL CHECK(date(date_received) IS date_received),
  "udi_or_other_id" TEXT NOT NULL,
  "lot" TEXT NOT NULL CHECK(lot LIKE 'SIM-LOT-%'),
  "complainant_name" TEXT NOT NULL,
  "complainant_address" TEXT NOT NULL,
  "complainant_phone" TEXT NOT NULL,
  "description" TEXT NOT NULL,
  "problem_code" TEXT NOT NULL,
  "injury_alleged" TEXT NOT NULL CHECK(injury_alleged IN ('YES','NO')),
  "sample_status" TEXT NOT NULL CHECK(sample_status IN ('RETURNED','NOT_RETURNED')),
  "risk_id" TEXT REFERENCES risk_scenario(risk_id),
  "correction_taken" TEXT NOT NULL,
  "reply_to_complainant" TEXT NOT NULL,
  "investigation_status" TEXT NOT NULL CHECK(investigation_status IN ('IN_PROGRESS','COMPLETED_SIMULATED','NOT_REQUIRED_JUSTIFIED')),
  "reporting_decision" TEXT NOT NULL CHECK(reporting_decision IN ('PENDING','REPORTABLE_SIMULATED','NOT_REPORTABLE_SIMULATED')),
  "reporting_rationale" TEXT CHECK(reporting_decision='PENDING' OR TRIM(COALESCE(reporting_rationale,''),char(9,10,13,32))<>''),
  "us_30_day_date" TEXT NOT NULL CHECK(us_30_day_date IS date(date_received,'+30 days')),
  "eu_15_day_date" TEXT NOT NULL CHECK(eu_15_day_date IS date(date_received,'+15 days')),
  "india_15_day_date" TEXT NOT NULL CHECK(india_15_day_date IS date(date_received,'+15 days')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Simulated nonconformances
CREATE TABLE nonconformance (
  "ncr_id" TEXT NOT NULL PRIMARY KEY CHECK(ncr_id LIKE 'SIM-%'),
  "date_opened" TEXT NOT NULL CHECK(date(date_opened) IS date_opened),
  "source" TEXT NOT NULL,
  "do_id" TEXT NOT NULL REFERENCES design_output(do_id),
  "description" TEXT NOT NULL,
  "disposition" TEXT NOT NULL,
  "status" TEXT NOT NULL CHECK(status IN ('OPEN','CLOSED')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- CAPA header
CREATE TABLE capa (
  "capa_id" TEXT NOT NULL PRIMARY KEY CHECK(capa_id LIKE 'SIM-%'),
  "title" TEXT NOT NULL,
  "date_opened" TEXT NOT NULL CHECK(date(date_opened) IS date_opened),
  "owner_role" TEXT NOT NULL CHECK(owner_role GLOB 'SIM-ROLE-[A-Z]*' AND owner_role NOT GLOB '*[^A-Z-]*'),
  "approver_role" TEXT CHECK(approver_role GLOB 'SIM-ROLE-[A-Z]*' AND approver_role NOT GLOB '*[^A-Z-]*'),
  "problem_statement" TEXT,
  "trigger_rule" TEXT,
  "scope" TEXT,
  "root_cause" TEXT,
  "root_cause_status" TEXT NOT NULL CHECK(root_cause_status IN ('OPEN','HYPOTHETICAL','CONFIRMED')),
  "systemic_cause" TEXT,
  "status" TEXT NOT NULL CHECK(status IN ('OPEN','INVESTIGATION','ACTION_IN_PROGRESS','EFFECTIVENESS_PENDING','CLOSED_SIMULATED')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Investigation steps
CREATE TABLE capa_investigation (
  "inv_id" TEXT NOT NULL PRIMARY KEY CHECK(inv_id LIKE 'SIM-%'),
  "capa_id" TEXT NOT NULL REFERENCES capa(capa_id),
  "step" TEXT NOT NULL,
  "method" TEXT NOT NULL,
  "finding_type" TEXT NOT NULL CHECK(finding_type IN ('SIMULATED_SCENARIO','NOT_PERFORMED')),
  "finding" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Root cause hypotheses
CREATE TABLE capa_hypothesis (
  "hyp_id" TEXT NOT NULL PRIMARY KEY CHECK(hyp_id LIKE 'SIM-%'),
  "capa_id" TEXT NOT NULL REFERENCES capa(capa_id),
  "hypothesis" TEXT NOT NULL,
  "category" TEXT NOT NULL,
  "standing" TEXT NOT NULL CHECK(standing IN ('SUPPORTED_IN_SCENARIO','NOT_EXCLUDED','NOT_TESTED','CONFIRMED')),
  "basis" TEXT NOT NULL,
  "needed_to_resolve" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- CAPA actions
CREATE TABLE capa_action (
  "action_id" TEXT NOT NULL PRIMARY KEY CHECK(action_id LIKE 'SIM-%'),
  "capa_id" TEXT NOT NULL REFERENCES capa(capa_id),
  "action_type" TEXT NOT NULL CHECK(action_type IN ('CONTAINMENT','CORRECTIVE','PREVENTIVE')),
  "description" TEXT NOT NULL,
  "change_type" TEXT NOT NULL,
  "do_id" TEXT REFERENCES design_output(do_id),
  "ver_id" TEXT REFERENCES verification_activity(ver_id),
  "required_evidence" TEXT NOT NULL,
  "status" TEXT NOT NULL CHECK(status IN ('PLANNED','COMPLETED_SIMULATED')),
  "due_date" TEXT NOT NULL CHECK(date(due_date) IS due_date),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Effectiveness criteria set in advance
CREATE TABLE effectiveness_check (
  "eff_id" TEXT NOT NULL PRIMARY KEY CHECK(eff_id LIKE 'SIM-%'),
  "capa_id" TEXT NOT NULL REFERENCES capa(capa_id),
  "objective" TEXT NOT NULL,
  "criterion" TEXT NOT NULL,
  "minimum_basis" TEXT NOT NULL,
  "timing" TEXT NOT NULL,
  "result_status" TEXT NOT NULL CHECK(result_status IN ('NOT_PERFORMED','TEST_FIXTURE_PASS','TEST_FIXTURE_FAIL')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- Evidence required for closure
CREATE TABLE evidence_item (
  "evidence_id" TEXT NOT NULL PRIMARY KEY CHECK(evidence_id LIKE 'SIM-%'),
  "action_id" TEXT REFERENCES capa_action(action_id),
  "eff_id" TEXT REFERENCES effectiveness_check(eff_id),
  "title" TEXT NOT NULL,
  "evidence_status" TEXT NOT NULL CHECK(evidence_status IN ('MISSING','PRESENT_SIMULATED','TEST_FIXTURE')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  CHECK((action_id IS NULL)<>(eff_id IS NULL))
) STRICT;

-- CAPA to complaints
CREATE TABLE link_capa_complaint (
  "capa_id" TEXT NOT NULL REFERENCES capa(capa_id),
  "complaint_id" TEXT NOT NULL REFERENCES complaint(complaint_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(capa_id,complaint_id)
) STRICT;

-- CAPA to nonconformances
CREATE TABLE link_capa_ncr (
  "capa_id" TEXT NOT NULL REFERENCES capa(capa_id),
  "ncr_id" TEXT NOT NULL REFERENCES nonconformance(ncr_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(capa_id,ncr_id)
) STRICT;

-- CAPA to risks
CREATE TABLE link_capa_risk (
  "capa_id" TEXT NOT NULL REFERENCES capa(capa_id),
  "risk_id" TEXT NOT NULL REFERENCES risk_scenario(risk_id),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  PRIMARY KEY(capa_id,risk_id)
) STRICT;

-- Risk-file history
CREATE TABLE risk_revision (
  "revision_id" TEXT NOT NULL PRIMARY KEY CHECK(revision_id LIKE 'SIM-%'),
  "risk_id" TEXT NOT NULL REFERENCES risk_scenario(risk_id),
  "seq" INTEGER NOT NULL,
  "revision_type" TEXT NOT NULL CHECK(revision_type IN ('INITIAL_TARGET','INTERIM_AFTER_SIGNAL','POST_CAPA_TARGET')),
  "capa_id" TEXT REFERENCES capa(capa_id),
  "p1" INTEGER NOT NULL,
  "probability" INTEGER NOT NULL,
  "level" TEXT NOT NULL,
  "reason" TEXT NOT NULL,
  "status" TEXT NOT NULL CHECK(status IN ('SUPERSEDED','CURRENT','PROPOSED','APPROVED_SIMULATED')),
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED'),
  UNIQUE(risk_id,seq)
) STRICT;

-- Closure gate definitions
CREATE TABLE capa_gate (
  "gate_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(gate_id)<>''),
  "rule" TEXT NOT NULL,
  "tables_checked" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION')
) STRICT;

-- Traceability rule definitions
CREATE TABLE gap_rule (
  "rule_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(rule_id)<>''),
  "rule" TEXT NOT NULL,
  "severity" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION')
) STRICT;

-- Public recall facts (from Phase 2 signal_case)
CREATE TABLE public_recall (
  "recall_number" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(recall_number)<>''),
  "claim_id" TEXT NOT NULL REFERENCES evidence_claim(claim_id),
  "event_id" TEXT NOT NULL,
  "firm_initiated" TEXT NOT NULL,
  "fda_posted" TEXT NOT NULL,
  "recall_class" TEXT NOT NULL,
  "catalogue_ref" TEXT NOT NULL,
  "lot" TEXT NOT NULL,
  "k_number" TEXT NOT NULL,
  "quantity_units" INTEGER NOT NULL,
  "fda_determined_cause" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PUBLIC_EVIDENCE')
) STRICT;

-- The only bridge between public and simulated data
CREATE TABLE public_sim_link (
  "link_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(link_id)<>''),
  "claim_id" TEXT NOT NULL REFERENCES evidence_claim(claim_id),
  "risk_id" TEXT REFERENCES risk_scenario(risk_id),
  "capa_id" TEXT REFERENCES capa(capa_id),
  "relation" TEXT NOT NULL CHECK(relation='INFORMED_BY'),
  "statement" TEXT NOT NULL,
  CHECK((risk_id IS NULL)<>(capa_id IS NULL))
) STRICT;

-- Phase 3 progress on readiness items
CREATE TABLE readiness_overlay (
  "item_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(item_id)<>'') REFERENCES readiness_item(item_id),
  "phase3_status" TEXT NOT NULL CHECK(phase3_status IN ('NOT_STARTED','SIMULATED_INPUT_DEFINED','SIMULATED_DRAFT_EXISTS','PROPOSED_NOT_PERFORMED','CANNOT_BE_SIMULATED_COMPLETE')),
  "artefacts" TEXT,
  "data_class" TEXT NOT NULL CHECK(data_class='SIMULATED')
) STRICT;

-- QMS process to project table
CREATE TABLE qms_link (
  "process_id" TEXT NOT NULL REFERENCES qms_process(process_id),
  "table_name" TEXT NOT NULL CHECK(TRIM(table_name)<>''),
  "record_note" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION'),
  PRIMARY KEY(process_id,table_name)
) STRICT;

-- Record to evidence claim
CREATE TABLE claim_link (
  "owner_table" TEXT NOT NULL,
  "owner_id" TEXT NOT NULL,
  "claim_id" TEXT NOT NULL REFERENCES evidence_claim(claim_id),
  PRIMARY KEY(owner_table,owner_id,claim_id)
) STRICT;

-- Label for tables that have no data_class column (added in v1.1)
CREATE TABLE table_label (
  "table_name" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(table_name)<>''),
  "applied_label" TEXT NOT NULL CHECK(applied_label IN ('PUBLIC_EVIDENCE','SIMULATED','PROJECT_ASSUMPTION')),
  "reason" TEXT NOT NULL,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION')
) STRICT;

-- AI-assisted reading of the cited sources (added in v1.1). It never changes verification_status or confirmed_by_me.
CREATE TABLE ai_source_check (
  "claim_id" TEXT NOT NULL PRIMARY KEY CHECK(TRIM(claim_id)<>'') REFERENCES evidence_claim(claim_id),
  "checked_by" TEXT NOT NULL CHECK(checked_by='AI_ASSISTED'),
  "date_checked" TEXT NOT NULL CHECK(date(date_checked) IS date_checked),
  "result" TEXT NOT NULL CHECK(result IN ('SUPPORTED','PARTLY_SUPPORTED','NOT_CHECKED')),
  "source_read" TEXT NOT NULL CHECK(source_read LIKE 'https://%'),
  "passage" TEXT NOT NULL,
  "note" TEXT,
  "data_class" TEXT NOT NULL CHECK(data_class='PROJECT_ASSUMPTION')
) STRICT;
