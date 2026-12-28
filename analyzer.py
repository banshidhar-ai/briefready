from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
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

VALID_PROJECT_TYPES = ("website", "mobile_app", "graphic_ui")

_CACHED_MODEL: str | None = None


@dataclass(frozen=True)
class VagueRule:
    pattern: str
    reason: str


VAGUE_RULES: list[VagueRule] = [
    VagueRule(r"\bmodern\b", "Subjective aesthetic term; clarify style direction or ask for 2-3 reference examples."),
    VagueRule(r"\bsimple\b", "Unclear complexity boundary; clarify how many screens, pages, or flows are expected."),
    VagueRule(r"\bquickly\b", "No concrete target date; clarify exact launch date and milestone expectations."),
    VagueRule(r"\basap\b", "Urgency without a date; clarify the actual deadline and whether phased delivery is acceptable."),
    VagueRule(r"\bclean\b", "Subjective visual preference; clarify layout density, typography, or brand guidelines."),
    VagueRule(r"\bfast\b", "Ambiguous: could mean quick delivery timeline or high runtime/load performance."),
    VagueRule(r"\bgood\b", "Subjective quality bar; clarify measurable success criteria or acceptance standards."),
    VagueRule(r"\bsoon\b", "Unbounded timeline; clarify a specific target week or calendar date."),
    VagueRule(r"\bnice\b", "Subjective aesthetic term; clarify visual references or brand tone."),
    VagueRule(r"\buser[- ]friendly\b", "Broad UX goal; clarify key user journeys, accessibility level (e.g., WCAG), or pain points."),
    VagueRule(r"\bsleek\b", "Subjective visual term; clarify desired look and feel with examples."),
    VagueRule(r"\bprofessional\b", "Subjective tone; clarify target audience, brand voice, and reference examples."),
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


SHARED_TIMELINE_PATTERNS: list[tuple[str, str]] = [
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
]

SHARED_BUDGET_PATTERNS: list[tuple[str, str]] = [
    (
        r"(?:[$€£₹]\s?\d[\d,]*(?:\.\d{1,2})?(?:\s?[kKmM])?(?:\s*[-–to]+\s*[$€£₹]?\s?\d[\d,]*(?:\.\d{1,2})?(?:\s?[kKmM])?)?|"
        r"\b\d[\d,]*(?:\.\d{1,2})?\s?[kK]?\s*(?:usd|eur|gbp|inr|dollars?|euros?|pounds?)\b|"
        r"\bbudget\s*(?:is|of|:)?\s*[$€£₹]?\s?\d[\d,]*(?:\.\d{1,2})?(?:\s?[kKmM])?)",
        "Stated budget",
    ),
]


PROJECT_TEMPLATES: dict[str, dict[str, Any]] = {
    "website": {
        "label": "Website",
        "patterns": {
            "Scope/Pages": [
                (r"\b\d+\s*[- ]?\s*pages?\b", "Page count"),
                (
                    r"\b(?:landing page|home\s?page|about page|contact page|pricing page|blog|portfolio|"
                    r"e-?commerce(?:\s+store)?|online store|web\s?app(?:lication)?|dashboard|"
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
            "Deadline/Timeline": SHARED_TIMELINE_PATTERNS,
            "Budget": SHARED_BUDGET_PATTERNS,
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
        },
        "missing_notes": {
            "Scope/Pages": "Exact page count, site map, or website deliverable boundaries not specified.",
            "Core Features": "Specific web features or integrations (forms, CMS, payments, auth) not specified.",
            "Content Ownership": "Who provides copy, images, branding, and media assets is not stated.",
            "Deadline/Timeline": "No concrete target launch date or milestone schedule provided.",
            "Budget": "No budget figure, range, or pricing constraint stated.",
            "Definition of Done": "No acceptance criteria, Lighthouse/WCAG targets, or hosting/handoff conditions stated.",
        },
        "questions": {
            "Scope/Pages": "What exact pages or sections are included in the initial website scope (e.g., Home, About, Pricing, Contact)?",
            "Core Features": "Which core features or integrations are required{ref} (e.g., contact form, CMS, payments, analytics)?",
            "Content Ownership": "Who will provide the final website copy, images, logo, and brand assets, and when will they be ready?",
            "Definition of Done": "How will we define launch completion (e.g., hosting/deployment target, browser/mobile testing, and handoff)?",
        },
    },
    "mobile_app": {
        "label": "Mobile App",
        "patterns": {
            "Scope/Pages": [
                (r"\b\d+\s*[- ]?\s*(?:screens?|views?|flows?)\b", "Screen count"),
                (
                    r"\b(?:ios(?:\s+and\s+android)?|android(?:\s+and\s+ios)?|cross[- ]?platform|"
                    r"react native|flutter|swift|kotlin|mobile app(?:lication)?|app|tablet app|mvp|"
                    r"onboarding flow|home screen|profile screen)\b",
                    "Platform / app scope",
                ),
            ],
            "Core Features": [
                (
                    r"\b(?:push notifications?|offline mode|offline sync|biometric(?:s| login)?|face\s?id|"
                    r"touch\s?id|in[- ]?app purchases?|apple pay|google pay|stripe|subscriptions?|"
                    r"gps|location tracking|maps?|camera|qr(?:\s+scanner)?|chat|messaging|"
                    r"auth(?:entication)?|login|otp|social login|dark mode|api integration|backend)\b",
                    "Mobile feature",
                ),
            ],
            "Content Ownership": [
                (
                    r"\b(?:(?:we|i|our team|the client)(?:'ll| will)?\s+(?:provide|supply|send|write|deliver|handle)\s+"
                    r"[^.!?\n]{0,60}?(?:copy|text|content|images?|icons?|assets?|branding|logo|app store screenshots?))\b",
                    "Client-provided assets",
                ),
                (
                    r"\b(?:need(?:s)?\s+(?:app icon|ui assets?|copywriting|branding)|"
                    r"no\s+(?:designs?|wireframes?|assets?)\s+yet)\b",
                    "Asset creation requirement",
                ),
            ],
            "Deadline/Timeline": SHARED_TIMELINE_PATTERNS,
            "Budget": SHARED_BUDGET_PATTERNS,
            "Definition of Done": [
                (
                    r"\b(?:app store|play store|testflight|firebase app distribution|beta release|"
                    r"crash[- ]?free|tested on\s+[^.!?\n]{2,40}|deployed to\s+[^.!?\n]{2,40}|"
                    r"source code\s+(?:in|on)\s+(?:github|gitlab|bitbucket|repo)|handoff\s+[^.!?\n]{2,40})\b",
                    "Release / handoff criterion",
                ),
            ],
        },
        "missing_notes": {
            "Scope/Pages": "Target platforms (iOS, Android, or both) and exact screen/flow count not specified.",
            "Core Features": "Core mobile capabilities (auth, push notifications, offline mode, payments, backend) not specified.",
            "Content Ownership": "Who provides app copy, icons, App Store screenshots, and backend APIs is not stated.",
            "Deadline/Timeline": "No concrete TestFlight/beta or App Store/Play Store launch date provided.",
            "Budget": "No budget figure, range, or pricing constraint stated.",
            "Definition of Done": "No store submission, device testing matrix, or source-code handoff criteria stated.",
        },
        "questions": {
            "Scope/Pages": "Which platforms do you need (iOS, Android, or both) and roughly how many core screens/flows are in v1?",
            "Core Features": "Which mobile features are required{ref} (e.g., login/OTP, push notifications, offline mode, payments, GPS)?",
            "Content Ownership": "Who will provide the app copy, brand assets, and backend APIs (or do those need to be built too)?",
            "Definition of Done": "Does completion include App Store / Google Play submission, TestFlight beta, and full source repo handoff?",
        },
    },
    "graphic_ui": {
        "label": "Graphic / UI Design",
        "patterns": {
            "Scope/Pages": [
                (r"\b\d+\s*[- ]?\s*(?:screens?|artboards?|slides?|concepts?|variations?|posts?|pages?)\b", "Deliverable count"),
                (
                    r"\b(?:logo(?:\s+design)?|brand identity|brand guidelines?|style guide|ui kit|"
                    r"design system|figma(?:\s+file)?|wireframes?|mockup(?:s)?|prototype|"
                    r"social media kit|pitch deck|slide deck|packaging|poster|flyer|brochure|"
                    r"ui(?:/|\s+)ux(?:\s+design)?|landing page design|app design)\b",
                    "Design deliverable",
                ),
            ],
            "Core Features": [
                (
                    r"\b(?:color palette|typography|font pairing|component library|auto[- ]?layout|"
                    r"interactive prototype|dark mode|light mode|responsive breakpoints?|"
                    r"iconography|custom illustrations?|print[- ]?ready|cmyk|bleed|accessibility|wcag)\b",
                    "Design specification",
                ),
            ],
            "Content Ownership": [
                (
                    r"\b(?:(?:we|i|our team|the client)(?:'ll| will)?\s+(?:provide|supply|send|share|deliver)\s+"
                    r"[^.!?\n]{0,60}?(?:brand guidelines?|copy|text|photos?|images?|logo|fonts?|content|assets?))\b",
                    "Client-provided brand/content",
                ),
                (
                    r"\b(?:starting from scratch|no\s+(?:logo|brand guidelines?|copy|assets?)\s+yet|"
                    r"need(?:s)?\s+(?:copywriting|stock photos?|illustrations?))\b",
                    "Content/asset gap",
                ),
            ],
            "Deadline/Timeline": SHARED_TIMELINE_PATTERNS,
            "Budget": SHARED_BUDGET_PATTERNS,
            "Definition of Done": [
                (
                    r"\b(?:figma|adobe\s+(?:illustrator|photoshop|xd)|sketch|svg|png|pdf|eps|"
                    r"source files?|vector files?|print[- ]?ready|\d+\s+rounds?\s+of\s+revisions?|"
                    r"revision rounds?|commercial license|handoff)\b",
                    "File format / revision criterion",
                ),
            ],
        },
        "missing_notes": {
            "Scope/Pages": "Exact design deliverables, screen/artboard count, or format dimensions not specified.",
            "Core Features": "Design specs (design system, prototype, breakpoints, print vs. digital) not specified.",
            "Content Ownership": "Who provides copy, brand guidelines, fonts, and imagery is not stated.",
            "Deadline/Timeline": "No target date for initial concepts, revision rounds, or final delivery provided.",
            "Budget": "No budget figure, range, or pricing constraint stated.",
            "Definition of Done": "Required source/export formats (Figma, SVG, PDF) and included revision rounds not stated.",
        },
        "questions": {
            "Scope/Pages": "What exact deliverables and counts are needed (e.g., logo concepts, Figma screens, pitch deck slides, print sizes)?",
            "Core Features": "Which design specifications are required{ref} (e.g., interactive prototype, component library, print-ready CMYK)?",
            "Content Ownership": "Do you already have brand guidelines, copy, fonts, and photos to share, or are we creating those from scratch?",
            "Definition of Done": "Which final file formats (e.g., Figma, SVG, PDF) and how many rounds of revisions should be included?",
        },
    },
}


def normalize_project_type(project_type: str | None) -> str:
    if project_type in VALID_PROJECT_TYPES:
        return project_type
    return "website"


def _find_vague_spans(request_text: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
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

    raw_matches.sort(key=lambda item: (item["start"], -(item["end"] - item["start"])))
    spans: list[dict[str, Any]] = []
    last_end = -1
    for item in raw_matches:
        if item["start"] >= last_end:
            spans.append(item)
            last_end = item["end"]

    unclear_items: list[dict[str, Any]] = []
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
                "start": item["start"],
                "end": item["end"],
            }
        )

    return spans, unclear_items


def _extract_confirmed(request_text: str, project_type: str) -> list[dict[str, Any]]:
    """Extract confirmed details with exact substring quotes and offsets from request_text."""
    template = PROJECT_TEMPLATES[project_type]
    patterns_by_dim: dict[str, list[tuple[str, str]]] = template["patterns"]
    confirmed: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    for dimension, patterns in patterns_by_dim.items():
        for pattern, label in patterns:
            for match in re.finditer(pattern, request_text, flags=re.IGNORECASE):
                raw_quote = match.group(0)
                quote = raw_quote.strip()
                if not quote or quote not in request_text:
                    continue
                leading_trim = len(raw_quote) - len(raw_quote.lstrip())
                start = match.start() + leading_trim
                end = start + len(quote)
                dedupe_key = (dimension, quote.lower())
                if dedupe_key in seen:
                    continue
                seen.add(dedupe_key)
                confirmed.append(
                    {
                        "dimension": dimension,
                        "label": label,
                        "quote": quote,
                        "start": start,
                        "end": end,
                    }
                )

    return confirmed


def _assign_highlight_spans(
    confirmed: list[dict[str, Any]],
    unclear: list[dict[str, Any]],
    all_vague_spans: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Build a unified, non-overlapping list of highlight_spans for the left pane
    and attach span_id to every confirmed and unclear item for Click-to-Highlight sync.
    """
    candidates: list[dict[str, Any]] = []

    # Add all vague spans first (higher visual priority for amber highlighting)
    for item in all_vague_spans:
        candidates.append(
            {
                "start": item["start"],
                "end": item["end"],
                "quote": item["quote"],
                "kind": "unclear",
                "reason": item["reason"],
                "priority": 2,
            }
        )

    for item in confirmed:
        candidates.append(
            {
                "start": item["start"],
                "end": item["end"],
                "quote": item["quote"],
                "kind": "confirmed",
                "reason": f'{item["dimension"]} ({item["label"]})',
                "priority": 1,
            }
        )

    # Sort by start asc, higher priority first, longer span first
    candidates.sort(key=lambda c: (c["start"], -c["priority"], -(c["end"] - c["start"])))

    highlight_spans: list[dict[str, Any]] = []
    last_end = -1
    for cand in candidates:
        if cand["start"] >= last_end:
            span_id = f"span-{len(highlight_spans)}"
            highlight_spans.append(
                {
                    "span_id": span_id,
                    "start": cand["start"],
                    "end": cand["end"],
                    "quote": cand["quote"],
                    "kind": cand["kind"],
                    "reason": cand["reason"],
                }
            )
            last_end = cand["end"]

    def _find_best_span_id(start: int, end: int) -> str | None:
        for sp in highlight_spans:
            if sp["start"] == start and sp["end"] == end:
                return sp["span_id"]
        for sp in highlight_spans:
            if max(sp["start"], start) < min(sp["end"], end):
                return sp["span_id"]
        return None

    for item in unclear:
        item["span_id"] = _find_best_span_id(item["start"], item["end"])

    for item in confirmed:
        item["span_id"] = _find_best_span_id(item["start"], item["end"])

    return highlight_spans


def _build_missing(confirmed: list[dict[str, Any]], project_type: str) -> list[dict[str, str]]:
    """Check all 6 core brief dimensions and mark any unconfirmed dimension as To be confirmed."""
    confirmed_dimensions = {item["dimension"] for item in confirmed}
    missing_notes = PROJECT_TEMPLATES[project_type]["missing_notes"]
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
    confirmed: list[dict[str, Any]],
    missing: list[dict[str, str]],
    project_type: str,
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

    type_label = PROJECT_TEMPLATES[project_type]["label"]
    lines = [f"PROJECT BRIEF (DRAFT) — {type_label}", ""]
    for dim in CORE_DIMENSIONS:
        lines.append(f"- {dim}: {fields[dim]}")

    return {
        "project_type": type_label,
        "fields": fields,
        "text": "\n".join(lines),
        "missing_count": len(missing),
    }


def _build_deliverables(confirmed: list[dict[str, Any]], project_type: str) -> list[dict[str, Any]]:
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
        type_label = PROJECT_TEMPLATES[project_type]["label"]
        deliverables.append(
            {
                "id": "deliv-1",
                "text": f"{type_label} deliverables list: To be confirmed with client",
                "checked": False,
            }
        )

    return deliverables


def _build_questions(
    confirmed: list[dict[str, Any]],
    unclear: list[dict[str, Any]],
    missing: list[dict[str, str]],
    project_type: str,
) -> list[str]:
    """Generate a short, prioritised, numbered-ready list of client clarification questions."""
    missing_dims = {item["dimension"] for item in missing}
    tmpl_questions = PROJECT_TEMPLATES[project_type]["questions"]
    questions: list[str] = []

    if "Scope/Pages" in missing_dims:
        questions.append(tmpl_questions["Scope/Pages"])
    elif "Core Features" in missing_dims:
        scope_quotes = [c["quote"] for c in confirmed if c["dimension"] == "Scope/Pages"]
        scope_ref = f' for the "{scope_quotes[0]}"' if scope_quotes else ""
        questions.append(tmpl_questions["Core Features"].format(ref=scope_ref))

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

    if "Budget" in missing_dims:
        questions.append("What budget range has been allocated for this project?")

    if "Content Ownership" in missing_dims:
        questions.append(tmpl_questions["Content Ownership"])

    if "Definition of Done" in missing_dims:
        questions.append(tmpl_questions["Definition of Done"])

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


def analyze_deterministic(
    request_text: str,
    project_type: str = "website",
    ai_status: str = "deterministic",
    status_message: str = "Running on Deterministic Engine",
) -> dict[str, Any]:
    """Run the 100% local deterministic regex/keyword analysis engine."""
    ptype = normalize_project_type(project_type)
    vague_spans, unclear = _find_vague_spans(request_text)
    confirmed = _extract_confirmed(request_text, ptype)
    highlight_spans = _assign_highlight_spans(confirmed, unclear, vague_spans)
    missing = _build_missing(confirmed, ptype)
    draft_brief = _build_draft_brief(confirmed, missing, ptype)
    deliverables = _build_deliverables(confirmed, ptype)
    questions = _build_questions(confirmed, unclear, missing, ptype)

    return {
        "original_text": request_text,
        "project_type": ptype,
        "project_type_label": PROJECT_TEMPLATES[ptype]["label"],
        "engine": "deterministic",
        "ai_status": ai_status,
        "status_message": status_message,
        "vague_spans": vague_spans,
        "highlight_spans": highlight_spans,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "draft_brief": draft_brief,
        "deliverables": deliverables,
        "questions": questions,
    }


def _locate_quote_span(request_text: str, quote: str) -> tuple[int, int] | None:
    """Locate exact character offsets for a quote in request_text, returning None if ungrounded."""
    if not quote:
        return None
    idx = request_text.find(quote)
    if idx != -1:
        return idx, idx + len(quote)
    match = re.search(re.escape(quote), request_text, flags=re.IGNORECASE)
    if match:
        return match.start(), match.end()
    return None


def _format_model_display(model: str) -> str:
    """Return a clean human-readable model label for the UI status badge."""
    known = {
        "gemini-2.0-flash": "Gemini 2.0 Flash",
        "gemini-3.8-flash": "Gemini 3.8 Flash",
        "gemini-2.5-flash": "Gemini 2.5 Flash",
        "deepseek-v4-flash": "DeepSeek V4 Flash",
    }
    return known.get(model.lower(), model)


def get_llm_config() -> dict[str, str] | None:
    """
    Resolve OpenAI-compatible LLM configuration from environment variables.
    Priority: LLM_API_KEY -> GEMINI_API_KEY -> GROQ_API_KEY -> ADAPTION_API_KEY.
    """
    llm_key = os.getenv("LLM_API_KEY", "").strip()
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    adaption_key = os.getenv("ADAPTION_API_KEY", "").strip()

    api_key = ""
    provider = "gemini"

    if llm_key:
        api_key = llm_key
        if llm_key.startswith("gsk_"):
            provider = "groq"
        elif llm_key.startswith("AIza"):
            provider = "gemini"
    elif gemini_key:
        api_key = gemini_key
        provider = "gemini"
    elif groq_key:
        api_key = groq_key
        provider = "groq"
    elif adaption_key:
        api_key = adaption_key
        provider = "adaption"

    if not api_key:
        return None

    api_key = api_key.strip().strip('"').strip("'")

    default_urls = {
        "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "groq": "https://api.groq.com/openai/v1",
        "adaption": "https://api.prod.adaptionlabs.ai/api/v1",
    }
    default_models = {
        "gemini": os.getenv("GEMINI_MODEL", "").strip() or "gemini-2.0-flash",
        "groq": "openai/gpt-oss-120b",
        "adaption": "deepseek-v4-flash",
    }

    base_url = os.getenv("LLM_BASE_URL", "").strip() or default_urls[provider]
    model = os.getenv("LLM_MODEL", "").strip() or default_models[provider]

    return {
        "api_key": api_key,
        "provider": provider,
        "base_url": base_url.rstrip("/"),
        "model": model,
        "display_model": _format_model_display(model),
    }


def _strip_json_fences(raw_text: str) -> str:
    """Remove optional ```json ... ``` markdown fences and isolate the outer JSON object."""
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip(), flags=re.IGNORECASE).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


VAGUE_TIMELINE_RE = re.compile(
    r"^(?:asap|soon|quickly|urgent|urgently|fast|tbd|right\s+away|next\s+week|shortly|immediately)[.!?\s]*$",
    re.IGNORECASE,
)
SPECIFIC_DATE_RE = re.compile(
    r"(?:\d|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|q[1-4]|monday|tuesday|wednesday|thursday|friday|eod|eow|eom)",
    re.IGNORECASE,
)


def _is_vague_timeline_quote(quote: str) -> bool:
    """Return True if a Deadline/Timeline quote is vague with no concrete date or number."""
    cleaned = quote.strip().rstrip(".!?,;:")
    if VAGUE_TIMELINE_RE.match(cleaned):
        return True
    if not SPECIFIC_DATE_RE.search(cleaned):
        return True
    return False


def _validate_and_normalize_ai_result(
    raw_data: dict[str, Any],
    request_text: str,
    project_type: str,
    fallback: dict[str, Any],
    display_model: str,
) -> dict[str, Any]:
    """Ensure AI output strictly obeys verbatim quoting and 6-dimension 'To be confirmed' rules."""
    confirmed: list[dict[str, Any]] = []
    seen_confirmed: set[tuple[str, str]] = set()
    moved_vague_timelines: list[dict[str, Any]] = []

    for item in raw_data.get("confirmed", []):
        if not isinstance(item, dict):
            continue
        quote = str(item.get("quote", "")).strip()
        dimension = str(item.get("dimension", "")).strip()
        label = str(item.get("label", "Confirmed detail")).strip()
        span = _locate_quote_span(request_text, quote)
        if span and dimension in CORE_DIMENSIONS:
            exact_quote = request_text[span[0]:span[1]]
            if dimension == "Deadline/Timeline" and _is_vague_timeline_quote(exact_quote):
                moved_vague_timelines.append(
                    {
                        "quote": exact_quote,
                        "reason": "Unbounded or urgent timeline without a concrete target date.",
                        "start": span[0],
                        "end": span[1],
                    }
                )
                continue
            dedupe = (dimension, exact_quote.lower())
            if dedupe not in seen_confirmed:
                seen_confirmed.add(dedupe)
                confirmed.append(
                    {
                        "dimension": dimension,
                        "label": label,
                        "quote": exact_quote,
                        "start": span[0],
                        "end": span[1],
                    }
                )

    if not confirmed:
        confirmed = [dict(c) for c in fallback["confirmed"]]

    unclear: list[dict[str, Any]] = []
    vague_spans: list[dict[str, Any]] = []
    seen_unclear: set[str] = set()
    req_len = len(request_text.strip())
    req_words = len(request_text.split())

    for item in raw_data.get("unclear", []):
        if not isinstance(item, dict):
            continue
        quote = str(item.get("quote", "")).strip()
        reason = str(item.get("reason", "")).strip()
        span = _locate_quote_span(request_text, quote)
        if span and reason:
            exact_quote = request_text[span[0]:span[1]]
            # Reject full-sentence unclear quotes; unclear must be short vague words/phrases
            if (req_words >= 3 and len(exact_quote) >= 0.85 * req_len) or len(exact_quote.split()) > 5:
                continue
            key = exact_quote.lower()
            if key not in seen_unclear:
                seen_unclear.add(key)
                entry = {
                    "quote": exact_quote,
                    "reason": reason,
                    "start": span[0],
                    "end": span[1],
                }
                unclear.append(entry)
                vague_spans.append(dict(entry))

    for moved in moved_vague_timelines:
        key = moved["quote"].lower()
        if key not in seen_unclear:
            seen_unclear.add(key)
            unclear.append(moved)
            vague_spans.append(dict(moved))

    if not unclear:
        unclear = [dict(u) for u in fallback["unclear"]]
        vague_spans = [dict(v) for v in fallback["vague_spans"]]

    highlight_spans = _assign_highlight_spans(confirmed, unclear, vague_spans)
    missing = _build_missing(confirmed, project_type)
    draft_brief = _build_draft_brief(confirmed, missing, project_type)
    deliverables = _build_deliverables(confirmed, project_type)

    questions: list[str] = []
    for q in raw_data.get("questions", []):
        if isinstance(q, dict):
            text = str(
                q.get("question") or q.get("text") or q.get("label") or q.get("prompt") or ""
            ).strip()
        elif isinstance(q, str):
            text = q.strip()
        else:
            text = ""
        if text:
            questions.append(text)
    questions = questions[:6] or fallback["questions"]

    return {
        "original_text": request_text,
        "project_type": project_type,
        "project_type_label": PROJECT_TEMPLATES[project_type]["label"],
        "engine": "ai",
        "ai_status": "ai_live",
        "status_message": f"Live AI Mode ({display_model})",
        "vague_spans": vague_spans,
        "highlight_spans": highlight_spans,
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
        "draft_brief": draft_brief,
        "deliverables": deliverables,
        "questions": questions,
    }


def _resolve_model(config: dict[str, str]) -> str:
    """Resolve and cache an available model ID via a one-time /models lookup."""
    global _CACHED_MODEL
    explicit_model = os.getenv("LLM_MODEL", "").strip() or os.getenv("GEMINI_MODEL", "").strip()
    if explicit_model:
        return explicit_model

    if config.get("provider") != "gemini":
        return config["model"]

    if _CACHED_MODEL is None:
        models_url = f"{config['base_url']}/models"
        req = urllib.request.Request(
            models_url,
            headers={"Authorization": f"Bearer {config['api_key']}"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        model_ids = [
            str(item.get("id", "")).strip()
            for item in data.get("data", [])
            if isinstance(item, dict) and item.get("id")
        ]
        excluded_tokens = ("tts", "audio", "image", "imagen", "veo", "embed", "vision", "live")
        text_models = [
            m for m in model_ids
            if not any(tok in m.lower() for tok in excluded_tokens)
        ]
        chosen = (
            next((m for m in text_models if "flash-lite" in m.lower()), None)
            or next((m for m in text_models if "flash" in m.lower()), None)
            or next((m for m in text_models if "gemini" in m.lower()), None)
        )
        if not chosen:
            raise ValueError(f"No Gemini/flash models returned by {models_url}")
        _CACHED_MODEL = chosen.split("/")[-1]

    print(f"[Live AI] resolved model={_CACHED_MODEL}", flush=True)
    return _CACHED_MODEL


def _analyze_with_llm(
    request_text: str,
    project_type: str,
    config: dict[str, str],
    fallback: dict[str, Any],
) -> dict[str, Any]:
    """Call any OpenAI-compatible chat completions endpoint and verify quotes strictly."""
    model = _resolve_model(config)
    display_model = _format_model_display(model)

    type_label = PROJECT_TEMPLATES[project_type]["label"]
    prompt = (
        f"Analyze this raw client request for a '{type_label}' project and return ONLY valid JSON with keys:\n"
        '- "confirmed": list of {"dimension", "label", "quote"}\n'
        '- "unclear": list of {"quote", "reason"}\n'
        '- "questions": flat JSON array of up to 6 plain strings (NO objects/dicts inside "questions")\n\n'
        f"Allowed dimensions for confirmed: {', '.join(CORE_DIMENSIONS)}.\n"
        "Rules:\n"
        "1. Every quote MUST be an exact verbatim substring of the request. Never invent facts.\n"
        '2. Every "unclear" quote MUST be ONLY the exact short vague word or phrase (1-4 words, e.g. "modern", "quickly", "clean", "ASAP", "sleek", "soon"), NEVER a full sentence.\n'
        '3. Vague timeline words ("ASAP", "soon", "quickly", "urgent", "next week", "right away", "fast") MUST go under "unclear" and NEVER under "confirmed" Deadline/Timeline.\n\n'
        f"Request:\n{request_text}"
    )

    url = f"{config['base_url']}/chat/completions"
    payload = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {config['api_key']}",
        },
        method="POST",
    )

    print(f"[Live AI] calling model={model} url={url}", flush=True)
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw_body = resp.read().decode("utf-8")
    print(f"[Live AI] response received len={len(raw_body)}", flush=True)

    body = json.loads(raw_body)
    content = body["choices"][0]["message"]["content"]
    try:
        parsed = json.loads(_strip_json_fences(content))
    except json.JSONDecodeError:
        print(
            f"[Live AI ERROR] JSONDecodeError raw_content={content[:500]!r}",
            file=sys.stderr,
            flush=True,
        )
        raise
    if not isinstance(parsed, dict):
        return fallback

    return _validate_and_normalize_ai_result(
        parsed,
        request_text,
        project_type,
        fallback,
        display_model,
    )


def analyze_request(
    request_text: str,
    project_type: str = "website",
    use_ai: bool = False,
) -> dict[str, Any]:
    """Analyze a raw client request, using OpenAI-compatible Live AI if requested and configured, else deterministic."""
    mode = "ai" if use_ai else "deterministic"
    print(
        f"[Live AI] mode={mode}, has_gemini={bool(os.getenv('GEMINI_API_KEY'))}, "
        f"has_llm={bool(os.getenv('LLM_API_KEY'))}, has_adaption={bool(os.getenv('ADAPTION_API_KEY'))}",
        flush=True,
    )
    ptype = normalize_project_type(project_type)
    if not use_ai:
        return analyze_deterministic(
            request_text,
            project_type=ptype,
            ai_status="deterministic",
            status_message="Deterministic Engine",
        )

    config = get_llm_config()
    if not config:
        return analyze_deterministic(
            request_text,
            project_type=ptype,
            ai_status="fallback_no_key",
            status_message="Deterministic Engine — no API key configured",
        )

    fallback = analyze_deterministic(
        request_text,
        project_type=ptype,
        ai_status="fallback_error",
        status_message="Deterministic Engine — Live AI unavailable, safely fell back",
    )

    try:
        return _analyze_with_llm(request_text, ptype, config, fallback)
    except urllib.error.HTTPError as e:
        err_body = ""
        try:
            err_body = e.read().decode("utf-8", errors="replace").strip()
        except Exception:
            pass
        print(
            f"[Live AI ERROR] {type(e).__name__}: HTTP {e.code} {err_body[:200]}",
            file=sys.stderr,
            flush=True,
        )
        return fallback
    except Exception as e:
        print(f"[Live AI ERROR] {type(e).__name__}: {e}", file=sys.stderr, flush=True)
        return fallback
