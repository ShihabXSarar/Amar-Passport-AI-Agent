# 🇧🇩 Amar Passport — Multi-Agent Virtual Consular Officer

A production-ready Multi-Agent System (MAS) built with **CrewAI** that acts as a Virtual Consular Officer to evaluate Bangladesh E-Passport applications. The system processes a user's natural language profile and outputs a structured Readiness Report containing permitted validity, delivery type, calculated fees (including 15% VAT), and a customized document checklist.

---

## 🤖 The Crew Architecture

This application coordinates three specialized agents using a sequential pipeline:

```mermaid
graph TD
    Input[Applicant Profile] --> PolicyAgent[1. The Policy Guardian]
    PolicyAgent -->|Validates Validity & ID Type| FeeAgent[2. The Chancellor of the Exchequer]
    FeeAgent -->|Looks up official BDT Fee| DocAgent[3. The Document Architect]
    DocAgent -->|Compiles required checklist| Output[Passport Readiness Report]
```

### 1. 🛡️ The Policy Guardian (Eligibility Agent)
*   **Role**: Bangladesh Passport Policy Expert
*   **Goal**: Determines the permitted passport validity (5 vs 10 years) and required primary identification (NID vs English Birth Registration) based on the applicant's age.
*   **Constraint**: Under 18 or over 65 years old are strictly restricted to 5-year validity. If an applicant in this category requests 10-year validity, the Policy Guardian flags the inconsistency and downgrades the validity to 5 years.

### 2. 💰 The Chancellor of the Exchequer (Fee Calculator)
*   **Role**: Financial Auditor
*   **Goal**: Calculates the exact BDT passport fee using the Policy Guardian's output and the 2026 official fee schedule.
*   **Constraint**: Values in the local database are authoritative and already include 15% VAT.

### 3. 📂 The Document Architect (Checklist Specialist)
*   **Role**: Documentation Officer
*   **Goal**: Generates a customized, complete checklist of required documents (e.g., adding `NOC` for government employees, proof of profession for private-sector employees, or `Parents NID`/`3R Photo` for minors).

---

## 📦 Official 2026 Fee Structure

The system references this 2026 fee table (values in BDT, including 15% VAT):

| Pages | Validity | Regular | Express | Super Express |
| :--- | :--- | :--- | :--- | :--- |
| **48 Pages** | **5 Years** | 4,025 BDT | 6,325 BDT | 8,625 BDT |
| | **10 Years** | 5,750 BDT | 8,050 BDT | 10,350 BDT |
| **64 Pages** | **5 Years** | 6,325 BDT | 8,625 BDT | 12,075 BDT |
| | **10 Years** | 8,050 BDT | 10,350 BDT | 13,800 BDT |

---

## 🚀 Setup & Installation

### Prerequisites
*   Python 3.10+ (tested on Python 3.13)
*   A Gemini API Key (set up via a `.env` file)

### Step 1: Clone the Repository
```bash
git clone <your-repo-url>
cd "Amar Passport AI Agent"
```

### Step 2: Install Dependencies
```bash
py -m pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Create a file named `.env` in the root of the project and add your Gemini API key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

---

## ⚙️ Running & Testing

The script is interactive and supports multiple execution styles.

### Mode A: Interactive Prompt (No arguments)
Run the script without arguments:
```bash
py app.py
```
*You will be prompted to enter the applicant details. Press **Enter** to run the default scenario.*

### Mode B: Direct CLI Input (Passed as arguments)
Run it with your custom scenario directly in the terminal:
```bash
py app.py "I am a 15-year-old student. I want a 10-year validity, 48-page passport with express delivery."
```
*(The Policy Guardian will automatically flag the age restriction and downgrade validity to 5 years).*

### Test Scenarios to Try
1.  **Under 18 Inconsistency**: `py app.py "I am 15 years old. I want a 10-year passport."` (Expect: Corrected to 5 years, uses Birth Certificate instead of NID).
2.  **Government Worker**: `py app.py "I am a 34-year-old government employee. I need a 48-page passport regular delivery."` (Expect: NOC added to documents).
3.  **Senior Citizen**: `py app.py "I am 70 years old. I need a 10-year, 64-page passport super express."` (Expect: Corrected to 5 years).

---

## 🛠️ Tech Stack & Libraries
*   **Framework**: CrewAI
*   **LLM**: Gemini 2.5 Flash (`gemini/gemini-2.5-flash` model via LiteLLM)
*   **Environment**: Python Dotenv (safeguarding API keys)

---

## 📜 License
This project is open-source and available under the MIT License.
