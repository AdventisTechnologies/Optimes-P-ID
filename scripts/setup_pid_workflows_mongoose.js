/**
 * setup_pid_workflows_mongoose.js
 * 
 * Mongoose Schema & Initialization Setup Script for 'pid_workflows'
 * Connection & DB loaded strictly from MONGODB in .env (Optimes_p&id)
 * Collection: pid_workflows
 */

const mongoose = require('mongoose');
const { getMongoConfig } = require('./envConfig');

const { mongoUri: MONGO_URI } = getMongoConfig();
const COLLECTION_NAME = process.env.MONGO_WORKFLOW_COLLECTION || 'pid_workflows';

// 1. Define Subdocument Schemas
const UserRefSchema = new mongoose.Schema(
  {
    user_id: { type: String, trim: true, default: null },
    name: { type: String, required: true, trim: true },
    role: { type: String, required: true, trim: true }
  },
  { _id: false }
);

const HistoryEventSchema = new mongoose.Schema(
  {
    assignment_id: { type: String, required: true, trim: true },
    action: { type: String, required: true, trim: true },
    action_by: { type: UserRefSchema, required: true },
    from_user: { type: UserRefSchema, default: null },
    to_user: { type: UserRefSchema, default: null },
    previous_status: { type: String, default: null },
    new_status: { type: String, required: true, trim: true },
    reason: { type: String, default: null, trim: true },
    comments: { type: String, default: '', trim: true },
    action_at: { type: Date, default: Date.now }
  },
  { _id: false }
);

const OriginatorStageSchema = new mongoose.Schema(
  {
    user_id: { type: String, required: true, trim: true },
    name: { type: String, required: true, trim: true },
    role: { type: String, default: 'Originator', trim: true },
    status: { type: String, required: true, default: 'draft', trim: true },
    uploaded_at: { type: Date, default: Date.now },
    completed_at: { type: Date, default: null },
    history: { type: [HistoryEventSchema], default: [] }
  },
  { _id: false }
);

const ReviewerStageSchema = new mongoose.Schema(
  {
    status: { type: String, required: true, default: 'pending', trim: true },
    current_assignee: { type: UserRefSchema, default: null },
    history: { type: [HistoryEventSchema], default: [] }
  },
  { _id: false }
);

const ManagerStageSchema = new mongoose.Schema(
  {
    status: { type: String, required: true, default: 'pending', trim: true },
    current_assignee: { type: UserRefSchema, default: null },
    history: { type: [HistoryEventSchema], default: [] }
  },
  { _id: false }
);

// 2. Define Main P&ID Workflow Schema
const PidWorkflowSchema = new mongoose.Schema(
  {
    doc_id: { type: String, required: true, trim: true, index: true },
    document_name: { type: String, required: true, trim: true },
    revision: { type: String, required: true, trim: true, index: true },
    current_stage: { type: String, required: true, default: 'originator', trim: true },
    current_status: { type: String, required: true, default: 'draft', trim: true },
    last_action: { type: String, required: true, default: 'created', trim: true },
    last_action_at: { type: Date, default: Date.now },
    submitted_at: { type: Date, default: null },
    approved_at: { type: Date, default: null },
    is_active: { type: Boolean, default: true, index: true },
    originator: { type: OriginatorStageSchema, required: true },
    reviewer: { type: ReviewerStageSchema, required: true },
    manager: { type: ManagerStageSchema, required: true }
  },
  {
    collection: COLLECTION_NAME,
    timestamps: true // Automatically manages createdAt and updatedAt
  }
);

// 3. Unique Compound Index on { doc_id: 1, revision: 1 }
PidWorkflowSchema.index(
  { doc_id: 1, revision: 1 },
  { unique: true, name: 'idx_doc_revision_unique' }
);

const PidWorkflow = mongoose.models.PidWorkflow || mongoose.model('PidWorkflow', PidWorkflowSchema);

/**
 * Helper to recursively convert ISO string dates to real Date instances
 */
function convertIsoDatesToDate(obj) {
  if (!obj || typeof obj !== 'object') return obj;
  if (Array.isArray(obj)) return obj.map((i) => convertIsoDatesToDate(i));

  const result = { ...obj };
  const dateFieldRegex = /(_at$|^createdAt$|^updatedAt$)/;

  for (const [key, val] of Object.entries(result)) {
    if (val === null || val === undefined) continue;
    if (dateFieldRegex.test(key) && typeof val === 'string') {
      const d = new Date(val);
      if (!isNaN(d.getTime())) result[key] = d;
    } else if (typeof val === 'object') {
      result[key] = convertIsoDatesToDate(val);
    }
  }
  return result;
}

/**
 * Sample document template without valve values assigned
 */
const SAMPLE_DOCUMENT = {
  doc_id: 'PID-DEMO-001',
  document_name: 'Distillation Column Flow Diagram',
  revision: 'REV_01',
  current_stage: 'originator',
  current_status: 'draft',
  last_action: 'document_uploaded',
  last_action_at: '2026-11-24T10:00:00.000Z',
  submitted_at: null,
  approved_at: null,
  is_active: true,
  createdAt: '2026-11-24T10:00:00.000Z',
  updatedAt: '2026-11-24T10:00:00.000Z',
  originator: {
    user_id: 'EMP-1001',
    name: 'Dhanush',
    role: 'Originator',
    status: 'draft',
    uploaded_at: '2026-11-24T10:00:00.000Z',
    completed_at: null,
    history: [
      {
        assignment_id: 'ASG-HIST-0001',
        action: 'document_uploaded',
        action_by: {
          user_id: 'EMP-1001',
          name: 'Dhanush',
          role: 'Originator'
        },
        from_user: null,
        to_user: null,
        previous_status: null,
        new_status: 'draft',
        reason: 'Initial drawing upload and drafting',
        comments: 'Initial revision uploaded for review workflow setup',
        action_at: '2026-11-24T10:00:00.000Z'
      }
    ]
  },
  reviewer: {
    status: 'pending',
    current_assignee: null,
    history: []
  },
  manager: {
    status: 'pending',
    current_assignee: null,
    history: []
  }
};

/**
 * Execution routine
 */
async function runMongooseSetup(sampleInput = SAMPLE_DOCUMENT) {
  console.log('====================================================');
  console.log('   Mongoose P&ID Workflow Schema Initialization     ');
  console.log('====================================================');
  console.log(`Connecting to Mongoose: ${MONGO_URI}`);

  try {
    await mongoose.connect(MONGO_URI);
    console.log('✓ Connected to MongoDB via Mongoose successfully.');

    // 1. Sync indexes (ensures { doc_id: 1, revision: 1 } unique compound index is created)
    console.log('Synchronizing indexes...');
    await PidWorkflow.syncIndexes();
    console.log('✓ Unique compound index { doc_id: 1, revision: 1 } ensured.');

    // 2. Check and conditionally insert sample document
    if (sampleInput && sampleInput.doc_id && sampleInput.revision) {
      const existing = await PidWorkflow.findOne({
        doc_id: sampleInput.doc_id,
        revision: sampleInput.revision
      });

      if (existing) {
        console.log(`\nⓘ Document with doc_id="${sampleInput.doc_id}" and revision="${sampleInput.revision}" already exists.`);
        console.log('  Skipping sample document creation.');
      } else {
        console.log('\nConverting ISO date strings to real Date instances...');
        const docToInsert = convertIsoDatesToDate(sampleInput);

        const createdDoc = await PidWorkflow.create(docToInsert);
        console.log(`✓ Sample document inserted with _id: ${createdDoc._id}`);
        console.log(`  doc_id: ${createdDoc.doc_id} | revision: ${createdDoc.revision}`);
      }
    }

    console.log('\n====================================================');
    console.log('✓ Mongoose workflow setup finished successfully!');
    console.log('====================================================');
  } catch (err) {
    console.error('✗ Mongoose setup error:', err);
    process.exitCode = 1;
  } finally {
    await mongoose.disconnect();
    console.log('Mongoose connection disconnected.');
  }
}

module.exports = {
  PidWorkflow,
  PidWorkflowSchema,
  runMongooseSetup,
  convertIsoDatesToDate,
  SAMPLE_DOCUMENT
};

if (require.main === module) {
  runMongooseSetup();
}
