/**
 * services/workflowService.js
 * 
 * Transition helper and state machine for P&ID document approvals.
 * Enforces:
 * 1. Valid transitions per Section 3 matrix
 * 2. Mandatory reason for SENT_BACK and WITHDRAWN
 * 3. Withdraw rule (only Originator while with Reviewer)
 * 4. Dual collection consistency (documents UPDATE + audit_logs INSERT)
 */

const Document = require('../models/Document');
const AuditLog = require('../models/AuditLog');
const crypto = require('crypto');

function auditSemanticHash(record) {
  const userId = (user) => String((user && (user.user_id || user.name)) || '').trim().toLowerCase();
  const semantic = {
    action: String(record.action || '').trim().toUpperCase(),
    action_by: userId(record.action_by),
    comments: String(record.comments || '').trim(),
    doc_id: String(record.doc_id || '').trim(),
    from_user: userId(record.from_user),
    new_status: String(record.new_status || '').trim().toUpperCase(),
    previous_status: String(record.previous_status || '').trim().toUpperCase(),
    reason: String(record.reason || '').trim(),
    revision: String(record.revision || '00').trim().toUpperCase(),
    stage: String(record.stage || '').trim().toUpperCase(),
    to_user: userId(record.to_user)
  };
  return crypto.createHash('sha256').update(JSON.stringify(semantic)).digest('hex');
}

// State transition validation matrix
const VALID_TRANSITIONS = [
  { actor: 'ORIGINATOR', action: 'UPLOADED', stageAfter: 'ORIGINATOR', statusAfter: 'IN_PROGRESS' },
  { actor: 'ORIGINATOR', action: 'INITIAL_CHECK', stageAfter: 'ORIGINATOR', statusAfter: 'IN_PROGRESS' },
  { actor: 'ORIGINATOR', action: 'SUBMITTED', stageAfter: 'REVIEWER', statusAfter: 'SUBMITTED' },
  { actor: 'ORIGINATOR', action: 'WITHDRAWN', stageAfter: 'ORIGINATOR', statusAfter: 'WITHDRAWN' },
  { actor: 'ORIGINATOR', action: 'RESUBMITTED', stageAfter: 'REVIEWER', statusAfter: 'SUBMITTED' },
  { actor: 'REVIEWER', action: 'REVIEW_STARTED', stageAfter: 'REVIEWER', statusAfter: 'IN_PROGRESS' },
  { actor: 'REVIEWER', action: 'SUBMITTED', stageAfter: 'MANAGER', statusAfter: 'SUBMITTED' },
  { actor: 'REVIEWER', action: 'SENT_BACK', stageAfter: 'ORIGINATOR', statusAfter: 'SENT_BACK' },
  { actor: 'REVIEWER', action: 'RESUBMITTED', stageAfter: 'MANAGER', statusAfter: 'SUBMITTED' },
  { actor: 'MANAGER', action: 'SENT_BACK', stageAfter: 'REVIEWER', statusAfter: 'SENT_BACK' },
  { actor: 'MANAGER', action: 'APPROVED', stageAfter: 'COMPLETED', statusAfter: 'APPROVED' }
];

/**
 * Validates a requested workflow transition
 */
function validateTransition(doc, { action, user, reason }) {
  if (!user || !user.role) {
    throw new Error('User role is required to perform a workflow transition');
  }

  const role = user.role.toUpperCase();
  const act = action.toUpperCase();

  // Find valid transition rule
  const rule = VALID_TRANSITIONS.find(
    (t) => t.actor === role && t.action === act
  );

  if (!rule) {
    throw new Error(`Invalid transition: Actor "${role}" cannot perform action "${act}"`);
  }

  // Reason rule: Mandatory for SENT_BACK and WITHDRAWN
  if ((act === 'SENT_BACK' || act === 'WITHDRAWN') && (!reason || !reason.trim())) {
    throw new Error(`Reason is required for action "${act}"`);
  }

  // Withdraw rule: Originator can withdraw ONLY while document is with Reviewer
  if (act === 'WITHDRAWN') {
    const isWithReviewer =
      doc.current_stage === 'REVIEWER' &&
      (doc.current_status === 'SUBMITTED' || doc.current_status === 'IN_PROGRESS');
    if (!isWithReviewer) {
      throw new Error(
        `Cannot withdraw: Document is currently in stage "${doc.current_stage}" (${doc.current_status}). It can only be withdrawn while with the Reviewer.`
      );
    }
  }

  return rule;
}

/**
 * Performs atomic state transition:
 * 1. Updates current state in 'documents'
 * 2. Inserts append-only audit row in 'audit_logs'
 */
async function transition(
  doc,
  { action, user, toUser, reason, comments, assignmentId, meta },
  session = null
) {
  // Validate action and transition rules
  const rule = validateTransition(doc, { action, user, reason });
  const now = new Date();
  const previousStatus = doc.current_status;

  // 1. UPDATE current state in 'documents'
  doc.current_stage = rule.stageAfter;
  doc.current_status = rule.statusAfter;
  doc.current_assignee = toUser ? { user_id: toUser.user_id, name: toUser.name, role: toUser.role } : null;
  doc.last_action = action;
  doc.last_action_at = now;

  if (action === 'SUBMITTED' || action === 'RESUBMITTED') {
    doc.submitted_at = now;
  }
  if (action === 'APPROVED') {
    doc.approved_at = now;
    doc.current_assignee = null;
  } else if (['IMPORTED', 'UPLOADED', 'SUBMITTED', 'RESUBMITTED'].includes(String(action).toUpperCase())) {
    doc.approved_at = undefined;
  }
  if (action === 'WITHDRAWN') {
    doc.current_assignee = null;
  }

  // 2. INSERT the audit row into 'audit_logs'
  const auditRow = {
    doc_id: doc.doc_id,
    revision: doc.revision,
    assignment_id: assignmentId,
    action,
    stage: rule.stageAfter,
    action_by: {
      user_id: user.user_id,
      name: user.name,
      role: user.role
    },
    from_user: {
      user_id: user.user_id,
      name: user.name,
      role: user.role
    },
    to_user: toUser
      ? { user_id: toUser.user_id, name: toUser.name, role: toUser.role }
      : null,
    previous_status: previousStatus,
    new_status: rule.statusAfter,
    reason: reason || null,
    comments: comments || null,
    meta: meta || null,
    action_at: now
  };

  const actionUpper = String(action || '').trim().toUpperCase();
  if (actionUpper === 'SUBMITTED' && String(user.role || '').toUpperCase() === 'ORIGINATOR') {
    const priorUpload = await AuditLog.findOne({
      doc_id: doc.doc_id,
      revision: doc.revision || '00',
      action: { $in: ['IMPORTED', 'UPLOADED'] }
    });
    if (!priorUpload) {
      await AuditLog.create([{
        doc_id: doc.doc_id,
        revision: doc.revision || '00',
        assignment_id: assignmentId,
        action: 'IMPORTED',
        stage: 'ORIGINATOR',
        action_by: auditRow.action_by,
        from_user: auditRow.action_by,
        to_user: auditRow.action_by,
        previous_status: null,
        new_status: 'IN_PROGRESS',
        reason: null,
        comments: 'Document imported before submission to reviewer',
        meta: meta || null,
        action_at: now
      }], session ? { session } : {});
    }
  }

  if (actionUpper === 'IMPORTED' || actionUpper === 'UPLOADED') {
    const priorImport = await AuditLog.findOne({
      doc_id: doc.doc_id,
      revision: doc.revision || '00',
      action: actionUpper
    }).sort({ action_at: 1 });
    if (priorImport) return { doc, auditRow: priorImport.toObject(), duplicate: true };
  }

  const semanticHash = auditSemanticHash(auditRow);
  const latest = await AuditLog.findOne({ doc_id: doc.doc_id }).sort({ action_at: -1, _id: -1 });
  if (latest && auditSemanticHash(latest.toObject()) === semanticHash) {
    return { doc, auditRow: latest.toObject(), duplicate: true };
  }
  const createOptions = session ? { session } : {};
  await AuditLog.create([auditRow], createOptions);

  const saveOptions = session ? { session } : {};
  await doc.save(saveOptions);

  return { doc, auditRow };
}

module.exports = {
  transition,
  validateTransition,
  VALID_TRANSITIONS
};
