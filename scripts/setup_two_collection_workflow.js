/**
 * setup_two_collection_workflow.js
 * 
 * Initialization & Setup Script for Updated Workflow Audit Architecture
 * Based on: "Document Workflow Audit: MongoDB Design"
 * 
 * Target Database:
 *   - Read exclusively from MONGODB variable in .env (Optimes_p&id only)
 * 
 * Collections Created:
 *   - documents  (Current document state: UPDATE on every action, 1 row per doc)
 *   - audit_logs (Full immutable history: INSERT only, append-only)
 */

const mongoose = require('mongoose');
const DocumentModel = require('./models/Document');
const AuditLogModel = require('./models/AuditLog');
const { getMongoConfig } = require('./envConfig');

const { mongoUri: TARGET_MONGO_URI, dbName: TARGET_DB_NAME } = getMongoConfig();
const TARGET_DATABASES = [TARGET_MONGO_URI];

// Sample Document from Section 8 of PDF
const SAMPLE_DOCUMENT_PID1001 = {
  doc_id: 'PID-1001',
  document_name: 'Reactor Process P&ID',
  revision: '00',
  file: {
    original_name: 'reactor_pid.pdf',
    storage_path: 'docs/2026/11/PID-1001_rev00.pdf',
    mime_type: 'application/pdf',
    size: 482133
  },
  originator: {
    user_id: 'USR001',
    name: 'Arun',
    role: 'ORIGINATOR'
  },
  reviewer: {
    user_id: 'USR003',
    name: 'Kumar',
    role: 'REVIEWER'
  },
  manager: {
    user_id: 'USR004',
    name: 'Suresh',
    role: 'MANAGER'
  },
  current_stage: 'COMPLETED',
  current_status: 'APPROVED',
  current_assignee: null,
  last_action: 'APPROVED',
  last_action_at: new Date('2026-11-23T15:15:00.000Z'),
  submitted_at: new Date('2026-11-23T14:30:00.000Z'),
  approved_at: new Date('2026-11-23T15:15:00.000Z'),
  createdAt: new Date('2026-11-23T09:00:00.000Z'),
  updatedAt: new Date('2026-11-23T15:15:00.000Z')
};

// Sample 12 Audit Log Events from Section 9.1 & 9.2 of PDF
const SAMPLE_AUDIT_LOGS_PID1001 = [
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-001',
    action: 'UPLOADED',
    stage: 'ORIGINATOR',
    action_by: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    from_user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    to_user: null,
    previous_status: null,
    new_status: 'IN_PROGRESS',
    reason: null,
    comments: 'Initial P&ID drawing upload',
    meta: { ip_address: '103.21.58.14', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T09:00:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-001',
    action: 'INITIAL_CHECK',
    stage: 'ORIGINATOR',
    action_by: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    from_user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    to_user: null,
    previous_status: 'IN_PROGRESS',
    new_status: 'IN_PROGRESS',
    reason: null,
    comments: 'Completed initial symbol checks',
    meta: { ip_address: '103.21.58.14', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T09:20:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-002',
    action: 'SUBMITTED',
    stage: 'REVIEWER',
    action_by: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    from_user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    to_user: { user_id: 'USR002', name: 'Ravi', role: 'REVIEWER' },
    previous_status: 'IN_PROGRESS',
    new_status: 'SUBMITTED',
    reason: null,
    comments: 'Submitted for review',
    meta: { ip_address: '103.21.58.14', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T09:30:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-002',
    action: 'WITHDRAWN',
    stage: 'ORIGINATOR',
    action_by: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    from_user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    to_user: null,
    previous_status: 'SUBMITTED',
    new_status: 'WITHDRAWN',
    reason: 'Wrong reviewer selected',
    comments: 'Withdrawing incorrect assignment',
    meta: { ip_address: '103.21.58.14', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T09:45:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-003',
    action: 'SUBMITTED',
    stage: 'REVIEWER',
    action_by: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    from_user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    to_user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    previous_status: 'IN_PROGRESS',
    new_status: 'SUBMITTED',
    reason: null,
    comments: 'Re-assigned and submitted to Kumar',
    meta: { ip_address: '103.21.58.14', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T10:00:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-003',
    action: 'REVIEW_STARTED',
    stage: 'REVIEWER',
    action_by: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    from_user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    to_user: null,
    previous_status: 'SUBMITTED',
    new_status: 'IN_PROGRESS',
    reason: null,
    comments: 'Commencing engineering audit',
    meta: { ip_address: '103.21.58.22', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T10:15:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-003',
    action: 'SENT_BACK',
    stage: 'ORIGINATOR',
    action_by: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    from_user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    to_user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    previous_status: 'IN_PROGRESS',
    new_status: 'SENT_BACK',
    reason: 'Incorrect equipment tags',
    comments: 'Please correct equipment tags on line 304',
    meta: { ip_address: '103.21.58.22', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T11:00:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-004',
    action: 'RESUBMITTED',
    stage: 'REVIEWER',
    action_by: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    from_user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
    to_user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    previous_status: 'SENT_BACK',
    new_status: 'SUBMITTED',
    reason: null,
    comments: 'Tags corrected per reviewer notes',
    meta: { ip_address: '103.21.58.14', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T12:00:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-005',
    action: 'SUBMITTED',
    stage: 'MANAGER',
    action_by: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    from_user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    to_user: { user_id: 'USR004', name: 'Suresh', role: 'MANAGER' },
    previous_status: 'IN_PROGRESS',
    new_status: 'SUBMITTED',
    reason: null,
    comments: 'Review approved; forwarded for managerial sign-off',
    meta: { ip_address: '103.21.58.22', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T13:00:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-005',
    action: 'SENT_BACK',
    stage: 'REVIEWER',
    action_by: { user_id: 'USR004', name: 'Suresh', role: 'MANAGER' },
    from_user: { user_id: 'USR004', name: 'Suresh', role: 'MANAGER' },
    to_user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    previous_status: 'SUBMITTED',
    new_status: 'SENT_BACK',
    reason: 'Missing process specification',
    comments: 'Please add missing process specification',
    meta: { ip_address: '103.21.58.40', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T14:00:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-006',
    action: 'RESUBMITTED',
    stage: 'MANAGER',
    action_by: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    from_user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
    to_user: { user_id: 'USR004', name: 'Suresh', role: 'MANAGER' },
    previous_status: 'SENT_BACK',
    new_status: 'SUBMITTED',
    reason: null,
    comments: 'Process spec verified and attached',
    meta: { ip_address: '103.21.58.22', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T14:30:00.000Z')
  },
  {
    doc_id: 'PID-1001',
    revision: '00',
    assignment_id: 'ASN-006',
    action: 'APPROVED',
    stage: 'COMPLETED',
    action_by: { user_id: 'USR004', name: 'Suresh', role: 'MANAGER' },
    from_user: { user_id: 'USR004', name: 'Suresh', role: 'MANAGER' },
    to_user: null,
    previous_status: 'SUBMITTED',
    new_status: 'APPROVED',
    reason: null,
    comments: 'P&ID approved',
    meta: { ip_address: '103.21.58.40', user_agent: 'Mozilla/5.0' },
    action_at: new Date('2026-11-23T15:15:00.000Z')
  }
];

async function initializeDatabase(uri) {
  const dbName = TARGET_DB_NAME || uri.split('/').pop();
  console.log(`\n>>> Initializing Database: [ ${dbName} ] (from MONGODB in .env)`);
  const conn = await mongoose.createConnection(uri).asPromise();

  const Document = conn.model('Document', DocumentModel.schema);
  const AuditLog = conn.model('AuditLog', AuditLogModel.schema);

  // 1. Ensure indexes on 'documents'
  await Document.syncIndexes();
  console.log(`✓ Indexes synchronized on "${dbName}.documents"`);

  // 2. Ensure indexes on 'audit_logs'
  await AuditLog.syncIndexes();
  console.log(`✓ Indexes synchronized on "${dbName}.audit_logs"`);

  // 3. Seed Document PID-1001 (Optional, disabled by default to keep clean schema structure)
  if (process.env.SEED_SAMPLE_DATA === 'true') {
    const existingDoc = await Document.findOne({ doc_id: SAMPLE_DOCUMENT_PID1001.doc_id });
    if (!existingDoc) {
      await Document.create(SAMPLE_DOCUMENT_PID1001);
      console.log(`✓ Seeded sample document "PID-1001" into "${dbName}.documents"`);
    } else {
      console.log(`ⓘ Document "PID-1001" already present in "${dbName}.documents"`);
    }

    // 4. Seed Audit Logs
    const logCount = await AuditLog.countDocuments({ doc_id: SAMPLE_DOCUMENT_PID1001.doc_id });
    if (logCount === 0) {
      await AuditLog.insertMany(SAMPLE_AUDIT_LOGS_PID1001);
      console.log(`✓ Seeded 12 audit events into "${dbName}.audit_logs"`);
    } else {
      console.log(`ⓘ Audit events already present in "${dbName}.audit_logs" (${logCount} records)`);
    }
  } else {
    console.log(`ⓘ Keeping collections clean (no dummy data seeded). Schema structure and indexes ready.`);
  }

  const finalDocCount = await Document.countDocuments();
  const finalLogCount = await AuditLog.countDocuments();
  console.log(`Summary for [${dbName}]: documents=${finalDocCount}, audit_logs=${finalLogCount}`);

  await conn.close();
}

async function setupAllDatabases() {
  console.log('===========================================================');
  console.log('  Two-Collection Workflow Audit Architecture Setup         ');
  console.log('  Design: Document Workflow Audit (MongoDB)                ');
  console.log('===========================================================');

  for (const uri of TARGET_DATABASES) {
    await initializeDatabase(uri);
  }

  console.log('\n===========================================================');
  console.log('✓ All target databases initialized and synced successfully!');
  console.log('===========================================================');
}

if (require.main === module) {
  setupAllDatabases().catch((err) => {
    console.error('✗ Initialization error:', err);
    process.exit(1);
  });
}

module.exports = {
  setupAllDatabases,
  initializeDatabase,
  TARGET_DATABASES,
  SAMPLE_DOCUMENT_PID1001,
  SAMPLE_AUDIT_LOGS_PID1001
};
