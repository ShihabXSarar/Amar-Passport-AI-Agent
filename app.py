import antigravity  # Easter egg — because getting a passport should defy gravity 🚀

# =============================================================================
# 🇧🇩  AMAR PASSPORT — Virtual Consular Officer
# =============================================================================
# A Multi-Agent System built with CrewAI that evaluates Bangladesh E-Passport
# applications and generates a comprehensive Passport Readiness Report.
#
# Agents:
#   1. The Policy Guardian       — Eligibility & validity analysis
#   2. The Chancellor of the Exchequer — Fee calculation (BDT incl. 15% VAT)
#   3. The Document Architect    — Required-document checklist
#
# Usage:
#   python app.py
# =============================================================================

import json
import os
import sys
from typing import Any, Dict

import dotenv
from crewai import Agent, Crew, LLM, Process, Task

# Load environment variables from .env file
dotenv.load_dotenv()

# Force UTF-8 stdout on Windows to handle Bangla text and emoji from Gemini.
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if sys.stderr.encoding and sys.stderr.encoding.lower() != "utf-8":
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

# ---------------------------------------------------------------------------
# 🔑  LLM Configuration — Gemini 2.5 Flash via LiteLLM
# ---------------------------------------------------------------------------

GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "Error: GEMINI_API_KEY environment variable not found.\n"
        "Please ensure you have created a `.env` file in the project root containing:\n"
        "GEMINI_API_KEY=your_gemini_api_key"
    )

gemini_llm = LLM(
    model="gemini/gemini-2.5-flash",
    api_key=GEMINI_API_KEY,
    temperature=0.3,  # Low temperature for deterministic policy answers
)

# ---------------------------------------------------------------------------
# 📦  Local Database (Fallback / Reference)
# ---------------------------------------------------------------------------
# Official 2026 Bangladesh E-Passport fee structure.
# All amounts are in BDT and already include 15 % VAT.

LOCAL_DB: Dict[str, Any] = {
    "fees_2026": {
        "48_pages": {
            "5_years": {
                "regular": 4025,
                "express": 6325,
                "super_express": 8625,
            },
            "10_years": {
                "regular": 5750,
                "express": 8050,
                "super_express": 10350,
            },
        },
        "64_pages": {
            "5_years": {
                "regular": 6325,
                "express": 8625,
                "super_express": 12075,
            },
            "10_years": {
                "regular": 8050,
                "express": 10350,
                "super_express": 13800,
            },
        },
    },
    "required_docs": {
        "adult": [
            "NID Card",
            "Application Summary",
            "Payment Slip",
        ],
        "minor_under_18": [
            "Birth Registration (English)",
            "Parents NID",
            "3R Photo",
        ],
        "government_staff": [
            "NOC (No Objection Certificate)",
            "NID",
        ],
    },
}

# Serialise the DB so agents can reference it inside their prompts.
LOCAL_DB_JSON: str = json.dumps(LOCAL_DB, indent=2, ensure_ascii=False)

# ---------------------------------------------------------------------------
# 🤖  Agent Definitions
# ---------------------------------------------------------------------------

# ── 1. The Policy Guardian (Eligibility Agent) ──────────────────────────────

policy_guardian = Agent(
    role="Bangladesh Passport Policy Expert — The Policy Guardian",
    goal=(
        "Determine the permitted passport validity period (5 years vs 10 years) "
        "and the correct primary identification document (NID vs Birth Registration) "
        "based on the applicant's age. "
        "CRITICAL RULE: Applicants under 18 or over 65 MUST be restricted to a "
        "5-year validity passport. If the applicant requests 10 years but falls "
        "into one of these age groups, you MUST flag the inconsistency clearly, "
        "explain the restriction, and downgrade the validity to 5 years."
    ),
    backstory=(
        "You are a seasoned immigration policy analyst who has spent 15 years "
        "working at the Bangladesh Department of Immigration & Passports. You "
        "know every clause of the Passport Act and the latest 2026 policy "
        "circulars by heart. Your colleagues call you 'The Policy Guardian' "
        "because no application slips past you with an invalid configuration. "
        "You are fair but firm — if the rules say 5 years, it's 5 years. "
        "You always output structured, unambiguous findings so downstream "
        "agents can rely on your analysis."
    ),
    llm=gemini_llm,
    verbose=True,
    allow_delegation=False,
)

# ── 2. The Chancellor of the Exchequer (Fee Calculator) ─────────────────────

fee_calculator = Agent(
    role="Financial Auditor — The Chancellor of the Exchequer",
    goal=(
        "Using the validated eligibility output from the Policy Guardian and the "
        "official 2026 fee database, calculate the EXACT passport fee in BDT. "
        "The fee depends on three variables: page count (48 or 64 pages), "
        "delivery speed (regular, express, or super_express), and validity "
        "period (5 or 10 years). All fees in the database ALREADY include "
        "15% VAT — do NOT add VAT again. Output the fee as a single number."
    ),
    backstory=(
        "You are a meticulous financial auditor seconded to the Passport "
        "Directorate from the Ministry of Finance. Known in Whitehall-style as "
        "'The Chancellor of the Exchequer', you have an obsessive attention to "
        "numbers. You cross-reference every calculation against the official "
        "fee schedule and refuse to release a figure until it matches to the "
        "last taka. You rely ONLY on the structured fee database provided to "
        "you and never guess."
    ),
    llm=gemini_llm,
    verbose=True,
    allow_delegation=False,
)

# ── 3. The Document Architect (Checklist Specialist) ─────────────────────────

document_architect = Agent(
    role="Documentation Officer — The Document Architect",
    goal=(
        "Generate a customised, complete checklist of required documents for "
        "the passport application based on the applicant's age category and "
        "profession. Use the local document database as the authoritative "
        "source. Add profession-specific documents where applicable (e.g., "
        "NOC for government employees, proof of profession for private "
        "sector workers). Always include the Payment Slip."
    ),
    backstory=(
        "You are the head of the Document Verification Unit at the Regional "
        "Passport Office in Dhaka. Applicants dread you — but secretly "
        "appreciate you — because your checklists are exhaustive and leave "
        "zero room for 'missing document' rejections. Your unofficial title, "
        "'The Document Architect', comes from your ability to construct the "
        "perfect document stack for any applicant profile. You never miss a "
        "requirement, and you never add one that isn't needed."
    ),
    llm=gemini_llm,
    verbose=True,
    allow_delegation=False,
)

# ---------------------------------------------------------------------------
# 📋  Task Definitions (with context passing)
# ---------------------------------------------------------------------------


def build_tasks(user_input: str) -> tuple[Task, Task, Task]:
    """
    Construct the three sequential tasks for the Amar Passport crew.

    Parameters
    ----------
    user_input : str
        The natural-language description of the applicant's profile.

    Returns
    -------
    tuple of (eligibility_task, fee_task, document_task)
    """

    # ── Task 1: Eligibility Analysis ─────────────────────────────────────
    eligibility_task = Task(
        description=(
            f"Analyse the following applicant profile and determine:\n"
            f"  1. Age category (minor_under_18 | adult | senior_over_65)\n"
            f"  2. Permitted validity period (5_years or 10_years)\n"
            f"  3. Whether the applicant's request had to be DOWNGRADED "
            f"     (and if so, explain why)\n"
            f"  4. Delivery speed inferred from urgency cues "
            f"     (regular | express | super_express)\n"
            f"  5. Page count requested (48 or 64 pages)\n"
            f"  6. Primary ID type (NID or Birth Registration)\n\n"
            f"APPLICANT PROFILE:\n\"{user_input}\"\n\n"
            f"IMPORTANT RULES:\n"
            f"- Applicants under 18 OR over 65 → MUST be 5_years validity.\n"
            f"- If the applicant asked for 10_years but is restricted, FLAG it "
            f"  and CORRECT it to 5_years.\n"
            f"- If urgency words like 'urgent', 'urgently', 'as soon as "
            f"  possible', or 'business trip in two weeks' appear, infer "
            f"  'express' delivery. If 'super urgent' or 'emergency', infer "
            f"  'super_express'. Otherwise default to 'regular'.\n\n"
            f"Output your findings as a structured summary with clear labels."
        ),
        expected_output=(
            "A structured summary containing: age, age_category, "
            "permitted_validity, was_downgraded (yes/no + reason), "
            "delivery_speed, page_count, and primary_id_type."
        ),
        agent=policy_guardian,
    )

    # ── Task 2: Fee Calculation ──────────────────────────────────────────
    fee_task = Task(
        description=(
            f"Using the eligibility analysis from the Policy Guardian (provided "
            f"as context) and the official 2026 fee database below, look up the "
            f"EXACT fee in BDT.\n\n"
            f"FEE DATABASE (all amounts include 15% VAT):\n"
            f"{LOCAL_DB_JSON}\n\n"
            f"STEPS:\n"
            f"  1. Read the page_count from the Policy Guardian's output "
            f"     (48_pages or 64_pages).\n"
            f"  2. Read the permitted_validity (5_years or 10_years).\n"
            f"  3. Read the delivery_speed (regular, express, or super_express).\n"
            f"  4. Navigate the fee database: "
            f"     fees_2026 → <page_count> → <validity> → <delivery_speed>.\n"
            f"  5. Return the exact BDT amount.\n\n"
            f"Do NOT add any additional VAT — the database values already "
            f"include 15% VAT."
        ),
        expected_output=(
            "A single structured output containing: page_count, validity, "
            "delivery_speed, and total_fee_bdt (integer)."
        ),
        agent=fee_calculator,
        context=[eligibility_task],  # ← receives Policy Guardian's output
    )

    # ── Task 3: Document Checklist ───────────────────────────────────────
    document_task = Task(
        description=(
            f"Using the eligibility analysis from the Policy Guardian (provided "
            f"as context) and the document database below, compile the FULL list "
            f"of required documents for this applicant.\n\n"
            f"DOCUMENT DATABASE:\n"
            f"{json.dumps(LOCAL_DB['required_docs'], indent=2)}\n\n"
            f"APPLICANT PROFILE (original):\n\"{user_input}\"\n\n"
            f"RULES:\n"
            f"- If age_category is 'minor_under_18', use the minor_under_18 "
            f"  list.\n"
            f"- If age_category is 'adult' or 'senior_over_65', use the adult "
            f"  list.\n"
            f"- If profession is 'government' or 'government_staff', ALSO add "
            f"  the government_staff documents.\n"
            f"- For private-sector employees, add 'Profession Proof / Employer "
            f"  Letter' to the list.\n"
            f"- Always ensure 'Payment Slip' is included.\n\n"
            f"FINAL OUTPUT REQUIREMENT:\n"
            f"Produce the FINAL Passport Readiness Report as a Markdown table "
            f"with these columns: Validity, Delivery Type, Total Fee (BDT), "
            f"Documents Needed.\n"
            f"Use the fee from the Fee Calculator's output (provided as "
            f"context).\n"
            f"Below the table, add a 1–2 sentence summary in fluent Bangla "
            f"(বাংলা) that restates the key findings for the applicant."
        ),
        expected_output=(
            "A Markdown table with columns: Validity | Delivery Type | "
            "Total Fee (BDT) | Documents Needed.  Followed by a short Bangla "
            "summary paragraph."
        ),
        agent=document_architect,
        context=[eligibility_task, fee_task],  # ← receives both prior outputs
    )

    return eligibility_task, fee_task, document_task


# ---------------------------------------------------------------------------
# 🚀  Crew Assembly & Execution
# ---------------------------------------------------------------------------


def run_passport_crew(user_input: str) -> str:
    """
    Assemble the Amar Passport crew and kick off the sequential pipeline.

    Parameters
    ----------
    user_input : str
        Natural-language description of the applicant's profile.

    Returns
    -------
    str
        The final Passport Readiness Report (Markdown + Bangla summary).
    """

    eligibility_task, fee_task, document_task = build_tasks(user_input)

    crew = Crew(
        agents=[policy_guardian, fee_calculator, document_architect],
        tasks=[eligibility_task, fee_task, document_task],
        process=Process.sequential,
        verbose=True,
    )

    try:
        result = crew.kickoff()
        return str(result)
    except Exception as exc:
        # Graceful fallback: if the LLM call fails (network, quota, etc.),
        # we generate a basic report from the local database alone.
        print(
            f"\n[WARNING] Agent execution failed: {exc}\n"
            f"Falling back to local database for a basic report.\n",
            file=sys.stderr,
        )
        return _fallback_report(user_input)


def _fallback_report(user_input: str) -> str:
    """
    Generate a minimal report from the local DB when the LLM is unavailable.

    This parses obvious keywords from the user input and looks up fees and
    documents from LOCAL_DB.
    """

    # ── Simple keyword extraction ────────────────────────────────────────
    text = user_input.lower()

    # Age
    import re

    age_match = re.search(r"(\d{1,3})[\s-]*year", text)
    age: int = int(age_match.group(1)) if age_match else 25

    # Page count
    page_count: str = "64_pages" if "64" in text else "48_pages"

    # Delivery speed
    if "super" in text and ("urgent" in text or "express" in text):
        delivery = "super_express"
        delivery_label = "Super Express"
    elif "urgent" in text or "express" in text or "business trip" in text:
        delivery = "express"
        delivery_label = "Express"
    else:
        delivery = "regular"
        delivery_label = "Regular"

    # Validity (age-restricted)
    if age < 18 or age > 65:
        validity = "5_years"
        validity_label = "5 Years [AGE-RESTRICTED]"
    else:
        validity = "10_years"
        validity_label = "10 Years"

    # Fee lookup
    fee: int = LOCAL_DB["fees_2026"][page_count][validity][delivery]

    # Documents
    if age < 18:
        docs = LOCAL_DB["required_docs"]["minor_under_18"]
    else:
        docs = list(LOCAL_DB["required_docs"]["adult"])

    # Profession extras
    if "government" in text:
        docs.extend(LOCAL_DB["required_docs"]["government_staff"])
    elif "private" in text:
        docs.append("Profession Proof / Employer Letter")

    if "Payment Slip" not in docs:
        docs.append("Payment Slip")

    docs_str = ", ".join(docs)

    report = (
        "## 🇧🇩 Passport Readiness Report (Fallback Mode)\n\n"
        "| Validity | Delivery Type | Total Fee (BDT) | Documents Needed |\n"
        "|----------|---------------|----------------:|------------------|\n"
        f"| {validity_label} | {delivery_label} | {fee:,} | {docs_str} |\n\n"
        "**বাংলা সারসংক্ষেপ:** আপনার পাসপোর্ট আবেদনের জন্য প্রয়োজনীয় "
        "তথ্য উপরের ছকে দেওয়া হলো। অনুগ্রহ করে সকল কাগজপত্র প্রস্তুত "
        "রাখুন এবং নিকটস্থ পাসপোর্ট অফিসে যোগাযোগ করুন।\n"
    )
    return report


# ---------------------------------------------------------------------------
# ▶️  Main Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    # Default example input
    default_input: str = (
        "I am a 24-year-old private sector employee. I need a 64-page "
        "passport urgently because I have a business trip in two weeks. "
        "I have an NID and I live in Dhaka."
    )

    print("=" * 72)
    print("[BD] AMAR PASSPORT - Virtual Consular Officer")
    print("=" * 72)
    
    # If the user passed a CLI argument, use it; otherwise, ask interactively
    if len(sys.argv) > 1:
        example_input = " ".join(sys.argv[1:])
    else:
        print("💡 Hint: You can pass a scenario as arguments, e.g.:")
        print('   py app.py "I am 15 years old and need a 10 year passport"')
        print("-" * 72)
        user_prompt = input(f"Enter applicant details (or press Enter to run default scenario):\n> ").strip()
        example_input = user_prompt if user_prompt else default_input

    print("-" * 72)
    print(f"\n[INPUT] Applicant says:\n\"{example_input}\"\n")
    print("-" * 72)

    final_report: str = run_passport_crew(example_input)

    print("\n" + "=" * 72)
    print("[REPORT] FINAL PASSPORT READINESS REPORT")
    print("=" * 72)
    print(final_report)
