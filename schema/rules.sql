-- Traceability gaps, CAPA closure gates and calculation checks. Baseline v1.1: stricter gates and closure triggers. See CHANGELOG.md.
CREATE VIEW v_trace_gap AS
SELECT 'T-01' rule_id,'user_need' record_table,un_id record_id FROM user_need WHERE un_id NOT IN (SELECT un_id FROM link_need_input)
UNION ALL SELECT 'T-02','design_input',di_id FROM design_input WHERE di_id NOT IN (SELECT di_id FROM link_input_output)
UNION ALL SELECT 'T-03','design_input',di_id FROM design_input WHERE di_id NOT IN (SELECT di_id FROM link_input_verification)
UNION ALL SELECT 'T-04','risk_scenario',risk_id FROM risk_scenario WHERE priority='HIGH' AND risk_id NOT IN (SELECT risk_id FROM link_risk_control)
UNION ALL SELECT 'T-05','risk_control',control_id FROM risk_control WHERE control_id NOT IN (SELECT control_id FROM link_control_verification)
UNION ALL SELECT 'T-06','user_need',un_id FROM user_need WHERE un_id NOT IN (SELECT un_id FROM link_need_validation)
UNION ALL SELECT 'T-07','complaint',complaint_id FROM complaint WHERE risk_id IS NULL
UNION ALL SELECT 'T-08','capa',capa_id FROM capa WHERE capa_id NOT IN (SELECT capa_id FROM risk_revision WHERE capa_id IS NOT NULL)
UNION ALL SELECT 'T-09','risk_control',control_id FROM risk_control WHERE control_id NOT IN (SELECT control_id FROM link_control_input)
UNION ALL SELECT 'T-10','risk_scenario',risk_id FROM risk_scenario WHERE use_condition='FAULT' AND risk_id NOT IN (SELECT risk_id FROM fmea_line)
UNION ALL SELECT 'T-11',l.owner_table,l.owner_id FROM claim_link l JOIN evidence_claim e USING(claim_id) WHERE e.verification_status IN ('SECONDARY_ONLY','UNVERIFIED')
UNION ALL SELECT 'T-12','qms_process',process_id FROM qms_process WHERE priority='MVP' AND process_id NOT IN (SELECT process_id FROM qms_link);

-- One row per CAPA and gate. blockers = number of records preventing the gate from passing.
CREATE VIEW v_capa_gate AS
SELECT c.capa_id,'G-01' gate_id,(TRIM(COALESCE(c.problem_statement,''),char(9,10,13,32))='')+(TRIM(COALESCE(c.trigger_rule,''),char(9,10,13,32))='')+(TRIM(COALESCE(c.scope,''),char(9,10,13,32))='') blockers FROM capa c
UNION ALL SELECT c.capa_id,'G-02',(SELECT COUNT(*)=0 FROM link_capa_complaint l WHERE l.capa_id=c.capa_id)+(SELECT COUNT(*) FROM link_capa_complaint l JOIN complaint x USING(complaint_id) WHERE l.capa_id=c.capa_id AND x.investigation_status='IN_PROGRESS') FROM capa c
UNION ALL SELECT c.capa_id,'G-03',(c.root_cause_status<>'CONFIRMED')+(TRIM(COALESCE(c.root_cause,''),char(9,10,13,32))='') FROM capa c
UNION ALL SELECT c.capa_id,'G-04',(SELECT COUNT(*)=0 FROM capa_action a WHERE a.capa_id=c.capa_id AND a.action_type='CORRECTIVE')+(SELECT COUNT(*) FROM capa_action a WHERE a.capa_id=c.capa_id AND (a.status<>'COMPLETED_SIMULATED' OR NOT EXISTS(SELECT 1 FROM evidence_item e WHERE e.action_id=a.action_id) OR EXISTS(SELECT 1 FROM evidence_item e WHERE e.action_id=a.action_id AND e.evidence_status='MISSING'))) FROM capa c
UNION ALL SELECT c.capa_id,'G-05',(SELECT COUNT(*)=0 FROM capa_action a WHERE a.capa_id=c.capa_id AND a.ver_id IS NOT NULL)+(SELECT COUNT(DISTINCT v.ver_id) FROM capa_action a JOIN verification_activity v USING(ver_id) WHERE a.capa_id=c.capa_id AND v.result_status<>'TEST_FIXTURE_PASS') FROM capa c
UNION ALL SELECT c.capa_id,'G-06',(SELECT COUNT(*)=0 FROM effectiveness_check f WHERE f.capa_id=c.capa_id)+(SELECT COUNT(*) FROM effectiveness_check f WHERE f.capa_id=c.capa_id AND (f.result_status<>'TEST_FIXTURE_PASS' OR NOT EXISTS(SELECT 1 FROM evidence_item e WHERE e.eff_id=f.eff_id) OR EXISTS(SELECT 1 FROM evidence_item e WHERE e.eff_id=f.eff_id AND e.evidence_status='MISSING'))) FROM capa c
UNION ALL SELECT c.capa_id,'G-07',(SELECT COUNT(*)=0 FROM link_capa_risk l WHERE l.capa_id=c.capa_id)+(SELECT COUNT(*) FROM link_capa_risk l WHERE l.capa_id=c.capa_id AND NOT EXISTS(SELECT 1 FROM risk_revision r WHERE r.risk_id=l.risk_id AND r.capa_id=c.capa_id AND r.revision_type='POST_CAPA_TARGET' AND r.status='APPROVED_SIMULATED')) FROM capa c
UNION ALL SELECT c.capa_id,'G-08',(SELECT COUNT(*) FROM link_capa_complaint l JOIN complaint x USING(complaint_id) WHERE l.capa_id=c.capa_id AND (x.reporting_decision='PENDING' OR (TRIM(COALESCE(x.reporting_rationale,''),char(9,10,13,32))=''))) FROM capa c
UNION ALL SELECT c.capa_id,'G-09',(SELECT COUNT(*) FROM link_capa_ncr l JOIN nonconformance n USING(ncr_id) WHERE l.capa_id=c.capa_id AND n.status<>'CLOSED') FROM capa c
UNION ALL SELECT c.capa_id,'G-10',((TRIM(COALESCE(c.approver_role,''),char(9,10,13,32))='') OR UPPER(TRIM(c.approver_role))=UPPER(TRIM(c.owner_role)))+0 FROM capa c;

CREATE TRIGGER trg_capa_close BEFORE UPDATE ON capa WHEN NEW.status='CLOSED_SIMULATED' AND OLD.status<>'CLOSED_SIMULATED'
BEGIN SELECT RAISE(ABORT,'CAPA closure blocked: see v_capa_gate') WHERE EXISTS(SELECT 1 FROM v_capa_gate WHERE capa_id=OLD.capa_id AND blockers>0); END;
CREATE TRIGGER trg_capa_insert BEFORE INSERT ON capa WHEN NEW.status='CLOSED_SIMULATED'
BEGIN SELECT RAISE(ABORT,'A CAPA cannot be created as closed'); END;

-- v1.1: trg_capa_close judges the record before the update. These triggers judge the result, so one UPDATE
-- cannot close a CAPA and break a gate, and a later change cannot break a gate of a closed CAPA.
CREATE VIEW v_closed_capa_broken AS
SELECT c.capa_id,g.gate_id FROM capa c JOIN v_capa_gate g USING(capa_id) WHERE c.status='CLOSED_SIMULATED' AND g.blockers>0;

CREATE TRIGGER trg_closed_capa_update AFTER UPDATE ON capa WHEN NEW.status='CLOSED_SIMULATED'
BEGIN SELECT RAISE(ABORT,'CAPA closure blocked: the change breaks a gate') WHERE EXISTS(SELECT 1 FROM v_closed_capa_broken); END;

-- The same rule after any change to a table that a gate reads.
CREATE TRIGGER trg_closed_link_capa_complaint_insert AFTER INSERT ON link_capa_complaint WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_complaint_update AFTER UPDATE ON link_capa_complaint WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_complaint_delete AFTER DELETE ON link_capa_complaint WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_ncr_insert AFTER INSERT ON link_capa_ncr WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_ncr_update AFTER UPDATE ON link_capa_ncr WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_ncr_delete AFTER DELETE ON link_capa_ncr WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_risk_insert AFTER INSERT ON link_capa_risk WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_risk_update AFTER UPDATE ON link_capa_risk WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_link_capa_risk_delete AFTER DELETE ON link_capa_risk WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_capa_action_insert AFTER INSERT ON capa_action WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_capa_action_update AFTER UPDATE ON capa_action WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_capa_action_delete AFTER DELETE ON capa_action WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_effectiveness_check_insert AFTER INSERT ON effectiveness_check WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_effectiveness_check_update AFTER UPDATE ON effectiveness_check WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_effectiveness_check_delete AFTER DELETE ON effectiveness_check WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_evidence_item_insert AFTER INSERT ON evidence_item WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_evidence_item_update AFTER UPDATE ON evidence_item WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_evidence_item_delete AFTER DELETE ON evidence_item WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_complaint_insert AFTER INSERT ON complaint WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_complaint_update AFTER UPDATE ON complaint WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_complaint_delete AFTER DELETE ON complaint WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_nonconformance_insert AFTER INSERT ON nonconformance WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_nonconformance_update AFTER UPDATE ON nonconformance WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_nonconformance_delete AFTER DELETE ON nonconformance WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_verification_activity_insert AFTER INSERT ON verification_activity WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_verification_activity_update AFTER UPDATE ON verification_activity WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_verification_activity_delete AFTER DELETE ON verification_activity WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_risk_revision_insert AFTER INSERT ON risk_revision WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_risk_revision_update AFTER UPDATE ON risk_revision WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;
CREATE TRIGGER trg_closed_risk_revision_delete AFTER DELETE ON risk_revision WHEN EXISTS(SELECT 1 FROM v_closed_capa_broken) BEGIN SELECT RAISE(ABORT,'Change blocked: it breaks a gate of a closed CAPA'); END;

-- v1.1: a CAPA can wait for its effectiveness check only when all its actions are completed (DF-03).
CREATE TRIGGER trg_capa_effectiveness AFTER UPDATE ON capa WHEN NEW.status='EFFECTIVENESS_PENDING'
BEGIN SELECT RAISE(ABORT,'Effectiveness check blocked: an action is not completed') WHERE EXISTS(SELECT 1 FROM capa_action WHERE capa_id=NEW.capa_id AND status<>'COMPLETED_SIMULATED'); END;

-- v1.1: claim_link.owner_id can point to several tables, so a trigger does the work of a foreign key.
CREATE VIEW v_claim_owner AS
SELECT 'device_profile' owner_table,field_id owner_id FROM device_profile
UNION ALL SELECT 'class_pathway',row_id FROM class_pathway
UNION ALL SELECT 'eu_class_decision',CAST(step AS TEXT) FROM eu_class_decision
UNION ALL SELECT 'readiness_item',item_id FROM readiness_item
UNION ALL SELECT 'readiness_overlay',item_id FROM readiness_overlay
UNION ALL SELECT 'design_input',di_id FROM design_input
UNION ALL SELECT 'risk_scenario',risk_id FROM risk_scenario
UNION ALL SELECT 'capa',capa_id FROM capa;

CREATE TRIGGER trg_claim_link_insert BEFORE INSERT ON claim_link WHEN NOT EXISTS(SELECT 1 FROM v_claim_owner WHERE owner_table=NEW.owner_table AND owner_id=NEW.owner_id)
BEGIN SELECT RAISE(ABORT,'claim_link points to a missing record'); END;
CREATE TRIGGER trg_claim_link_update BEFORE UPDATE ON claim_link WHEN NOT EXISTS(SELECT 1 FROM v_claim_owner WHERE owner_table=NEW.owner_table AND owner_id=NEW.owner_id)
BEGIN SELECT RAISE(ABORT,'claim_link points to a missing record'); END;

-- Independent recalculation of the risk register. Must match the stored values.
CREATE VIEW v_risk_check AS
WITH k AS (SELECT r.*,p.shift,MIN(3,COALESCE((SELECT SUM(p1_credit) FROM link_risk_control l WHERE l.risk_id=r.risk_id),0)) credit FROM risk_scenario r JOIN p2_level p USING(p2_class)),
 q AS (SELECT *,MAX(1,p1_initial-shift) p0,MAX(1,p1_initial-credit) t1,MAX(1,MAX(1,p1_initial-credit)-shift) tp FROM k)
SELECT q.risk_id,q.p0 calc_probability_initial,a.level calc_level_initial,q.t1 calc_p1_target,q.tp calc_probability_target,b.level calc_level_target,
 (q.p0=q.probability_initial AND a.level=q.level_initial AND q.t1=q.p1_target AND q.tp=q.probability_target AND b.level=q.level_target) matches
FROM q JOIN risk_matrix a ON a.severity=q.severity AND a.probability=q.p0 JOIN risk_matrix b ON b.severity=q.severity AND b.probability=q.tp;

-- Simulated signal rule SR-01: 3 or more complaints with one problem code in 90 days, or any alleged injury.
CREATE VIEW v_signal AS
SELECT c.problem_code,COUNT(*) total,SUM(c.injury_alleged='YES') alleged_injuries,
 (SELECT MAX(n) FROM (SELECT (SELECT COUNT(*) FROM complaint y WHERE y.problem_code=x.problem_code AND julianday(y.date_received)-julianday(x.date_received) BETWEEN 0 AND 90) n FROM complaint x WHERE x.problem_code=c.problem_code)) max_in_90_days
FROM complaint c GROUP BY c.problem_code;
