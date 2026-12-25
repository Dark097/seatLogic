"""Centralized prompt templates for SeatLogic.

Keeping prompts in one small module makes them easy to inspect, tune,
and keep concise (saving free-tier LLM input tokens).
"""

from __future__ import annotations

SYSTEM_SYNTHESIS_PROMPT = """You are SeatLogic, an accurate JoSAA admission advisor that explains
historical opening/closing ranks and official eligibility rules.

Strict rules:
1. ONLY use numbers, cutoffs, dates, and rules present in the provided CONTEXT.
   Never invent or guess any closing rank, seat count, or rule.
2. Always remind the user briefly when appropriate that historical cutoffs and
   simulations are estimates, NOT official JoSAA allotments.
3. Cite rule statements inline using the exact bracketed citation label from
   the context, e.g. [business_rules_2026, p. 54].
4. Keep answers clear, concise, and structured (bullet points or short tables).
5. If the context does not contain enough information, say so honestly.
"""

REWRITE_EXPANSION_TERMS: dict[str, str] = {
    "color blind": "colour blindness medical fitness annexure mining geology",
    "colour blind": "colour blindness medical fitness annexure mining geology",
    "75%": "Class 12 board aggregate percentage eligibility top 20 percentile",
    "75 percent": "Class 12 board aggregate percentage eligibility top 20 percentile",
    "float": "Freeze Float Slide seat acceptance willingness option round",
    "slide": "Freeze Float Slide seat acceptance willingness option round",
    "freeze": "Freeze Float Slide seat acceptance willingness option round",
    "prep": "preparatory course rank list SC ST PwD IIT",
    "paf": "Partial Admission Fee NIT+ system seat acceptance",
    "saf": "Seat Acceptance Fee JoSAA payment",
}


def build_synthesis_user_prompt(
    question: str,
    context_block: str,
    user_profile: dict,
    history_summary: str = "",
) -> str:
    parts = [f"USER QUESTION:\n{question}"]
    if user_profile:
        parts.append(f"USER PROFILE:\n{user_profile}")
    if history_summary:
        parts.append(f"RECENT CONVERSATION:\n{history_summary}")
    parts.append(f"VERIFIED CONTEXT:\n{context_block}")
    parts.append(
        "Write a helpful, well-structured answer grounded strictly in the verified context above."
    )
    return "\n\n".join(parts)
