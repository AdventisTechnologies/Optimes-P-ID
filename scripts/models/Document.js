/**
 * models/Document.js
 * 
 * Mongoose model for 'documents' collection (Current State).
 * Tracks the current stage, status, and current assignee of each document.
 * Update pattern: One record per document, updated on every workflow action.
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

const DocumentSchema = new Schema(
  {
    doc_id: { type: String, required: true, unique: true }, // e.g. PID-1001
    document_name: { type: String, required: true },
    revision: { type: String, default: '00' },
    file: {
      original_name: String,
      storage_path: String,
      mime_type: String,
      size: Number
    },
    originator: UserRef,
    reviewer: UserRef,
    manager: UserRef,
    current_stage: {
      type: String,
      enum: ['ORIGINATOR', 'REVIEWER', 'MANAGER', 'COMPLETED'],
      index: true
    },
    current_status: {
      type: String,
      enum: ['IN_PROGRESS', 'SUBMITTED', 'SENT_BACK', 'WITHDRAWN', 'APPROVED'],
      index: true
    },
    current_assignee: {
      type: new Schema(
        {
          user_id: String,
          name: String,
          role: String
        },
        { _id: false }
      ),
      default: null
    },
    last_action: String,
    last_action_at: Date,
    submitted_at: Date,
    approved_at: Date
  },
  {
    collection: 'documents',
    timestamps: true // adds createdAt, updatedAt
  }
);

// Compound and nested indexes (doc_id, current_stage, current_status indexed via field options)
DocumentSchema.index({ 'current_assignee.user_id': 1, current_status: 1 });

module.exports = mongoose.models.Document || mongoose.model('Document', DocumentSchema);
