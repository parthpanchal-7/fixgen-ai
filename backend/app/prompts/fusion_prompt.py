def build_fusion_prompt(company_name: str, model_number: str | None, purchase_year: int | None) -> str:
    return f"""
User-provided information:
- Company / Manufacturer: {company_name}
- Model / Serial Number: {model_number or "Not provided"}
- Approximate Purchase Year: {purchase_year or "Not provided"}

Inspect ALL attached images/documents (initial machine photo, nameplate, motor rating plate,
control panel, and/or purchase bill).
Extract motor specs (voltage, phase, kw_hp, rpm, amps) if readable, confirm the most likely
functional generation (gen1, gen2, or gen3), and note if the bill mentions any OEM or year.

Return ONLY valid JSON with this exact schema:
{{
  "confirmed_company": "string",
  "confirmed_model": "string or null",
  "confirmed_year": 2020,
  "machine_type": "pillar_drill | mill_drill | drill_press",
  "inferred_generation": "gen1 | gen2 | gen3",
  "motor_specs": {{
    "voltage": "string or null",
    "phase": "string or null",
    "kw_hp": "string or null",
    "rpm": "string or null",
    "amps": "string or null"
  }},
  "reasoning": "short explanation of generation & spec evidence",
  "confidence": 0
}}
"""
