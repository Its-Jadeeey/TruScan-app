// Remembers what was scanned/reported this session so the same text isn't sent twice.
// Lives in memory only, so it resets when the app is closed.
const scanned = new Map();   // normalized text -> scan result
const reported = new Set();  // normalized text

export const normalize = (t) => (t || '').trim().toLowerCase().replace(/\s+/g, ' ');
// A scan is identified by the text AND the sender, since the same text from a
// different sender can get a different result.
const scanKey = (t, sender) => normalize(t) + '||' + normalize(sender);
export const getScanned = (t, sender = '') => scanned.get(scanKey(t, sender));
export const rememberScan = (t, result, sender = '') => scanned.set(scanKey(t, sender), result);
export const wasReported = (t) => reported.has(normalize(t));
export const rememberReport = (t) => reported.add(normalize(t));