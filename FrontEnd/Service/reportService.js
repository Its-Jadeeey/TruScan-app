import { client } from './analyzeService';
import { wasReported, rememberReport } from './scanCache';
import { getDeviceId } from './deviceId';

export async function addReport({
  text, channel = 'sms', mode = 'normal', source = 'mobile_app',
  type = null, scamCategory = null, remark = '', sender = '',
}) {
  try {
    if (wasReported(text)) return { success: false, duplicate: true };
    const deviceId = await getDeviceId();
    const res = await client.post('/report/', {
      text: (text || '').trim(),
      channel, mode, source, type, scamCategory,
      remark: (remark || '').trim().slice(0, 500),
      // Message origin (sender ID, number, e-mail or domain); null = unknown
      sender: (sender || '').trim().slice(0, 254) || null,
    }, { headers: { 'X-Device-Id': deviceId } });
    if (res.data?.success) rememberReport(text);
    return { success: !!res.data?.success, id: res.data?.id };
  } catch (error) {
    const status = error.response?.status;
    if (status === 409 || status === 429) {
      // Expected cases (already reported / rate limited): no red error screen
      console.warn('[reportService] addReport:', status);
    } else {
      console.error('[reportService] addReport error:', error.message);
    }
    return {
      success: false,
      duplicate: status === 409,
      rateLimited: status === 429,
      error: error.response?.data?.detail || error.message,
    };
  }
}