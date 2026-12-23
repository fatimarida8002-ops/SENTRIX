import React from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { App } from './App';

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('SENTRIX analysis UI', () => {
  it('submits text and renders the returned risk, evidence, timeline and guidance', async () => {
    const response = {
      language: 'English or Latin-script; uncertain', risk_level: 'High', risk_score: 72,
      risk_assessment: { reason: 'coercive and financial signals with corroborating context' },
      category: 'Suspicious conversation', summary: 'Detected 3 possible manipulation tactic(s).',
      findings: [{ tactic: 'Isolation tactics', evidence: 'Do not tell anyone.', segment: 2,
        explanation: 'The wording discourages outside help.', signal: 'phrase pattern' }],
      timeline: [{ order: 1, tactic: 'Isolation tactics', evidence: 'Do not tell anyone.', segment: 2 }],
      unverified_claims: [{ text: 'Your account will be blocked.', status: 'Unverified claim made in the submitted conversation' }],
      recommendations: ['Verify independently.'], method: 'Phrase and sequence rules baseline',
    };
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => response });
    vi.stubGlobal('fetch', fetchMock);
    render(<App />);
    fireEvent.change(screen.getByPlaceholderText(/Paste a suspicious message/), {
      target: { value: 'Do not tell anyone. Your account will be blocked.' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Analyze conversation/ }));
    await screen.findByText('High risk · 72/100');
    expect(fetchMock).toHaveBeenCalledWith('/api/analyze/text', expect.objectContaining({ method: 'POST' }));
    expect(screen.getAllByText('Isolation tactics').length).toBe(2);
    expect(screen.getAllByText(/Do not tell anyone\./).length).toBeGreaterThan(0);
    expect(screen.getByText('Conversation progression')).toBeTruthy();
    expect(screen.getByText('Verify independently.')).toBeTruthy();
  });

  it('shows API validation errors instead of fake results', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 422,
      json: async () => ({ detail: [{ msg: 'Text must contain at least 3 non-whitespace characters.' }] }) }));
    render(<App />);
    fireEvent.change(screen.getByPlaceholderText(/Paste a suspicious message/), { target: { value: 'hey' } });
    fireEvent.click(screen.getByRole('button', { name: /Analyze conversation/ }));
    // The input allows two characters while the API reports its stricter validation.
    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('at least 3'));
  });
});
