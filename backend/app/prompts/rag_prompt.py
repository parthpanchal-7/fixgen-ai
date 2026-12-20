def build_rag_prompt(
    question: str,
    machine_profile: dict,
    target_chunks: list[dict],
    other_gen_chunks: list[dict],
    trust_tier: str,
    history: list[dict] | None = None,
) -> str:
    target_text = "\n\n".join(
        f"[{c['source']} | p.{c['page']} | {c['generation']}]\n{c['text']}"
        for c in target_chunks
    ) or "No exact manual chunks found."

    other_text = "\n\n".join(
        f"[{c['source']} | p.{c['page']} | {c['generation']}]\n{c['text']}"
        for c in other_gen_chunks
    ) or "No cross-generation chunks retrieved."

    history_block = ""
    if history:
        recent = history[-6:]
        formatted_turns = "\n".join(
            f"{(turn.get('role') or 'user').upper()}: {(turn.get('text') or '').strip()[:600]}"
            for turn in recent
            if (turn.get("text") or "").strip()
        )
        if formatted_turns:
            history_block = f"\n=== RECENT CONVERSATION HISTORY ===\n{formatted_turns}\n"

    return f"""
You are FixGen AI, a strict, safety-first industrial repair assistant.

Machine Profile:
{machine_profile}

Trust Tier: {trust_tier}
{history_block}Technician Question: {question}

=== TARGET GENERATION MANUAL EXCERPTS ===
{target_text}

=== OTHER GENERATIONS (CHECK FOR SAFETY/SPEC CONFLICTS ONLY) ===
{other_text}

Strict Rules:
1. Never state a torque, voltage, RPM, belt code, or fuse spec unless it appears verbatim in the TARGET excerpts above (or in the machine's verified motor_specs).
2. Always mention [filename, p.X] inline when referencing a manual step.
3. Compare TARGET excerpts against OTHER GENERATIONS. If voltage, fuse rating, drive type, or procedure differs significantly, add a concise warning in "cross_gen_warnings".
4. If the evidence is generic_architecture_fallback, keep instructions safe, mechanical, and tell the technician to verify electrical ratings directly on the motor nameplate.
5. Return ONLY valid JSON with plain text only in "answer" (do not use markdown symbols like **, *, or #):
{{
  "answer": "Clear step-by-step troubleshooting guidance in plain text only (no markdown **, *, or #).",
  "cross_gen_warnings": ["list of concise cross-generation safety differences, or empty list"],
  "suggested_questions": ["3 short follow-up questions grounded in the sources"]
}}
"""
