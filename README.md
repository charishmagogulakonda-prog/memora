
# Memora – Intelligent Customer Support AI Agent

Memora is an AI-powered customer support assistant designed to make support conversations more continuous, contextual, and personalized. Instead of treating every customer message as an isolated request, Memora aims to retain useful customer context and use previous interactions to provide more relevant support.

> **Hackathon:** HackwithHyderabad 4.0 – AI Agents That Learn Using Hindsight  
> **Project Status:** Development in Progress

## 📌 Table of Contents

- [The Problem](#the-problem)
- [Our Solution](#our-solution)
- [How Memora Works](#how-memora-works)
- [Hindsight Memory](#hindsight-memory-and-learning)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Environment Variables](#environment-variables)
- [Implementation Status](#current-implementation-status)
- [Demo Scenario](#demo-scenario)
- [Hackathon Alignment](#hackathon-alignment)
- [Future Enhancements](#future-enhancements)
- [Security](#security-notes)

## 1. The Problem

Traditional customer support chatbots often behave as if every conversation is new. Customers may have to repeat information about earlier issues, previous troubleshooting steps, preferences, and unresolved requests.

This creates a frustrating support experience and makes it difficult for support teams to provide consistent assistance.

A useful customer support agent should be able to:

- Understand the customer's current question.
- Remember relevant information from previous interactions.
- Identify known issues and previously attempted solutions.
- Avoid repeatedly asking for information already provided.
- Improve its responses as useful context accumulates.

## 2. Our Solution

**Memora** aims to provide a memory-enabled customer support experience using an AI agent.

The application combines a conversational interface, a backend API, customer and conversation data storage, and an LLM-powered response-generation layer.

Hindsight is the planned persistent-memory layer that will allow the agent to retain, recall, and reflect on information from earlier interactions.

Our goal is to move beyond a stateless chatbot toward an intelligent customer support agent that builds useful context over time.

## 3. How Memora Works

The intended workflow is:

1. **Customer Interaction:** A customer sends a question or describes an issue through the chat interface.
2. **Customer Context:** The backend identifies the customer and retrieves relevant application data.
3. **Memory Retrieval:** Once Hindsight is integrated, the agent will recall relevant facts and context from previous interactions.
4. **AI Response Generation:** The backend sends the current question and available context to the LLM to generate a relevant response.
5. **Conversation Storage:** Conversation information is stored for future reference.
6. **Memory Learning:** Hindsight will retain useful information, recall it in later conversations, and support reflection to make responses more context-aware over time.

## 4. Hindsight Memory and Learning

Hindsight is central to the HackwithHyderabad 4.0 problem statement.

It provides three important memory capabilities:

| Capability | Purpose in Memora |
|---|---|
| Retain | Store useful information from customer conversations, such as recurring issues, preferences, and previously attempted solutions. |
| Recall | Retrieve relevant information when the same customer returns with a new question. |
| Reflect | Identify useful patterns and insights from accumulated interactions to support better future responses. |

### Example Scenario

**First Interaction**

Customer: "My order has been delayed. I have already contacted support about this."

The agent handles the current issue. Relevant information from the conversation can be retained once Hindsight integration is complete.

**Later Interaction**

Customer: "Can you check the status of my order again?"

**Expected Memory-Enabled Experience:**

Memora can recall the relevant earlier conversation and respond with continuity instead of treating the customer as a completely new user.

> **Implementation Note:** Hindsight integration is not yet complete in the current project version. Retain, Recall, and Reflect describe the intended integration and should not be considered live features until implemented and tested.

## 5. Key Features

### Implemented Foundation

- React-based customer-facing interface.
- FastAPI backend foundation.
- SQLite database integration using SQLAlchemy.
- Groq API connection for AI response generation.
- Separate frontend and backend components.

### Planned Features

- Hindsight-powered persistent customer memory.
- Customer-specific memory retrieval and isolation.
- Context-aware responses using previous conversations.
- Reflection over past interactions.
- Improved customer support workflows.
- Administrative dashboard.

## 6. Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React | Customer chat interface |
| Styling | Tailwind CSS | Responsive UI |
| Frontend Tooling | Vite | Development and build tooling |
| Backend | Python, FastAPI | API and application logic |
| Database | SQLite | Application data and conversation storage |
| ORM | SQLAlchemy | Database interaction |
| LLM Integration | Groq API | AI response generation |
| Persistent Memory | Hindsight (planned) | Retain, Recall, Reflect |

## 7. System Architecture

```text
       +--------------------------+
       |     Customer / User      |
       +--------------------------+
                   |
                   v
       +--------------------------+
       |    React + Tailwind UI   |
       |       Customer Chat      |
       +--------------------------+
                   |
                   v
       +--------------------------+
       |      FastAPI Backend     |
       |                          |
       | - Request Handling       |
       | - Customer Context       |
       | - Conversation Management|
       | - AI Response Logic      |
       +--------------------------+
              |           |
              v           v
       +------------+  +----------------+
       | SQLite +   |  | Groq LLM API   |
       | SQLAlchemy |  | Response       |
       |            |  | Generation     |
       +------------+  +----------------+
              |
              v
       +--------------------------+
       | Hindsight Memory         |
       |                          |
       | Retain -> Recall ->      |
       | Reflect                  |
       +--------------------------+
```

*Note: Hindsight is a planned component and is not yet integrated into the current application.*

## 8. Project Structure

```text
memora/
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── ...
│
├── backend/
│   ├── app/
│   ├── .env.example
│   ├── requirements.txt
│   └── ...
│
├── README.md
└── .gitignore
```

This is a high-level overview. The exact files and folders may differ in the current repository.

## 9. Getting Started

### Prerequisites

Install the following:

- Python 3.10 or later
- Node.js and npm
- Git
- Groq API Key

### Step 1: Clone the Repository

```bash
git clone https://github.com/<your-username>/<your-repository-name>.git
cd memora
```

Replace the URL with your actual GitHub repository URL.

### Step 2: Set Up the Backend

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file inside the backend directory and configure the required environment variables.

Start the backend using the ASGI entry point configured in your project.

For example, if your FastAPI application is exposed as `app` in `app/main.py`:

```bash
uvicorn app.main:app --reload
```

If your project uses a different entry point, replace `app.main:app` with the correct import path.

### Step 3: Set Up the Frontend

Open a new terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite in your terminal.

## 10. Environment Variables

Create a `.env` file inside the backend directory.

Example:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b
GROQ_TIMEOUT_SECONDS=30
```

Keep your actual API key private.

Never upload your `.env` file to GitHub.

Your `backend/.env.example` should contain only blank or placeholder values.

## 11. Current Implementation Status

| Component | Status |
|---|---|
| React Frontend Foundation | Implemented |
| FastAPI Backend Foundation | Implemented |
| SQLite Integration | Implemented |
| SQLAlchemy Integration | Implemented |
| Groq API Connection | Implemented and connection-tested |
| Hindsight Integration | Pending |
| Retain–Recall–Reflect Workflow | Pending |
| Customer-Specific Persistent Memory | Pending |
| Memory-Based Response Improvement | Pending |
| Complete Support Workflow | In Progress |
| Admin Dashboard | Planned / In Progress |

This table should be updated as each feature is implemented and tested.

## 12. Demo Scenario

A useful demonstration should make the value of persistent memory visible.

1. Start a conversation with a customer about a support issue.
2. Retain relevant customer context using Hindsight after integration.
3. Begin a later conversation with the same customer.
4. Ask a follow-up question that depends on the earlier interaction.
5. Show the agent recalling the relevant context.
6. Compare the result with a response generated without the relevant memory.

This before-and-after demonstration will show how memory can make an AI support agent more useful than a stateless chatbot.

## 13. Hackathon Alignment

The HackwithHyderabad 4.0 problem statement, **"AI Agents That Learn Using Hindsight,"** emphasizes building AI applications that remember, recall, and improve over time.

Memora addresses the customer-support use case by aiming to remember:

- Customer history.
- Previously reported issues.
- Known problems.
- Previous solutions.
- Relevant conversation context.

The project aligns with the hackathon judging criteria:

| Judging Criteria | Weight | Memora's Approach |
|---|---:|---|
| Innovation | 30% | Applying persistent AI memory to customer support. |
| Hindsight Memory | 25% | Making Retain, Recall, and Reflect central to the agent workflow. |
| Technical Implementation | 20% | React, FastAPI, SQLite, Groq, and planned Hindsight integration. |
| User Experience | 15% | Conversational customer support interface. |
| Real-World Impact | 10% | Reducing repeated explanations and improving support continuity. |

The hackathon also requires participants to download and use the Band AI desktop application. This is a participant requirement, not a runtime component of Memora.

## 14. Future Enhancements

- Complete and test Hindsight integration.
- Implement Retain, Recall, and Reflect operations.
- Add reliable customer-specific memory isolation.
- Improve responses using relevant past conversations.
- Add support-ticket and issue-history workflows.
- Build an administrative dashboard.
- Add automated tests for API endpoints and memory retrieval.
- Evaluate response quality with and without memory.

## 15. Security Notes

- Store API keys in local environment files or a secure secrets manager.
- Never commit `.env` files, credentials, or access tokens.
- Keep `.env.example` free of real secrets.
- Use synthetic or anonymized customer data in public demonstrations.
- Ensure one customer's memory cannot be retrieved by another customer.

## 16. Contributing

Contributions and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Make your changes.
4. Run relevant checks and tests.
5. Submit a pull request describing your changes.

## 17. Acknowledgements

- **HackwithHyderabad 4.0** – For the hackathon problem statement.
- **Vectorize** – For Hindsight and its persistent-memory approach.
- **Groq** – For LLM API access.
- **React, FastAPI, SQLite, SQLAlchemy, and Tailwind CSS** – For the open-source technologies used in this project.

### Useful Resources

- [Hindsight Documentation](https://hindsight.vectorize.io/)
- [Hindsight GitHub Repository](https://github.com/vectorize-io/hindsight)
- [Hindsight Cloud](https://ui.hindsight.vectorize.io)
- [Groq](https://groq.com/)
- [Band AI](https://www.band.ai)
- [Vectorize Self-Driving Agents](https://github.com/vectorize-io/self-driving-agents)

---

## Memora – Support That Remembers.
