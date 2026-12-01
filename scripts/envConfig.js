/**
 * envConfig.js
 * Lightweight, zero-dependency .env loader for Node.js scripts.
 * Reads connection configuration strictly from the MONGODB variable in .env.
 */

const fs = require('fs');
const path = require('path');

function loadEnvFiles() {
  const candidates = [
    path.resolve(__dirname, '../.env'),
    path.resolve(__dirname, '../../.env')
  ];

  for (const envPath of candidates) {
    if (!fs.existsSync(envPath)) continue;
    const content = fs.readFileSync(envPath, 'utf8');
    for (const rawLine of content.split(/\r?\n/)) {
      const line = rawLine.trim();
      if (!line || line.startsWith('#')) continue;
      const eqIdx = line.indexOf('=');
      if (eqIdx <= 0) continue;
      const key = line.slice(0, eqIdx).trim();
      let val = line.slice(eqIdx + 1).trim();
      if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
        val = val.slice(1, -1);
      }
      if (!(key in process.env)) {
        process.env[key] = val;
      }
    }
  }
}

function getMongoConfig() {
  loadEnvFiles();
  const mongoUri = (process.env.MONGODB || '').trim();
  if (!mongoUri) {
    throw new Error('MONGODB environment variable is not defined in .env');
  }

  let dbName = '';
  try {
    const parsed = new URL(mongoUri);
    dbName = decodeURIComponent((parsed.pathname || '').replace(/^\/+/, ''));
  } catch (err) {
    throw new Error(`Invalid MONGODB URI in .env: ${err.message}`);
  }

  if (!dbName || dbName.includes('/')) {
    throw new Error(`MONGODB URI in .env must contain a single target database name (e.g. mongodb://localhost:27017/Optimes_p&id). Found: "${dbName}"`);
  }

  return { mongoUri, dbName };
}

module.exports = {
  loadEnvFiles,
  getMongoConfig
};
