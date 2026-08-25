# Datastraw AI-Powered CX Reply Assistant & System Design

This repository contains the complete submission for the Tech Lead (Technology, Product & AI) position at **Datastraw Technologies**.

It comprises:
1. **Part 1 (Build)**: A working Next.js Web Application that serves as a premium CX Reply Assistant for agent workflows with real-time audit logging and deterministic AI guardrails.
2. **Part 2 (System Design)**: A system architecture document and diagram designed for scale (500 brands, 5,000 agents).
3. **Part 3 & 4 (Problem Solving & Leadership)**: Written responses to the cost-spiking scenario and leadership questions.

---

## 🚀 Live Demo & Deliverables

- **Live Web Application**: The project is styled as a premium Next.js workspace and compiles successfully.
- **Architecture Diagram**: [Datastraw_Architecture_Diagram.jpg](file:///c:/Users/admin/Desktop/Bizz/datastraw/Datastraw_Architecture_Diagram.jpg)
- **Written Responses Word Document**: [Datastraw_Assessment_Responses.docx](file:///c:/Users/admin/Desktop/Bizz/datastraw/Datastraw_Assessment_Responses.docx) (Includes System Design Document, Cost Optimization, and Leadership answers).

---

## 🛠️ Tech Stack & Key Choices

- **Frontend**: React, TypeScript, and **Vanilla CSS** for the high-aesthetic dark theme UI (implements card glassmorphism and real-time transitions).
- **Backend**: Next.js Serverless Route Handlers (`/api/kb`, `/api/generate-reply`, and `/api/log-action`).
- **Database/Logging**: Flat-file JSON Database (`src/data/logs.json`).
  - *Engineering Decision*: Used a file-based storage layer to avoid native C++ binary complications (`sqlite3` / `better-sqlite3` build issues) during Windows local setup. It works out-of-the-box on any OS without extra dependencies, while exposing standard database helper functions (`readLogs`, `addLog`, `updateLog`).
- **Icons**: Lucide React.
- **LLM Integration**: Direct API interaction with Google Gemini (`gemini-1.5-flash`).
  - *Fallback Engine*: Includes an intelligent, rules-based heuristic AI engine to generate realistic outputs immediately even if no API key is configured.

---

## 📦 Folder Structure

```
datastraw/
├── Datastraw_Assessment_Responses.docx (System Design, Cost & Leadership Docs)
├── Datastraw_Architecture_Diagram.jpg  (Scale Visual Architecture Map)
├── README.md
├── package.json
├── next.config.ts
├── tsconfig.json
├── src/
│   ├── app/
│   │   ├── api/
│   │   │   ├── kb/
│   │   │   │   └── route.ts             (Knowledge Base Queries & RAG search)
│   │   │   ├── generate-reply/
│   │   │   │   └── route.ts             (AI Generation & Date Guardrails)
│   │   │   └── log-action/
│   │   │       └── route.ts             (Auditing & DB Transaction Logs)
│   │   ├── globals.css                  (Custom Vanilla CSS Theme)
│   │   ├── layout.tsx
│   │   └── page.tsx                     (Main Agent Workspace View)
│   ├── lib/
│   │   ├── db.ts                        (Local Database Client Utilities)
│   │   └── kb.ts                        (Brand Policy Documents & Search helper)
│   └── data/
│       └── logs.json                    (SQLite/Flat-file DB Database Store)
```

---

## ⚡ Setup & Installation

### Prerequisites
- **Node.js**: `v18.x` or higher (`v24.x` recommended)
- **npm**: `v9.x` or higher

### Step 1: Install Dependencies
Clone the repository and run:
```bash
npm install
```

### Step 2: Set Environment Variables (Optional)
Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
```
*Note: If no API key is provided, the application will automatically fall back to its internal heuristic rule-engine, which outputs correct text matching the selected scenarios.*

### Step 3: Run the Development Server
```bash
npm run dev
```
Open **[http://localhost:3000](http://localhost:3000)** in your browser.

### Step 4: Build for Production
To verify typescript compilation and build outputs:
```bash
npm run build
```

---

## 🛡️ AI Guardrails & RAG Implementation

The application contains **six built-in interactive scenarios** spanning 3 mock brands (**Glow Organics**, **HydroFlask India**, and **PureBrew Coffee**).

For each brand, we demonstrate:
1. **Happy Path (Within Policy)**: E.g., HydroFlask damaged cap reported within 7 days. The system retrieves the refund policy and generates a friendly message offering a free replacement without requiring a return.
2. **Policy Violation (Guardrail Triggered)**: E.g., HydroFlask damaged cap reported after 36 days.
   - **Deterministic Pre-checks**: The backend calculates `days_since_delivery = today - delivery_date`.
   - **Guardrail Block**: Since `36 days > 7 days limit`, the backend injects a strict instruction instructing the model to politely refuse the replacement, state the policy limit, and offer escalation rather than promising a refund.
   - **Visual Alerts**: The agent is shown an active **Guardrail Alert Box** highlighting the violation details.

---

## 📊 Database Schema (Logs)

Each conversation interaction, agent edit, and final approval is logged in the `src/data/logs.json` database.

**Log Entry Schema:**
```typescript
interface LogEntry {
  id: string;                 // Unique log transaction ID (log_timestamp_random)
  timestamp: string;          // ISO string timestamp
  brand: string;              // Name of the brand
  customerName: string;       // Name of the customer
  customerMessage: string;    // Raw customer inquiry message
  retrievedContext: string;   // Exact policy strings injected into LLM prompt
  aiResponse: string;         // Initial AI generated reply
  agentEditedResponse?: string; // Edited reply (if the agent modified it)
  finalResponse?: string;     // Final reply approved by agent
  status: 'pending' | 'edited' | 'approved'; // Workflow status
}
```
*You can view these entries directly on the right-hand panel (Database Logs) in the UI, updated in real time.*
