/**
 * models/AuditLog.js
 * 
 * Mongoose model for 'audit_logs' collection (Append-Only History).
 * Full historical trail, one row per action taken.
 * Write pattern: INSERT only. Many rows per document, never changed or deleted.
 */

const mongoose = require('mongoose');
const { Schema } = mongoose;

const UserRef = {
  user_id: { type: String, required: true },
  name: { type: String, required: true },
  role: {
    type: String,
    enum: ['ORIGINATOR', 'REVIEWER', 'MANAGER'],
    required: true
  }
};

const AuditLogSchema = new Schema(
  {
    doc_id: { type: String, required: true, index: true },
    revision: String,
    assignment_id: { type: String, index: true }, // groups one hand-off
    action: {
      type: String,
      required: true,
      enum: [
        'UPLOADED',
        'IMPORTED',
        'INITIAL_CHECK',
        'SUBMITTED',
        'WITHDRAWN',
        'REVIEW_STARTED',
        'SENT_BACK',
        'RESUBMITTED',
        'APPROVED'
      ]
    },
    stage: {
      type: String,
      enum: ['ORIGINATOR', 'REVIEWER', 'MANAGER', 'COMPLETED']
    }, // stage after the action
    action_by: UserRef, // who did it
    from_user: UserRef, // who had it
    to_user: {
      type: new Schema(UserRef, { _id: false }),
      default: null
    }, // who has it next (null for withdraw & approve)
    previous_status: String,
    new_status: String,
    reason: String, // required for SENT_BACK and WITHDRAWN
    comments: String,
    meta: {
      ip_address: String,
      user_agent: String
    },
    action_at: {
      type: Date,
      default: Date.now,
      immutable: true,
      index: true
    }
  },
  {
    collection: 'audit_logs',
    versionKey: false
  }
);

// Compound and activity indexes (doc_id, assignment_id, action_at indexed via field options)
AuditLogSchema.index({ doc_id: 1, action_at: 1 });
AuditLogSchema.index({ 'action_by.user_id': 1, action_at: -1 });

// Append-only enforcement: block updates and deletes from application code
const blockedOps = [
  'updateOne',
  'updateMany',
  'findOneAndUpdate',
  'deleteOne',
  'deleteMany',
  'findOneAndDelete'
];

blockedOps.forEach((op) => {
  AuditLogSchema.pre(op, () => {
    throw new Error('audit_logs is append-only: updates and deletes are prohibited');
  });
});

module.exports = mongoose.models.AuditLog || mongoose.model('AuditLog', AuditLogSchema);
