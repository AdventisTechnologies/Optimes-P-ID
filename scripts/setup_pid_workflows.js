/**
 * setup_pid_workflows.js
 * 
 * MongoDB Initialization & Schema Setup Script for 'pid_workflows'
 * Connection & DB loaded strictly from MONGODB in .env (Optimes_p&id)
 * Collection: pid_workflows
 * 
 * Features:
 * 1. Connects to the MONGODB URI defined in .env
 * 2. Creates the 'pid_workflows' collection if it doesn't already exist
 * 3. Enforces MongoDB server-side $jsonSchema validation (Native driver) 
 *    and Mongoose Schema validation
 * 4. Creates a unique compound index on { doc_id: 1, revision: 1 }
 * 5. Handles sample document insertion (converting ISO date strings to Date instances)
 *    if a document with matching doc_id + revision does not already exist.
 *    (Contains no valve data assignments).
 */

const { MongoClient } = require('mongodb');
const mongoose = require('mongoose');
const { getMongoConfig } = require('./envConfig');

// Configuration strictly from .env (MONGODB)
const { mongoUri: MONGO_URI, dbName: DB_NAME } = getMongoConfig();
const COLLECTION_NAME = process.env.MONGO_WORKFLOW_COLLECTION || 'pid_workflows';

/**
 * Reusable schema for User Reference subdocuments
 */
const userRefSchema = {
  bsonType: ['object', 'null'],
  properties: {
    user_id: { bsonType: ['string', 'null'], description: 'Employee ID or user UUID' },
    name: { bsonType: 'string', description: 'User full name' },
    role: { bsonType: 'string', description: 'User role (e.g. Originator, Reviewer, Manager)' }
  }
};

/**
 * Reusable schema for History Events
 */
const historyItemSchema = {
  bsonType: 'object',
  required: ['assignment_id', 'action', 'action_by', 'new_status', 'action_at'],
  properties: {
    assignment_id: { bsonType: 'string', description: 'Unique identifier for the history action' },
    action: { bsonType: 'string', description: 'Action performed (e.g. uploaded, submitted, approved)' },
    action_by: {
      bsonType: 'object',
      required: ['name', 'role'],
      properties: {
        user_id: { bsonType: ['string', 'null'] },
        name: { bsonType: 'string' },
        role: { bsonType: 'string' }
      }
    },
    from_user: userRefSchema,
    to_user: userRefSchema,
    previous_status: { bsonType: ['string', 'null'] },
    new_status: { bsonType: 'string' },
    reason: { bsonType: ['string', 'null'] },
    comments: { bsonType: ['string', 'null'] },
    action_at: { bsonType: 'date' }
  }
};

/**
 * MongoDB Server-side $jsonSchema Validator
 * Enforces strict typing and required fields at the database engine level.
 */
const JSON_SCHEMA_VALIDATOR = {
  $jsonSchema: {
    bsonType: 'object',
    required: [
      'doc_id',
      'document_name',
      'revision',
      'current_stage',
      'current_status',
      'last_action',
      'last_action_at',
      'is_active',
      'originator',
      'reviewer',
      'manager'
    ],
    properties: {
      doc_id: {
        bsonType: 'string',
        description: 'Unique document identifier string (e.g. 1033-PR-PID-061) - Required'
      },
      document_name: {
        bsonType: 'string',
        description: 'Human-readable title/name of the P&ID document - Required'
      },
      revision: {
        bsonType: 'string',
        description: 'Revision designation string (e.g. REV_01, REV_02) - Required'
      },
      current_stage: {
        bsonType: 'string',
        description: 'Current lifecycle stage (e.g. originator, reviewer, manager, completed) - Required'
      },
      current_status: {
        bsonType: 'string',
        description: 'Current status within stage (e.g. draft, submitted, under_review, approved, rejected) - Required'
      },
      last_action: {
        bsonType: 'string',
        description: 'Summary of the most recent workflow action taken - Required'
      },
      last_action_at: {
        bsonType: 'date',
        description: 'Timestamp when the last action occurred - Required'
      },
      submitted_at: {
        bsonType: ['date', 'null'],
        description: 'Timestamp when originator submitted to reviewer - Optional / Nullable'
      },
      approved_at: {
        bsonType: ['date', 'null'],
        description: 'Timestamp when final manager approval was granted - Optional / Nullable'
      },
      is_active: {
        bsonType: 'bool',
        description: 'Flag indicating whether this workflow revision is active - Required'
      },
      createdAt: {
        bsonType: 'date',
        description: 'Record creation timestamp - Optional / Managed'
      },
      updatedAt: {
        bsonType: 'date',
        description: 'Record last update timestamp - Optional / Managed'
      },
      originator: {
        bsonType: 'object',
        required: ['user_id', 'name', 'role', 'status', 'uploaded_at', 'history'],
        properties: {
          user_id: { bsonType: 'string', description: 'Originator user identifier' },
          name: { bsonType: 'string', description: 'Originator user full name' },
          role: { bsonType: 'string', description: 'Originator role title' },
          status: { bsonType: 'string', description: 'Stage status (e.g. draft, submitted, completed)' },
          uploaded_at: { bsonType: 'date', description: 'Date when original P&ID was uploaded' },
          completed_at: { bsonType: ['date', 'null'], description: 'Date when originator stage finished' },
          history: {
            bsonType: 'array',
            description: 'Audit log of originator actions',
            items: historyItemSchema
          }
        }
      },
      reviewer: {
        bsonType: 'object',
        required: ['status', 'history'],
        properties: {
          status: { bsonType: 'string', description: 'Stage status (e.g. pending, in_review, approved, rejected)' },
          current_assignee: userRefSchema,
          history: {
            bsonType: 'array',
            description: 'Audit log of reviewer stage events',
            items: historyItemSchema
          }
        }
      },
      manager: {
        bsonType: 'object',
        required: ['status', 'history'],
        properties: {
          status: { bsonType: 'string', description: 'Stage status (e.g. pending, in_review, approved, rejected)' },
          current_assignee: userRefSchema,
          history: {
            bsonType: 'array',
            description: 'Audit log of manager stage events',
            items: historyItemSchema
          }
        }
      }
    }
  }
};

/**
 * Recursive ISO string to Date converter
 * Converts all ISO 8601 timestamp strings to JavaScript Date instances.
 */
function convertIsoDatesToDate(obj) {
  if (!obj || typeof obj !== 'object') {
    return obj;
  }

  if (Array.isArray(obj)) {
    return obj.map((item) => convertIsoDatesToDate(item));
  }

  const result = { ...obj };
  const dateKeyPatterns = [
    /.*_at$/,
    /^createdAt$/,
    /^updatedAt$/,
    /^timestamp$/,
    /^date$/
  ];

  for (const [key, value] of Object.entries(result)) {
    if (value === null || value === undefined) {
      continue;
    }
    const isDateKey = dateKeyPatterns.some((pattern) => pattern.test(key));
    if (isDateKey && typeof value === 'string') {
      const parsed = new Date(value);
      if (!isNaN(parsed.getTime())) {
        result[key] = parsed;
      }
    } else if (typeof value === 'object') {
      result[key] = convertIsoDatesToDate(value);
    }
  }
  return result;
}

/**
 * Mongoose Schema Definition
 */
function getMongooseModel(conn) {
  const { Schema } = mongoose;

  const UserRefSchema = new Schema(
    {
      user_id: { type: String, trim: true, default: null },
      name: { type: String, required: true, trim: true },
      role: { type: String, required: true, trim: true }
    },
    { _id: false }
  );

  const HistoryItemSchema = new Schema(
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

  const OriginatorStageSchema = new Schema(
    {
      user_id: { type: String, required: true, trim: true },
      name: { type: String, required: true, trim: true },
      role: { type: String, default: 'Originator', trim: true },
      status: { type: String, required: true, default: 'draft', trim: true },
      uploaded_at: { type: Date, default: Date.now },
      completed_at: { type: Date, default: null },
      history: { type: [HistoryItemSchema], default: [] }
    },
    { _id: false }
  );

  const ReviewerStageSchema = new Schema(
    {
      status: { type: String, required: true, default: 'pending', trim: true },
      current_assignee: { type: UserRefSchema, default: null },
      history: { type: [HistoryItemSchema], default: [] }
    },
    { _id: false }
  );

  const ManagerStageSchema = new Schema(
    {
      status: { type: String, required: true, default: 'pending', trim: true },
      current_assignee: { type: UserRefSchema, default: null },
      history: { type: [HistoryItemSchema], default: [] }
    },
    { _id: false }
  );

  const PidWorkflowSchema = new Schema(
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
      timestamps: true
    }
  );

  // Unique compound index on { doc_id: 1, revision: 1 }
  PidWorkflowSchema.index(
    { doc_id: 1, revision: 1 },
    { unique: true, name: 'idx_doc_revision_unique' }
  );

  return conn.model('PidWorkflow', PidWorkflowSchema);
}

/**
 * Default sample document template (no valve data assigned)
 * Conforms strictly to schema requirements.
 */
const DEFAULT_SAMPLE_DOC = {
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
 * Main Setup Routine
 */
async function setupPidWorkflowsCollection(options = {}) {
  const uri = options.uri || MONGO_URI;
  console.log('====================================================');
  console.log('   OptiMES P&ID Workflow Collection Initialization  ');
  console.log('====================================================');
  console.log(`Connecting to: ${uri}`);

  const client = new MongoClient(uri);

  try {
    await client.connect();
    console.log('✓ Successfully connected to MongoDB via Official Node.js Driver.');

    const db = client.db(DB_NAME);

    // 1. Check if collection exists
    const collections = await db.listCollections({ name: COLLECTION_NAME }).toArray();
    const collectionExists = collections.length > 0;

    if (!collectionExists) {
      console.log(`Creating collection '${COLLECTION_NAME}' with server-side $jsonSchema validator...`);
      await db.createCollection(COLLECTION_NAME, {
        validator: JSON_SCHEMA_VALIDATOR,
        validationLevel: 'moderate',
        validationAction: 'error'
      });
      console.log(`✓ Collection '${COLLECTION_NAME}' created with schema validator.`);
    } else {
      console.log(`Collection '${COLLECTION_NAME}' already exists. Applying schema validation rules (collMod)...`);
      try {
        await db.command({
          collMod: COLLECTION_NAME,
          validator: JSON_SCHEMA_VALIDATOR,
          validationLevel: 'moderate',
          validationAction: 'error'
        });
        console.log(`✓ Updated schema validator on '${COLLECTION_NAME}' via collMod.`);
      } catch (err) {
        console.warn(`! Note on collMod update: ${err.message}`);
      }
    }

    const collection = db.collection(COLLECTION_NAME);

    // 2. Add Unique Compound Index on { doc_id: 1, revision: 1 }
    console.log('Ensuring compound unique index on { doc_id: 1, revision: 1 }...');
    const indexName = await collection.createIndex(
      { doc_id: 1, revision: 1 },
      { unique: true, name: 'idx_doc_revision_unique' }
    );
    console.log(`✓ Unique index active: ${indexName}`);

    // Optional auxiliary indexes for query performance
    await collection.createIndex({ current_stage: 1, current_status: 1 });
    await collection.createIndex({ is_active: 1 });
    await collection.createIndex({ updatedAt: -1 });
    console.log('✓ Auxiliary indexes verified.');

    // 3. Insert sample document if matching doc_id + revision is not already present
    const rawSample = options.sampleDocument || DEFAULT_SAMPLE_DOC;

    if (rawSample && rawSample.doc_id && rawSample.revision) {
      const query = { doc_id: rawSample.doc_id, revision: rawSample.revision };
      const existing = await collection.findOne(query);

      if (existing) {
        console.log(`\nⓘ Document with doc_id="${rawSample.doc_id}" and revision="${rawSample.revision}" already exists in '${COLLECTION_NAME}'.`);
        console.log('  Skipping sample document insert to preserve existing record.');
      } else {
        console.log(`\nConverting ISO date strings to BSON Date instances...`);
        const sampleToInsert = convertIsoDatesToDate(rawSample);

        // Ensure createdAt & updatedAt are set
        if (!sampleToInsert.createdAt) sampleToInsert.createdAt = new Date();
        if (!sampleToInsert.updatedAt) sampleToInsert.updatedAt = new Date();

        const insertResult = await collection.insertOne(sampleToInsert);
        console.log(`✓ Sample document inserted successfully with _id: ${insertResult.insertedId}`);
        console.log(`  Document: ${sampleToInsert.doc_id} | Revision: ${sampleToInsert.revision} | Stage: ${sampleToInsert.current_stage}`);
      }
    }

    console.log('\n====================================================');
    console.log('✓ Database setup completed successfully!');
    console.log('====================================================');
  } catch (error) {
    console.error('✗ Setup failed with error:', error);
    process.exitCode = 1;
  } finally {
    await client.close();
    console.log('MongoDB client connection closed.');
  }
}

// Export for programmatic use and run directly if called from CLI
module.exports = {
  setupPidWorkflowsCollection,
  convertIsoDatesToDate,
  JSON_SCHEMA_VALIDATOR,
  DEFAULT_SAMPLE_DOC,
  getMongooseModel
};

if (require.main === module) {
  setupPidWorkflowsCollection();
}
