# Dataset Provenance & Attribution Statement

## 1. Explicit Academic Provenance Disclaimer
The Software Requirements Specification (SRS) documents located in `data/raw_srs/` are **curated synthetic benchmark fixtures authored by the SW403 project team**. 
- **Methodological Inspiration**: The document structures, XML tag conventions, and domain requirement granularities are inspired by and modeled after the **PURE (Public Requirements Dataset)** taxonomy:
  - *Reference*: Ferrari, A., Spagnolo, G. O., & Gnesi, S. (2017). *PURE: A Dataset of Public Requirements Specifications*. In 2017 IEEE 25th International Requirements Engineering Conference (RE) (pp. 502-505). IEEE.
  - *Repository*: [https://github.com/alessioferrari/PURE](https://github.com/alessioferrari/PURE)
- **Primary vs Synthetic Data Clarification**: These files are **NOT direct, verbatim raw extracts** downloaded unmodified from the PURE repository. Rather, they are controlled, domain-specific benchmark specifications engineered specifically to:
  1. Emulate realistic, high-fidelity industry requirements across 6 critical software domains.
  2. Provide a ground-truth baseline for testing retrieval-augmented generation (RAG) and ChromaDB vector indexing.
  3. Validate automated ISO/IEC/IEEE 29148:2018 linguistic requirement smell detection and multi-agent auditing.

---

## 2. Inventory & Domain Specifications in `data/raw_srs/`

| File Name | Domain | Structural Blueprint / Standard Reference | Dataset Construction Details |
| :--- | :--- | :--- | :--- |
| `iso_29148_rules.txt` | Requirements Engineering Standard | **ISO/IEC/IEEE 29148:2018(E)**: *Systems and software engineering — Life cycle processes — Requirements engineering* | Curated normative quality rules, forbidden linguistic smell lexicons (vague adverbs, subjective adjectives, weak modals, compound conjunctions). |
| `clinic_booking_srs.xml` | Healthcare Information Systems | Modeled after PURE e-Health XML schemas and HIPAA 45 CFR Part 164 standards | Synthetic fixture defining appointment slot locking, double-booking race condition resolution, and EHR access control in PURE XML format (`<req_document>`, `<requirement id="...">`). |
| `payment_gateway_srs.xml` | FinTech & Payment Processing | Modeled after PURE financial transaction specifications and PCI-DSS Level 1 rules | Synthetic fixture defining cryptographic idempotency keys (UUIDv4), exponential backoff retries on gateway timeout, and immutable audit logs in PURE XML format. |
| `realtime_dashboard_srs.txt` | Telemetry & Operations Monitoring | Modeled after IEEE 830 telemetry systems and RFC 6455 (WebSocket) | Synthetic fixture defining bidirectional streaming metrics, p95 latency targets (< 800ms), and Role-Based Access Control in tagged text format (`[SRS-RT-...]`). |
| `identity_oauth_srs.txt` | Identity & Access Management (IAM) | Modeled after RFC 7636 (PKCE), RFC 6749 (OAuth 2.0), and OpenID Connect Core 1.0 | Synthetic fixture defining authorization code flow with PKCE, JWT token rotation, and refresh token quotas in tagged text format (`[SRS-SEC-...]`). |
| `mobile_sync_srs.xml` | Mobile Cloud Computing | Modeled after PURE offline storage and mobile synchronization patterns | Synthetic fixture defining offline SQLite encryption (SQLCipher), vector clock conflict resolution, and battery-aware background sync in PURE XML format. |
| `edtech_submission_srs.txt` | Academic Technology | Modeled after PURE academic learning management systems (LMS) | Synthetic fixture defining chunked assignment uploads (500MB), asynchronous SHA-256 integrity verification, and grading notifications in tagged text format (`[SRS-ED-...]`). |

---

## 3. Formatting & Extraction Conventions
1. **XML Standardization**: Requirements are wrapped in atomic `<requirement id="...">` tags with section domains to permit precise chunk extraction by `src/ingest.py`.
2. **Plain-Text Tagging**: Requirements in `.txt` files use standardized requirement identifiers (`[SRS-<DOMAIN>-<TYPE>-<NUM>]`) for atomic segmentation.
3. **Reproducibility**: By checking these controlled specifications into version control alongside their embedding vectors (`chroma_db/`), all experimental conditions (C1 through C4) can be reproduced identically without external proprietary data dependencies.
