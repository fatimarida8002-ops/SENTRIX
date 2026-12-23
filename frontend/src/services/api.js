const API_BASE = import.meta.env.VITE_API_URL || '';

export async function analyzeConversation(text) {
  let response;
  try {
    response = await fetch(`${API_BASE}/api/analyze/text`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text }),
    });
  } catch {
    throw new Error('Cannot reach SENTRIX API. Start the backend and try again.');
  }

  let payload;
  try {
    payload = await response.json();
  } catch {
    throw new Error(`SENTRIX API returned an unreadable response (HTTP ${response.status}).`);
  }
  if (!response.ok) {
    const detail = Array.isArray(payload.detail)
      ? payload.detail.map((item) => item.msg).join('; ')
      : payload.detail;
    throw new Error(detail || `Analysis failed (HTTP ${response.status}).`);
  }
  return payload;
}
