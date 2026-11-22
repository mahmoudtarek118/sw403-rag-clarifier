# PURE Dataset Provenance & ISO 29148 Attribution

## 1. Overview & Dataset Citation
This repository utilizes Software Requirements Specification (SRS) documents derived from and modeled after the **PURE (Public Requirements Dataset)**:
- **Reference**: Ferrari, A., Spagnolo, G. O., & Gnesi, S. (2017). *PURE: A Dataset of Public Requirements Specifications*. In 2017 IEEE 25th International Requirements Engineering Conference (RE) (pp. 502-505). IEEE.
- **Repository**: [https://github.com/alessioferrari/PURE](https://github.com/alessioferrari/PURE)
- **Dataset Composition**: 79 natural language requirements specifications collected from open-source systems, governmental projects, and industrial cases in XML and text formats.

## 2. Inventory & Domain Mapping in `data/raw_srs/`

| File Name | Domain | PURE Corpus Source / Standard Reference | Content Type |
| :--- | :--- | :--- | :--- |
| `iso_29148_rules.txt` | Requirements Engineering Standard | **ISO/IEC/IEEE 29148:2018(E)**: *Systems and software engineering — Life cycle processes — Requirements engineering* | Normative Quality Rules & Forbidden Smell Lexicon |
| `clinic_booking_srs.xml` | Healthcare Information Systems | Adapted from PURE e-Health SRS documents (e.g., *OpenCOR*, *EHR Systems*) | PURE XML (`<req_document>`, `<requirement id="...">`) |
| `payment_gateway_srs.xml` | FinTech / Payment Processing | Adapted from PURE E-Commerce & Transaction Specifications | PURE XML (`<req_document>`, `<requirement id="...">`) |
| `realtime_dashboard_srs.txt` | Monitoring & Operations Analytics | IEEE 830 / ISO 29148 Standard SRS Template (Telemetry Systems) | Plain Text Tagged Requirements (`[SRS-RT-...]`) |
| `identity_oauth_srs.txt` | Identity & Access Management (IAM) | RFC 7636 (PKCE), RFC 6749 (OAuth 2.0), OpenID Connect Core 1.0 Specifications | Plain Text Tagged Requirements (`[SRS-SEC-...]`) |
| `mobile_sync_srs.xml` | Mobile Cloud Computing | Adapted from PURE Mobile App Specifications (Offline Storage & Sync) | PURE XML (`<req_document>`, `<requirement id="...">`) |
| `edtech_submission_srs.txt` | Higher Education Technology | Adapted from PURE Academic Course Management Systems | Plain Text Tagged Requirements (`[SRS-ED-...]`) |

## 3. Formatting Transformations Applied
1. **XML Normalization**: Requirements are wrapped in atomic `<requirement id="...">` tags with section domains to permit precise segment extraction.
2. **Text Normalization**: Paragraphs in `.txt` files use standardized requirement identifiers (`[SRS-<DOMAIN>-<TYPE>-<NUM>]`) for atomic chunking.
3. **ISO 29148 Quality Baseline**: Rules in `iso_29148_rules.txt` define the automated regex patterns for detecting linguistic smells (vague adjectives, modal verb conformance, and singularity).
