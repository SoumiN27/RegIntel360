-- Traceability gaps, CAPA closure gates and calculation checks.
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
SELECT c.capa_id,'G-01' gate_id,(COALESCE(c.problem_statement,'')='')+(COALESCE(c.trigger_rule,'')='')+(COALESCE(c.scope,'')='') blockers FROM capa c
UNION ALL SELECT c.capa_id,'G-02',(SELECT COUNT(*)=0 FROM link_capa_complaint l WHERE l.capa_id=c.capa_id)+(SELECT COUNT(*) FROM link_capa_complaint l JOIN complaint x USING(complaint_id) WHERE l.capa_id=c.capa_id AND x.investigation_status='IN_PROGRESS') FROM capa c
UNION ALL SELECT c.capa_id,'G-03',(c.root_cause_status<>'CONFIRMED')+0 FROM capa c
UNION ALL SELECT c.capa_id,'G-04',(SELECT COUNT(*)=0 FROM capa_action a WHERE a.capa_id=c.capa_id AND a.action_type='CORRECTIVE')+(SELECT COUNT(*) FROM capa_action a WHERE a.capa_id=c.capa_id AND (a.status<>'COMPLETED_SIMULATED' OR NOT EXISTS(SELECT 1 FROM evidence_item e WHERE e.action_id=a.action_id) OR EXISTS(SELECT 1 FROM evidence_item e WHERE e.action_id=a.action_id AND e.evidence_status='MISSING'))) FROM capa c
UNION ALL SELECT c.capa_id,'G-05',(SELECT COUNT(*)=0 FROM capa_action a WHERE a.capa_id=c.capa_id AND a.ver_id IS NOT NULL)+(SELECT COUNT(DISTINCT v.ver_id) FROM capa_action a JOIN verification_activity v USING(ver_id) WHERE a.capa_id=c.capa_id AND v.result_status<>'TEST_FIXTURE_PASS') FROM capa c
UNION ALL SELECT c.capa_id,'G-06',(SELECT COUNT(*)=0 FROM effectiveness_check f WHERE f.capa_id=c.capa_id)+(SELECT COUNT(*) FROM effectiveness_check f WHERE f.capa_id=c.capa_id AND (f.result_status<>'TEST_FIXTURE_PASS' OR NOT EXISTS(SELECT 1 FROM evidence_item e WHERE e.eff_id=f.eff_id) OR EXISTS(SELECT 1 FROM evidence_item e WHERE e.eff_id=f.eff_id AND e.evidence_status='MISSING'))) FROM capa c
UNION ALL SELECT c.capa_id,'G-07',(SELECT COUNT(*)=0 FROM link_capa_risk l WHERE l.capa_id=c.capa_id)+(SELECT COUNT(*) FROM link_capa_risk l WHERE l.capa_id=c.capa_id AND NOT EXISTS(SELECT 1 FROM risk_revision r WHERE r.risk_id=l.risk_id AND r.capa_id=c.capa_id AND r.revision_type='POST_CAPA_TARGET' AND r.status='APPROVED_SIMULATED')) FROM capa c
UNION ALL SELECT c.capa_id,'G-08',(SELECT COUNT(*) FROM link_capa_complaint l JOIN complaint x USING(complaint_id) WHERE l.capa_id=c.capa_id AND x.reporting_decision='PENDING') FROM capa c
UNION ALL SELECT c.capa_id,'G-09',(SELECT COUNT(*) FROM link_capa_ncr l JOIN nonconformance n USING(ncr_id) WHERE l.capa_id=c.capa_id AND n.status<>'CLOSED') FROM capa c
UNION ALL SELECT c.capa_id,'G-10',(COALESCE(c.approver_role,'')='' OR c.approver_role=c.owner_role)+0 FROM capa c;

CREATE TRIGGER trg_capa_close BEFORE UPDATE ON capa WHEN NEW.status='CLOSED_SIMULATED' AND OLD.status<>'CLOSED_SIMULATED'
BEGIN SELECT RAISE(ABORT,'CAPA closure blocked: see v_capa_gate') WHERE EXISTS(SELECT 1 FROM v_capa_gate WHERE capa_id=OLD.capa_id AND blockers>0); END;
CREATE TRIGGER trg_capa_insert BEFORE INSERT ON capa WHEN NEW.status='CLOSED_SIMULATED'
BEGIN SELECT RAISE(ABORT,'A CAPA cannot be created as closed'); END;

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
