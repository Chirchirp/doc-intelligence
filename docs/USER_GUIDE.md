# User Guide — Document Intelligence Platform
## Version 0.1.0 | Phase 1 MVP

---

## Welcome

Document Intelligence is your AI-powered research assistant. Upload your company documents — proposals, contracts, policies, reports — and ask questions in plain English. The platform returns precise, cited answers drawn exclusively from your documents.

This guide covers everything you need to get started.

---

## Getting Started

### Creating Your Account

1. Open http://localhost:3000 (or your company's URL)
2. Click **"Create one"** on the login screen
3. Enter your full name, work email, and a strong password
4. Click **Create account** — you will be logged in automatically

**Password requirements:**
- At least 8 characters
- One uppercase letter
- One number

---

## The Dashboard

After logging in, you land on the Dashboard. It shows:

- **Documents Ready** — how many documents are indexed and searchable
- **Processing** — documents currently being ingested
- **Queries Today** — how many questions you've asked
- **Avg Response** — average answer time

**Quick Actions** let you go directly to Upload Documents or Ask AI.

**Recent Documents** shows your last few uploads with processing status.

---

## Uploading Documents

### How to Upload

1. Click **Documents** in the left sidebar
2. Select the **Module** that matches your document type:
   - **Bid & Tender** — RFPs, proposals, tender documents
   - **Contract** — agreements, NDAs, service contracts
   - **Policy** — HR policies, compliance documents, regulations
   - **Research** — reports, analyses, due diligence packs
   - **Knowledge Base** — SOPs, project notes, lessons learned
   - **Executive** — board packs, briefings, performance reports
   - **General** — anything else
3. Drag and drop your files, or click to browse
4. Watch the progress bar as files upload

### Document Status

| Status | Meaning |
|---|---|
| **Pending** | Queued for processing |
| **Processing** | Being parsed, chunked, and indexed |
| **Ready** | Fully indexed — available for querying |
| **Failed** | Processing error — check filename/format |

Processing takes 30 seconds to 2 minutes depending on document size.

### Supported Formats

| Format | Extension | Notes |
|---|---|---|
| PDF | .pdf | Text and scanned (OCR) supported |
| Word Document | .docx | All versions |
| Plain Text | .txt | UTF-8 encoding |

**Maximum file size:** 50MB per file

### Deleting Documents

Hover over a document row and click the **trash icon** (appears on hover). Confirm deletion. This permanently removes the file and all its indexed content.

---

## Asking Questions (Ask AI)

### How to Ask

1. Click **Ask AI** in the left sidebar
2. Select which documents to search using the **Searching:** dropdown
3. Type your question and press **Enter** (or Shift+Enter for a new line)
4. Wait 3–10 seconds for the AI to retrieve and synthesise an answer

### Writing Good Questions

**Be specific:**
> ✅ "What are the mandatory insurance requirements in the RFP?"  
> ❌ "Tell me about insurance"

**Ask for summaries:**
> "Summarise the key deliverables and their deadlines from this contract"

**Ask for drafts:**
> "Draft an executive summary paragraph based on our capabilities"

**Ask for risk analysis:**
> "What clauses in this contract could create financial risk for us?"

**Ask comparative questions:**
> "What evaluation criteria does the bid specify, and what weight does technical score carry?"

### Module Selection

Use the module filter to focus your search:
- **All Documents** — searches everything (use when unsure)
- **Bid & Tender** — restricts to documents tagged as bids/RFPs
- Specific modules — faster and more targeted responses

### Understanding Citations

Every answer includes **Source badges** — coloured pills showing which documents were used. Click any source badge to see:
- The exact document name and page number
- The section heading (if available)
- The exact text excerpt the AI used
- A relevance score (higher = more directly relevant)

**If no sources appear:** The AI could not find relevant information in your documents. Try uploading more relevant files, or rephrase your question.

### Feedback

After each answer, click **👍** (helpful) or **👎** (not helpful). This helps improve answer quality over time.

---

## Tips for Best Results

### Upload Quality
- Upload complete documents, not partial extracts
- Text-based PDFs work better than scanned images
- Higher quality scans produce better OCR results

### Document Organisation
- Tag documents with the correct module when uploading
- Upload related documents together (e.g., all documents for a single bid)

### Question Strategy
- Ask one focused question at a time
- Follow up with more specific questions based on initial answers
- If an answer is incomplete, try rephrasing with more context

### When Answers Are Incomplete
- The AI only knows what's in your uploaded documents
- Add more relevant documents if knowledge gaps exist
- Check that relevant documents have "ready" status

---

## Security & Privacy

- Your documents are **only accessible to you** — no other users can see your files or query your knowledge base
- Answers are generated from YOUR documents only — the AI has no access to internet or external sources
- All data is stored securely with encryption at rest
- Session tokens expire after 30 minutes of inactivity (you will be prompted to log in again)
- You can permanently delete any document at any time — deletion removes the file, all indexed content, and all metadata

---

## Troubleshooting

**"I could not find relevant information"**
- Check that relevant documents are uploaded and show "ready" status
- Try using "All Documents" instead of a specific module
- Rephrase the question with different keywords

**Documents stuck in "processing"**
- Refresh the page after 2–3 minutes
- Very large files (40–50MB) can take up to 5 minutes
- If still processing after 10 minutes, contact your system administrator

**Login not working**
- Check that Caps Lock is off
- Use the exact email address you registered with
- Contact your administrator to verify your account is active

**Slow responses**
- Answer generation typically takes 3–10 seconds
- Complex questions requiring synthesis across many documents may take up to 20 seconds
- This is normal — the AI is reading your documents carefully

---

## Keyboard Shortcuts

| Key | Action |
|---|---|
| Enter | Send question |
| Shift + Enter | New line in question |
| Esc | Close citation drawer |

---

*Document Intelligence RAG Platform · User Guide · Phase 1 · Confidential*
