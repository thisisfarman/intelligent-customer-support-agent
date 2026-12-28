# Intelligent Customer Support Agent 🤖

An AI-powered customer support system built using **Agentic AI, Model Context Protocol (MCP), and LangGraph**.

The system helps customer support teams retrieve customer information, inspect order history, check company refund policies, draft email responses, and send emails only after human approval.

## 🚀 Features

- **Customer Information Retrieval:** Fetch customer details using Supabase.
- **Order Management:** Retrieve customer order history and delivery information.
- **Refund Policy Checking:** Access company refund policies through an MCP server.
- **AI-Powered Email Drafting:** Generate customer-specific email responses using Groq.
- **Human-in-the-Loop Approval:** Review and approve or reject email drafts before sending.
- **Email Integration:** Send approved emails through Gmail SMTP.
- **Multiple MCP Servers:** Separate customer, policy, and email capabilities into independent MCP servers.
- **Agentic Workflow:** Coordinate tools and multi-step decisions using LangGraph.

## 🏗️ Architecture

```text
                Customer / Admin
                       |
                       v
              Customer Support App
                       |
                       v
                LangGraph Agent
                       |
                       v
                 Groq LLM
                       |
                       v
              MCP Adapter / Client
                       |
          +------------+------------+
          |            |            |
          v            v            v
      Customer       Policy       Email
      MCP Server    MCP Server   MCP Server
          |            |            |
          v            v            v
       Supabase    Refund Docs   Gmail SMTP
                       |
                       v
              Human Approval
                       |
                Approve / Reject
                       |
                       v
                 Send Email
```

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| LangGraph | Agent orchestration |
| MCP | Standardized tool integration |
| LangChain MCPAdapter | Connecting multiple MCP servers |
| Groq | LLM inference |
| Supabase | PostgreSQL database |
| Gmail SMTP | Email delivery |
| Streamlit | User interface |

## 📂 Project Structure

```text
Customer_support_AI_Agent/
│
├── src/
│   ├── MCP/
│   │   ├── customer_service_mcp.py
│   │   ├── policy_mcp.py
│   │   └── email_mcp.py
│   │
│   ├── agents/
│   │   └── support_agent.py
│   │
│   └── database/
│       └── config.py
│
├── documents/
│   └── refund_policy.md
│
├── tests/
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

*The structure above is illustrative; adjust it to match the actual files in the repository.*

## ⚙️ Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/thisisfarman/intelligent-customer-support-agent.git
cd intelligent-customer-support-agent
```

### 2. Create a virtual environment

```powershell
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GROQ_API_KEY=your_groq_api_key

SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key

SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_EMAIL=your_email
SMTP_APP_PASSWORD=your_gmail_app_password
```

Use your own credentials. Never commit `.env` or expose API keys and passwords.

### 5. Run the application

```bash
streamlit run app.py
```

## 🔄 Example Workflow

A customer support administrator can ask:

> Find Rahul's recent orders, check the refund policy, and prepare an email explaining his refund eligibility.

The agent:

1. Retrieves Rahul's customer information.
2. Fetches his order history.
3. Checks the refund conditions using the policy MCP server.
4. Evaluates the available order and delivery information.
5. Generates an appropriate email draft.
6. Pauses for human approval.
7. Sends the email only after approval.

**Important:** Meeting the refund time-window condition does not automatically guarantee a refund. Product condition and other policy requirements still need verification.

## 🔐 Security Considerations

- Keep API keys and credentials in environment variables.
- Do not expose privileged Supabase credentials in the frontend.
- Validate customer and order information before taking actions.
- Require human approval before sending emails.
- Authenticate and authorize administrators.
- Keep sensitive operations restricted to trusted backend code.

## 🎯 Project Goals

This project demonstrates practical implementation of:

- Model Context Protocol (MCP)
- Multi-server MCP integration
- Agentic AI workflows
- LangGraph tool orchestration
- Human-in-the-Loop systems
- LLM-powered business automation
- Database and email integrations

## 👨‍💻 Author

**Mohammed Farman Ibrahim**

- GitHub: [@thisisfarman](https://github.com/thisisfarman)

---

⭐ If you find this project interesting, consider giving it a star!
