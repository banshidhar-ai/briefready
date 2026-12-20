from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from typing import Any


CORE_DIMENSIONS = [
    "Scope/Pages",
    "Core Features",
    "Content Ownership",
    "Deadline/Timeline",
    "Budget",
    "Definition of Done",
]


@dataclass(frozen=True)
class VagueRule:
    pattern: str
    reason: str


VAGUE_RULES: list[VagueRule] = [
    VagueRule(r"\bmodern\b", "Subjective aesthetic term; clarify style direction or ask for 2-3 reference sites."),
    VagueRule(r"\bsimple\b", "Unclear complexity boundary; clarify how many pages, steps, or user flows are expected."),
    VagueRule(r"\bquickly\b", "No concrete target date; clarify exact launch date and milestone expectations."),
    VagueRule(r"\basap\b", "Urgency without a date; clarify the actual deadline and whether phased launch is acceptable."),
    VagueRule(r"\bclean\b", "Subjective visual preference; clarify layout density, typography, or brand guidelines."),
    VagueRule(r"\bfast\b", "Ambiguous: could mean quick delivery timeline or high page-load performance (e.g., Core Web Vitals)."),
    VagueRule(r"\bgood\b", "Subjective quality bar; clarify measurable success criteria or acceptance standards."),
    VagueRule(r"\bsoon\b", "Unbounded timeline; clarify a specific target week or calendar date."),
    VagueRule(r"\bnice\b", "Subjective aesthetic term; clarify visual references or brand tone."),
    VagueRule(r"\buser[- ]friendly\b", "Broad UX goal; clarify key user journeys, accessibility level (e.g., WCAG), or pain points."),
    VagueRule(r"\bsleek\b", "Subjective visual term; clarify desired look and feel with examples."),
    VagueRule(r"\bprofessional\b", "Subjective tone; clarify target audience, brand voice, and reference sites."),
    VagueRule(r"\bintuitive\b", "Subjective UX term; clarify primary user tasks and navigation expectations."),
    VagueRule(r"\bseamless\b", "Unclear technical/UX scope; clarify which integrations or transitions must feel unified."),
    VagueRule(r"\baffordable\b", "No numeric range; clarify target budget range or cap."),
    VagueRule(r"\bcheap\b", "No numeric range; clarify budget ceiling and which features can be prioritized."),
    VagueRule(r"\breasonable\b", "Subjective cost or timeline expectation; clarify concrete numbers."),
    VagueRule(r"\bminimal\b", "Unclear whether this refers to visual minimalism or minimal feature scope."),
    VagueRule(r"\bpolished\b", "Subjective finish level; clarify animation, QA, and design-detail expectations."),
    VagueRule(r"\bengaging\b", "Unclear interaction goal; clarify whether this means copy, motion, or interactive features."),
    VagueRule(r"\brobust\b", "Unclear reliability/scale requirement; clarify expected traffic, uptime, or edge cases."),
    VagueRule(r"\bscalable\b", "Unclear growth target; clarify expected user volume or future feature roadmap."),
    VagueRule(r"\bresponsive\b", "Clarify which breakpoints/devices must be supported and tested (mobile, tablet, desktop)."),
    VagueRule(r"\bhigh[- ]quality\b", "Subjective standard; clarify measurable QA, performance, or design criteria."),
    VagueRule(r"\betc\.?", "Open-ended list; clarify every remaining item so scope cannot creep."),
    VagueRule(r"\bsomething like\b", "Imprecise reference; clarify which specific elements to adopt vs. exclude."),
    VagueRule(r"\bsimilar to\b", "Imprecise reference; clarify exact features or visual traits expected."),
]


DIMENSION_PATTERNS: dict[str, list[tuple[str, str]]] = {
    "Scope/Pages": [
        (r"\b\d+\s*[- ]?\s*pages?\b", "Page count"),
        (
            r"\b(?:landing page|home\s?page|about page|contact page|pricing page|blog|portfolio|"
            r"e-?commerce(?:\s+store)?|online store|web\s?app(?:lication)?|mobile app|dashboard|"
            r"saas(?:\s+app)?|marketing website|brochure website|website|web\s?site|microsite|"
            r"redesign|mvp)\b",
            "Deliverable / site type",
        ),
    ],
    "Core Features": [
        (
            r"\b(?:contact form|lead form|signup form|sign[- ]?up form|newsletter(?:\s+signup)?|"
            r"stripe(?:\s+checkout)?|paypal|checkout|payment(?:\s+gateway|s)?|booking(?:\s+system)?|"
            r"calendar|scheduling|auth(?:entication)?|login|user accounts?|cms|wordpress|webflow|"
            r"shopify|search(?:\s+bar)?|filtering|analytics|seo|chat(?:bot)?|multi-?language|"
            r"api integration|crm|hubspot|salesforce|mailchimp|admin panel|notifications?|dark mode)\b",
            "Requested feature",
        ),
    ],
    "Content Ownership": [
        (
            r"\b(?:(?:we|i|our team|the client)(?:'ll| will)?\s+(?:provide|supply|send|write|deliver|handle)\s+"
            r"[^.!?\n]{0,60}?(?:copy|text|content|images?|photos?|videos?|assets?|branding|logo))\b",
            "Client-provided content",
        ),
        (
            r"\b(?:need(?:s)?\s+(?:copywriting|content writing|photography|branding|a?\s*logo)|"
            r"copywriting\s+(?:included|needed)|no\s+(?:copy|content|photos|assets)\s+yet)\b",
            "Content creation requirement",
        ),
    ],
    "Deadline/Timeline": [
        (
            r"\b(?:by\s+(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
            r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2}"
            r"(?:st|nd|rd|th)?(?:,?\s*\d{4})?|by\s+\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?|"
            r"(?:in|within)\s+\d+\s+(?:days?|weeks?|months?)|"
            r"by\s+(?:end of\s+(?:the\s+)?(?:week|month|quarter|year)|eod|eow|eom|"
            r"next\s+(?:week|month|monday|tuesday|wednesday|thursday|friday))|"
            r"(?:launch|deadline|due|delivery)\s+(?:date\s+)?(?:is\s+|on\s+|by\s+)?"
            r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
            r"aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{1,2}"
            r"(?:st|nd|rd|th)?(?:,?\s*\d{4})?|Q[1-4]\s*\d{4})\b",
            "Target timeline",
        ),
    ],
    "Budget": [
        (
            r"(?:[$€£₹]\s?\d[\d,]*(?:\.\d{1,2})?(?:\s?[kKmM])?(?:\s*[-–to]+\s*[$€£₹]?\s?\d[\d,]*(?:\.\d{1,2})?(?:\s?[kKmM])?)?|"
            r"\b\d[\d,]*(?:\.\d{1,2})?\s?[kK]?\s*(?:usd|eur|gbp|inr|dollars?|euros?|pounds?)\b|"
            r"\bbudget\s*(?:is|of|:)?\s*[$€£₹]?\s?\d[\d,]*(?:\.\d{1,2})?(?:\s?[kKmM])?)",
            "Stated budget",
        ),
    ],
    "Definition of Done": [
        (
            r"\b(?:definition of done|acceptance criteria|lighthouse\s*(?:score)?\s*(?:of\s*)?\d+|"
            r"wcag\s*(?:2\.[01]\s*)?(?:aa|aaa)?|deployed to\s+[^.!?\n]{2,40}|hosted on\s+[^.!?\n]{2,40}|"
            r"live on\s+[^.!?\n]{2,40}|handoff\s+(?:with|includes?)\s+[^.!?\n]{2,40}|"
            r"source code\s+(?:in|on)\s+(?:github|gitlab|bitbucket|repo)|"
            r"training\s+(?:session|video)|tested on\s+[^.!?\n]{2,40})\b",
            "Acceptance / handoff criterion",
        ),
    ],
}


def _find_vague_spans(request_text: str) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Find all non-overlapping vague term spans in request_text."""
    raw_matches: list[dict[str, Any]] = []
    for rule in VAGUE_RULES:
        for match in re.finditer(rule.pattern, request_text, flags=re.IGNORECASE):
            raw_matches.append(
                {
                    "start": match.start(),
                    "end": match.end(),
                    "quote": match.group(0),
                    "reason": rule.reason,
                }
            )

    # Sort by start ascending, then longer span first, and drop overlapping spans
    raw_matches.sort(key=lambda item: (item["start"], -(item["end"] - item["start"])))
    spans: list[dict[str, Any]] = []
    last_end = -1
    for item in raw_matches:
        if item["start"] >= last_end:
            spans.append(item)
            last_end = item["end"]

    unclear_items: list[dict[str, str]] = []
    seen_quotes: set[str] = set()
    for item in spans:
        key = item["quote"].lower()
        if key in seen_quotes:
            continue
        seen_quotes.add(key)
        unclear_items.append(
            {
                "quote": item["quote"],
                "reason": item["reason"],
            }
        )

    return spans, unclear_items


def _extract_confirmed(request_text: str) -> list[dict[str, str]]:
    """Extract confirmed details with exact substring quotes from request_text."""
    confirmed: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for dimension, patterns in DIMENSION_PATTERNS.items():
        for pattern, label in patterns:
            for match in re.finditer(pattern, request_text, flags=re.IGNORECASE):
                quote = match.group(0).strip()
                if not quote or quote not in request_text:
                    continue
                dedupe_key = (dimension, quote.lower())
                if dedupe_key in seen:
                    continue
                seen.add(dedupe_key)
                confirmed.append(
                    {
                        "dimension": dimension,
                        "label": label,
                        "quote": quote,
                    }
                )

    return confirmed


def _build_missing(confirmed: list[dict[str, str]]) -> list[dict[str, str]]:
    """Check all 6 core brief dimensions and mark any unconfirmed dimension as To be confirmed."""
    confirmed_dimensions = {item["dimension"] for item in confirmed}
    missing_notes = {
        "Scope/Pages": "Exact page count, site map, or deliverable boundaries not specified.",
        "Core Features": "Specific functional requirements or integrations not specified.",
        "Content Ownership": "Who provides copy, images, branding, and media assets is not stated.",
        "Deadline/Timeline": "No concrete target launch date or milestone schedule provided.",
        "Budget": "No budget figure, range, or pricing constraint stated.",
        "Definition of Done": "No acceptance criteria, testing targets, or handoff/deployment conditions stated.",
    }
    missing: list[dict[str, str]] = []
    for dim in CORE_DIMENSIONS:
        if dim not in confirmed_dimensions:
            missing.append(
                {
                    "dimension": dim,
                    "status": "To be confirmed",
                    "note": missing_notes[dim],
                }
            )
    return missing


def _build_draft_brief(
    confirmed: list[dict[str, str]],
    missing: list[dict[str, str]],
) -> dict[str, Any]:
    """Assemble structured draft brief using only confirmed quotes and 'To be confirmed'."""
    by_dimension: dict[str, list[str]] = {dim: [] for dim in CORE_DIMENSIONS}
    for item in confirmed:
        dim = item["dimension"]
        if dim in by_dimension:
            by_dimension[dim].append(f'"{item["quote"]}"')

    fields: dict[str, str] = {}
    for dim in CORE_DIMENSIONS:
        quotes = by_dimension[dim]
        fields[dim] = ", ".join(quotes) if quotes else "To be confirmed"

    lines = ["PROJECT BRIEF (DRAFT)", ""]
    for dim in CORE_DIMENSIONS:
        lines.append(f"- {dim}: {fields[dim]}")

    return {
        "fields": fields,
        "text": "\n".join(lines),
        "missing_count": len(missing),
    }


def _build_deliverables(confirmed: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Generate a checkable deliverables list grounded strictly in confirmed items."""
    deliverables: list[dict[str, Any]] = []
    relevant = [
        item for item in confirmed if item["dimension"] in {"Scope/Pages", "Core Features", "Definition of Done"}
    ]
    for idx, item in enumerate(relevant, start=1):
        deliverables.append(
            {
                "id": f"deliv-{idx}",
                "text": f'{item["label"]}: "{item["quote"]}"',
                "checked": False,
            }
        )

    if not deliverables:
        deliverables.append(
            {
                "id": "deliv-1",
                "text": "Deliverables list: To be confirmed with client",
                "checked": False,
            }
        )

    return deliverables


def _build_questions(
    confirmed: list[dict[str, str]],
    unclear: list[dict[str, str]],
    missing: list[dict[str, str]],
) -> list[str]:
    """Generate a short, prioritised, numbered-ready list of client clarification questions."""
    missing_dims = {item["dimension"] for item in missing}
    questions: list[str] = []

    # 1. Scope & Features
    if "Scope/Pages" in missing_dims:
        questions.append(
            "What exact pages, screens, or deliverables are included in the initial scope?"
        )
    elif "Core Features" in missing_dims:
        scope_quotes = [c["quote"] for c in confirmed if c["dimension"] == "Scope/Pages"]
        scope_ref = f' for the "{scope_quotes[0]}"' if scope_quotes else ""
        questions.append(
            f"Which core features or integrations are required{scope_ref} (e.g., forms, CMS, payments, login)?"
        )

    # 2. Deadline / Timeline
    if "Deadline/Timeline" in missing_dims:
        vague_time = [u["quote"] for u in unclear if u["quote"].lower() in {"quickly", "asap", "soon", "fast"}]
        if vague_time:
            questions.append(
                f'You mentioned "{vague_time[0]}" — what exact target launch date or milestone deadline are you aiming for?'
            )
        else:
            questions.append(
                "What is your target launch date or preferred timeline for key milestones?"
            )

    # 3. Budget
    if "Budget" in missing_dims:
        questions.append(
            "What budget range has been allocated for this project?"
        )

    # 4. Content Ownership
    if "Content Ownership" in missing_dims:
        questions.append(
            "Who will provide the final copy, images, logo, and brand assets, and when will they be ready?"
        )

    # 5. Definition of Done
    if "Definition of Done" in missing_dims:
        questions.append(
            "How will we define project completion (e.g., hosting/deployment target, browser/device testing, and handoff requirements)?"
        )

    # 6. Vague aesthetic/UX terms
    style_vague = [
        u["quote"]
        for u in unclear
        if u["quote"].lower() not in {"quickly", "asap", "soon", "fast"}
    ]
    if style_vague:
        quoted = ", ".join(f'"{q}"' for q in style_vague[:3])
        questions.append(
            f"Could you share 2-3 reference examples and clarify what {quoted} means to you in practice?"
        )

    return questions[:6]


def analyze_deterministic(request_text: str) -> dict[str, Any]:
    """Run the 100% local deterministic regex/keyword analysis engine."""
    vague_spans, unclear = _find_vague_spans(request_text)
    confirmed = _extract_confirmed(request_text)
    missing = _build_missing(confirmed)
    draft_brief = _build_draft_brief(confirmed, missing)
    deliverables = _build_deliverables(confirmed)
    questions = _build_questions(confirmed, unclear, missing)

    return {
        "original_text": request_text,
        "engine": "deterministic",
        "vague_spans": vague_spans,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "draft_brief": draft_brief,
        "deliverables": deliverables,
        "questions": questions,
    }


def _validate_and_normalize_ai_result(
    raw_data: dict[str, Any],
    request_text: str,
    fallback: dict[str, Any],
) -> dict[str, Any]:
    """Ensure AI output strictly obeys verbatim quoting and 6-dimension 'To be confirmed' rules."""
    confirmed: list[dict[str, str]] = []
    for item in raw_data.get("confirmed", []):
        if not isinstance(item, dict):
            continue
        quote = str(item.get("quote", "")).strip()
        dimension = str(item.get("dimension", "")).strip()
        label = str(item.get("label", "Confirmed detail")).strip()
        if quote and quote in request_text and dimension in CORE_DIMENSIONS:
            confirmed.append({"dimension": dimension, "label": label, "quote": quote})

    # Keep deterministic confirmed items if AI missed obvious ones or returned none
    if not confirmed:
        confirmed = fallback["confirmed"]

    unclear: list[dict[str, str]] = []
    for item in raw_data.get("unclear", []):
        if not isinstance(item, dict):
            continue
        quote = str(item.get("quote", "")).strip()
        reason = str(item.get("reason", "")).strip()
        if quote and quote in request_text and reason:
            unclear.append({"quote": quote, "reason": reason})
    if not unclear:
        unclear = fallback["unclear"]

    # Always compute missing, draft_brief, and vague_spans deterministically to guarantee rules
    missing = _build_missing(confirmed)
    draft_brief = _build_draft_brief(confirmed, missing)
    deliverables = _build_deliverables(confirmed)

    questions_raw = raw_data.get("questions", [])
    questions = [str(q).strip() for q in questions_raw if str(q).strip()][:6]
    if not questions:
        questions = fallback["questions"]

    return {
        "original_text": request_text,
        "engine": "adaption",
        "vague_spans": fallback["vague_spans"],
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "draft_brief": draft_brief,
        "deliverables": deliverables,
        "questions": questions,
    }


def _analyze_with_adaption(request_text: str, fallback: dict[str, Any]) -> dict[str, Any]:
    """Optional Adaption AI enhancement hook using deepseek-v4-flash."""
    api_key = os.getenv("ADAPTION_API_KEY", "").strip()
    if not api_key:
        return fallback

    from adaption import Adaption  # type: ignore[import-not-found]

    client = Adaption(api_key=api_key)
    prompt = (
        "Analyze this raw client request and return ONLY valid JSON with keys "
        '"confirmed" (list of {dimension, label, quote}), '
        '"unclear" (list of {quote, reason}), and '
        '"questions" (list of up to 6 short prioritised client questions). '
        f"Allowed dimensions: {', '.join(CORE_DIMENSIONS)}. "
        "Every quote MUST be an exact verbatim substring of the request. "
        "Never invent facts.\n\n"
        f"Request:\n{request_text}"
    )

    response = client.chat.completions.create(
        model="deepseek-v4-flash",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
    )
    content = response.choices[0].message.content
    parsed = json.loads(content)
    if not isinstance(parsed, dict):
        return fallback

    return _validate_and_normalize_ai_result(parsed, request_text, fallback)


def analyze_request(request_text: str) -> dict[str, Any]:
    """Analyze a raw client request, using Adaption AI if configured and falling back silently."""
    fallback = analyze_deterministic(request_text)
    if not os.getenv("ADAPTION_API_KEY", "").strip():
        return fallback

    try:
        return _analyze_with_adaption(request_text, fallback)
    except Exception:
        return fallback
