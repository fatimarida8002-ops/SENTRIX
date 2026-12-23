"""Transparent evidence-linked phrase and sequence baseline.

The patterns are intentionally inspectable. This module does not use a trained
model, an LLM, or external services and makes no probability claim.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class TacticRule:
    name: str
    patterns: tuple[str, ...]
    explanation: str


RULES = (
    TacticRule("Authority impersonation", (
        r"\b(?:police|cbi|court|customs|officer)\b.{0,55}\b(?:calling|speaking|from)\b",
        r"\b(?:police|cbi|court|officer)\b.{0,35}\b(?:case|investigation|arrest|detained)\b",
        r"(?:पुलिस|सीबीआई|अधिकारी).{0,45}(?:गिरफ्तार|जांच|मामला)",
        r"(?:मैं|हम)\s*(?:पुलिस|सीबीआई|अधिकारी)\b",
        r"\b(?:main|hum)\s+(?:police|cbi|officer)\b",
    ), "The speaker appears to invoke an official role. This does not verify their identity."),
    TacticRule("Threats and intimidation", (
        r"\b(?:arrest(?:ed)?|jail|custody|detained|serious consequences)\b",
        r"(?:गिरफ्तार|जेल|हिरासत|मामला दर्ज)",
    ), "The wording may use adverse consequences to pressure the recipient."),
    TacticRule("Isolation tactics", (
        r"\b(?:don't|do not|never)\s+(?:tell|call|contact|inform)\b.{0,40}\b(?:anyone|family|friend|police)\b",
        r"\b(?:do not|don't|never) disconnect\b.{0,50}\b(?:call|anyone|family|inform|contact)\b",
        r"\b(?:stay|remain) on (?:the )?line\b",
        r"(?:किसी को|परिवार को).{0,30}(?:मत बताओ|फोन मत|संपर्क मत)",
        r"\b(?:kisi ko|ghar par|family ko)\s+(?:mat batao|phone mat karo)\b",
    ), "The wording discourages independent verification or outside help."),
    TacticRule("Urgency and pressure", (
        r"\b(?:immediately|right now|urgent(?:ly)?|within \d+)\b",
        r"(?:आज ही|तुरंत|अभी|जल्दी)",
        r"\b(?:abhi|turant|jaldi)\b",
    ), "The wording places time pressure on the recipient."),
    TacticRule("Financial coercion", (
        r"\b(?:transfer|send|pay|deposit|upi|bank account|money|otp|pin|password|credentials)\b",
        r"(?:पैसे|रुपये|भेजो|जमा करो|ओटीपी)",
        r"\b(?:paise|rupaye|bhejo|jama karo|otp)\b",
    ), "The wording connects the interaction to payment or sensitive financial credentials."),
    TacticRule("Identity manipulation", (
        r"\byour (?:son|daughter|account|identity|bank account)\b.{0,60}\b(?:arrest(?:ed)?|blocked|frozen|investigation|under review)\b",
        r"\baccount\b.{0,20}\b(?:blocked|frozen|investigation)\b",
        r"(?:आपके (?:बेटे|बेटी)|आपका खाता).{0,60}(?:गिरफ्तार|बंद|जांच)",
        r"\baapke (?:bete|beta|account)\b.{0,50}\b(?:arrest(?:ed)?|blocked|case)\b",
    ), "The wording makes a claim about an account or person's status; SENTRIX cannot verify it."),
    TacticRule("Emotional manipulation", (
        r"\b(?:family member|son|daughter|your family)\b.{0,50}\b(?:trouble|arrest|danger)\b",
        r"(?:आपके बेटे|आपकी बेटी|परिवार के सदस्य).{0,50}(?:मुसीबत|गिरफ्तार|खतरे)",
    ), "The wording invokes a family member's possible distress."),
)

COMPILED_RULES = tuple((rule, tuple(re.compile(p, re.IGNORECASE) for p in rule.patterns)) for rule in RULES)
CLAIM_PATTERNS = tuple(re.compile(p, re.IGNORECASE) for p in (
    r"\byour (?:son|daughter|account|identity|bank account)\b[^.!?\n]*(?:arrest(?:ed)?|blocked|investigation|frozen)[^.!?\n]*[.!?]?",
    r"(?:आपके (?:बेटे|बेटी)|आपका खाता)[^.!?\n]*(?:arrest|blocked|investigation|गिरफ्तार|बंद|जांच)[^.!?\n]*[.!?]?",
    r"\bcase (?:has been )?registered\b[^.!?\n]*[.!?]?",
))
HINGLISH_MARKERS = re.compile(r"\b(?:aapke|apke|bete|beta|abhi|turant|jaldi|mat batao|kisi ko|paise|rupaye|bhejo|police se)\b", re.I)


def split_segments(text: str) -> list[str]:
    """Split on sentence boundaries while retaining each original excerpt."""
    return [segment.strip() for segment in re.split(r"(?<=[.!?।])\s+|\n+", text) if segment.strip()]


def detect_tactics(segments: list[str]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for rule, patterns in COMPILED_RULES:
        for index, segment in enumerate(segments):
            if any(pattern.search(segment) for pattern in patterns):
                findings.append({"tactic": rule.name, "evidence": segment, "segment": index + 1,
                                 "timestamp": None, "explanation": rule.explanation,
                                 "signal": "phrase pattern"})
    return findings


def score_risk(tactics: set[str]) -> dict[str, Any]:
    """Rule-based bands: coercion plus corroborating signals drive higher risk."""
    authority = "Authority impersonation" in tactics
    coercive = bool(tactics & {"Threats and intimidation", "Urgency and pressure", "Isolation tactics"})
    financial = "Financial coercion" in tactics
    if ((authority and coercive and financial and len(tactics) >= 4)
            or (len(tactics) >= 5 and coercive and financial)):
        score, level, reason = 88, "Critical", "authority/coercion/financial combination with at least four tactics"
    elif ((authority and coercive and (financial or "Isolation tactics" in tactics))
          or (coercive and financial and len(tactics) >= 3)):
        score, level, reason = 72, "High", "coercive and financial signals with corroborating context"
    elif len(tactics) >= 2 and coercive:
        score, level, reason = 48, "Moderate", "multiple tactics including a pressure signal"
    elif len(tactics) >= 2:
        score, level, reason = 28, "Low", "multiple signals without a strong coercive combination"
    elif tactics:
        score, level, reason = 16, "Low", "one possible tactic only; evidence is insufficient for elevated risk"
    else:
        score, level, reason = 0, "Low", "no configured tactic pattern matched"
    return {"score": score, "level": level, "reason": reason,
            "signals": sorted(tactics), "not_probability": True}


def detect_claims(segments: list[str]) -> list[dict[str, str]]:
    return [{"text": segment, "status": "Unverified claim made in the submitted conversation"}
            for segment in segments if any(pattern.search(segment) for pattern in CLAIM_PATTERNS)]


def detect_language(text: str) -> str:
    has_devanagari = bool(re.search(r"[\u0900-\u097F]", text))
    if has_devanagari:
        return "Hinglish / mixed" if re.search(r"[A-Za-z]", text) else "Hindi"
    if HINGLISH_MARKERS.search(text):
        return "Hinglish (Latin script)"
    return "English or Latin-script; uncertain"


def analyze_text(text: str) -> dict[str, Any]:
    segments = split_segments(text)
    findings = detect_tactics(segments)
    tactics = {finding["tactic"] for finding in findings}
    assessment = score_risk(tactics)
    authority = "Authority impersonation" in tactics
    coercive = bool(tactics & {"Threats and intimidation", "Urgency and pressure", "Isolation tactics"})
    timeline: list[dict[str, Any]] = []
    first_by_tactic: dict[str, dict[str, Any]] = {}
    for finding in findings:
        first_by_tactic.setdefault(finding["tactic"], finding)
    for order, finding in enumerate(sorted(first_by_tactic.values(), key=lambda item: item["segment"]), 1):
        timeline.append({"order": order, "tactic": finding["tactic"], "evidence": finding["evidence"],
                         "segment": finding["segment"], "timestamp": None})

    if assessment["score"] >= 28:
        recommendations = [
            "Pause and independently verify the caller through an official number you find yourself.",
            "Do not transfer money or share OTPs, PINs, passwords, or banking details under pressure.",
            "Contact a trusted person and preserve the message or recording.",
            "For suspected cyber financial fraud in India, contact 1930 and visit cybercrime.gov.in.",
        ]
    else:
        recommendations = [
            "No strong combination of coercive signals was detected. This is not proof the conversation is safe.",
            "Verify unexpected claims through an independently obtained official channel.",
        ]
    return {
        "language": detect_language(text),
        "risk_score": assessment["score"],
        "risk_level": assessment["level"],
        "risk_assessment": assessment,
        "category": "Possible digital arrest / impersonation scam" if authority and coercive else (
            "Suspicious conversation" if assessment["score"] >= 28 else "No strong scam indicators detected"),
        "summary": (f"Detected {len(tactics)} possible manipulation tactic(s). Risk reflects combined signals and transcript context; it is not a probability or verified accusation."
                    if tactics else "No strong manipulation pattern was detected in this text. This result cannot establish that the conversation is safe."),
        "findings": findings,
        "timeline": timeline,
        "unverified_claims": detect_claims(segments),
        "recommendations": recommendations,
        "method": "Transparent multilingual phrase and sequence rules baseline; no trained classifier or external LLM is used.",
    }
