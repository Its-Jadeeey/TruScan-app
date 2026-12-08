import axios from 'axios';
import { getDeviceId } from './deviceId';

// Live backend (Render). Used by every build, including Expo Go.
// It no longer depends on your PC or its IP address.
// Optional override: set EXPO_PUBLIC_API_URL only if you ever need another server.
const LIVE_API_URL = 'https://truscan-backend.onrender.com';
export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL || LIVE_API_URL;

export const client = axios.create({
  baseURL: API_BASE_URL,
  // The free Render backend can take ~50 s to wake up after being idle.
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
});

// sender: sender ID, phone number, e-mail address or domain.
export async function analyzeText(text, sender) {
  if (!text || text.trim().length < 5) {
    throw new Error('Text too short to analyze.');
  }

  const payload = { text: text.trim(), user_id: 'anonymous' };
  const s = (sender || '').trim();
  if (s) payload.sender = s;

  // The per-install ID lets the server rate-limit per device (not per Wi-Fi).
  const config = { headers: { 'X-Device-Id': await getDeviceId() } };

  try {
    const response = await client.post('/analyze/', payload, config);
    return response.data;
  } catch (err) {
    // One retry for network errors / timeouts (e.g. server still waking up)
    if (!err.response) {
      const response = await client.post('/analyze/', payload, config);
      return response.data;
    }
    throw err;
  }
}