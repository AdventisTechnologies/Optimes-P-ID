css_to_append = '''
/* ==========================================================================
   VALIDATION PAGE UPLOAD SECTION & DROPZONES
   ========================================================================== */

.val-upload-section {
  background: rgba(15, 23, 42, 0.75);
  border: 1px solid rgba(51, 65, 85, 0.6);
  border-radius: 14px;
  padding: 18px 22px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
  display: flex;
  flex-direction: column;
  gap: 14px;
  backdrop-filter: blur(8px);
}

.val-upload-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}

.val-upload-title-wrap {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.val-upload-title {
  font-size: 15px;
  font-weight: 700;
  color: #f8fafc;
  margin: 0;
  letter-spacing: -0.2px;
}

.val-upload-subtitle {
  font-size: 12px;
  color: #94a3b8;
  margin: 0;
}

.val-upload-actions-top {
  display: flex;
  align-items: center;
  gap: 8px;
}

.val-btn-secondary {
  background: rgba(30, 41, 59, 0.85);
  border: 1px solid rgba(71, 85, 105, 0.7);
  color: #cbd5e1;
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.val-btn-secondary:hover {
  background: rgba(51, 65, 85, 0.95);
  color: #fff;
  border-color: #3b82f6;
  transform: translateY(-1px);
}

.val-dropzones-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

@media (max-width: 900px) {
  .val-dropzones-grid {
    grid-template-columns: 1fr;
  }
}

.val-dropzone-col {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.val-dropzone-header-line {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding: 0 2px;
}

.val-drop-title {
  font-size: 12.5px;
  font-weight: 600;
  color: #e2e8f0;
}

.val-drop-req {
  font-size: 11px;
  color: #64748b;
  font-family: monospace;
}

.val-dropzone {
  background: rgba(30, 41, 59, 0.45);
  border: 1.5px dashed rgba(71, 85, 105, 0.7);
  border-radius: 10px;
  padding: 16px 14px;
  display: flex;
  align-items: center;
  gap: 14px;
  cursor: pointer;
  transition: all 0.2s ease;
  position: relative;
  min-height: 72px;
}

.val-dropzone:hover {
  border-color: #3b82f6;
  background: rgba(37, 99, 235, 0.08);
}

.val-dropzone.drag-over {
  border-color: #60a5fa;
  background: rgba(37, 99, 235, 0.16);
  border-style: solid;
  transform: scale(1.01);
}

.val-dropzone.has-file {
  border-style: solid;
  border-color: rgba(16, 185, 129, 0.6);
  background: rgba(16, 185, 129, 0.08);
}

.val-drop-icon {
  font-size: 24px;
  line-height: 1;
  flex-shrink: 0;
}

.val-drop-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex: 1;
  overflow: hidden;
}

.val-drop-main {
  font-size: 12.5px;
  font-weight: 500;
  color: #cbd5e1;
}

.val-browse-link {
  color: #3b82f6;
  text-decoration: underline;
  font-weight: 700;
  cursor: pointer;
}

.val-drop-sub {
  font-size: 11px;
  color: #64748b;
}

.val-file-info {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  overflow: hidden;
}

.val-file-icon {
  font-size: 18px;
  flex-shrink: 0;
}

.val-file-name {
  font-size: 13px;
  font-weight: 600;
  color: #10b981;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
}

.val-remove-file-btn {
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.4);
  color: #ef4444;
  border-radius: 50%;
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  line-height: 1;
  transition: all 0.15s ease;
  flex-shrink: 0;
}

.val-remove-file-btn:hover {
  background: #ef4444;
  color: #fff;
}

.val-drop-status {
  font-size: 11px;
  color: #64748b;
  padding: 0 4px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.val-upload-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding-top: 4px;
  flex-wrap: wrap;
}

.val-btn-execute {
  background: linear-gradient(135deg, #2563eb, #1d4ed8);
  border: none;
  color: #ffffff;
  padding: 10px 22px;
  border-radius: 8px;
  font-size: 13.5px;
  font-weight: 700;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  box-shadow: 0 2px 10px rgba(37, 99, 235, 0.4);
  transition: all 0.2s ease;
}

.val-btn-execute:hover:not(:disabled) {
  filter: brightness(1.1);
  box-shadow: 0 4px 16px rgba(37, 99, 235, 0.6);
  transform: translateY(-1px);
}

.val-btn-execute:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

.val-execute-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #ffffff;
  border-radius: 50%;
  animation: valSpin 0.7s linear infinite;
  display: inline-block;
}

@keyframes valSpin {
  to { transform: rotate(360deg); }
}

.val-upload-hint {
  font-size: 11.5px;
  color: #64748b;
  flex: 1;
}
'''

css_path = 'Optimes-P-ID/frontend/assets/role-auth.css'
with open(css_path, 'r', encoding='utf-8') as f:
    existing_css = f.read()

if '.val-upload-section' not in existing_css:
    with open(css_path, 'a', encoding='utf-8') as f:
        f.write('\n' + css_to_append)
    print("role-auth.css updated with upload section styles!")
else:
    print(".val-upload-section styles already present in role-auth.css")
