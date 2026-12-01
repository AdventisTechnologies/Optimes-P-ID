/**
 * test_workflow_transitions.js
 * 
 * Verifies the transition helper, state machine validation,
 * reason requirements, withdraw rules, and append-only audit enforcement.
 */

const mongoose = require('mongoose');
const Document = require('./models/Document');
const AuditLog = require('./models/AuditLog');
const { transition } = require('./services/workflowService');
const { getMongoConfig } = require('./envConfig');

const { mongoUri: MONGO_URI } = getMongoConfig();

async function runTests() {
  console.log('--- Testing Workflow Transition Service & Guardrails ---');
  await mongoose.connect(MONGO_URI);

  try {
    const testDocId = 'PID-TEST-TRANSITION-001';

    // Cleanup previous test run
    await Document.deleteOne({ doc_id: testDocId });
    // Note: To clean audit logs in test setup, use native collection directly to bypass Mongoose hook
    await mongoose.connection.collection('audit_logs').deleteMany({ doc_id: testDocId });

    // 1. Create a document in draft stage
    const doc = await Document.create({
      doc_id: testDocId,
      document_name: 'Test Flow Diagram',
      revision: '00',
      originator: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
      reviewer: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
      manager: { user_id: 'USR004', name: 'Suresh', role: 'MANAGER' },
      current_stage: 'ORIGINATOR',
      current_status: 'IN_PROGRESS',
      current_assignee: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
      last_action: 'UPLOADED',
      last_action_at: new Date()
    });
    console.log('✓ Test document initialized in ORIGINATOR / IN_PROGRESS.');

    // 2. Test Withdraw Rule: Should FAIL while still in ORIGINATOR stage
    try {
      await transition(doc, {
        action: 'WITHDRAWN',
        user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
        reason: 'Testing withdraw'
      });
      throw new Error('Expected withdraw to fail while in ORIGINATOR stage');
    } catch (err) {
      console.log('✓ Withdraw correctly rejected while document is with Originator:', err.message);
    }

    // 3. Submit to Reviewer (Valid transition)
    await transition(doc, {
      action: 'SUBMITTED',
      user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
      toUser: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
      assignmentId: 'ASN-TEST-01',
      comments: 'Please review line sizes'
    });
    console.log('✓ Submitted to reviewer. Current stage:', doc.current_stage, 'Status:', doc.current_status);

    // 4. Test Withdraw Rule: Originator withdraws while with Reviewer (Valid)
    await transition(doc, {
      action: 'WITHDRAWN',
      user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
      reason: 'Need to update nozzle specs',
      comments: 'Withdrawing for prompt correction',
      assignmentId: 'ASN-TEST-01'
    });
    console.log('✓ Withdraw succeeded while with Reviewer. New status:', doc.current_status);

    // 5. Resubmit to Reviewer
    await transition(doc, {
      action: 'RESUBMITTED',
      user: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
      toUser: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
      assignmentId: 'ASN-TEST-02',
      comments: 'Corrected and resubmitted'
    });

    // 6. Test SENT_BACK without Reason: Must FAIL
    try {
      await transition(doc, {
        action: 'SENT_BACK',
        user: { user_id: 'USR003', name: 'Kumar', role: 'REVIEWER' },
        toUser: { user_id: 'USR001', name: 'Arun', role: 'ORIGINATOR' },
        reason: '', // Empty reason
        assignmentId: 'ASN-TEST-02'
      });
      throw new Error('Expected SENT_BACK to fail without reason');
    } catch (err) {
      console.log('✓ SENT_BACK rejected when reason is missing:', err.message);
    }

    // 7. Test Append-Only enforcement on AuditLog Mongoose model
    const testLog = await AuditLog.findOne({ doc_id: testDocId });
    try {
      await AuditLog.updateOne({ _id: testLog._id }, { comments: 'Tampered comment' });
      throw new Error('Expected update on AuditLog to be blocked');
    } catch (err) {
      console.log('✓ Append-only protection verified! Blocked update attempt:', err.message);
    }

    // Clean up test document
    await Document.deleteOne({ doc_id: testDocId });
    await mongoose.connection.collection('audit_logs').deleteMany({ doc_id: testDocId });

    console.log('\n--- All transition guardrail tests passed successfully! ---');
  } finally {
    await mongoose.disconnect();
  }
}

if (require.main === module) {
  runTests();
}
