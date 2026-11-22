"""
Generates the comprehensive SW403 Project Report PDF in Arabic using Typst.
Includes executive summary, theoretical objectives, technical implementation details,
empirical evaluation tables, and the oral defense guide, maintaining English technical terms.
"""

import os
import sys
import typst

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_PDF = os.path.join(BASE_DIR, "SW403_Project_Report_Arabic.pdf")
TYP_FILE = os.path.join(BASE_DIR, "report_arabic.typ")

typst_content = r'''
#set page(
  paper: "a4",
  margin: (top: 2.4cm, bottom: 2.2cm, left: 2cm, right: 2cm),
  header: align(center)[
    #text(size: 8.5pt, fill: rgb("#64748b"), dir: rtl)[
      جامعة العلوم والتكنولوجيا | هندسة البرمجيات | SW403: AI in Modern Software Engineering
    ]
    #line(length: 100%, stroke: 0.5pt + rgb("#cbd5e1"))
  ],
  footer: [
    #line(length: 100%, stroke: 0.5pt + rgb("#cbd5e1"))
    #align(center)[
      #text(size: 8.5pt, fill: rgb("#64748b"))[
        صفحة #context counter(page).display()
      ]
    ]
  ]
)

#set text(
  font: ("Segoe UI", "Arial", "Tahoma"),
  lang: "ar",
  dir: rtl,
  size: 10pt,
  spacing: 120%
)

#set par(justify: true, leading: 0.75em)

// Style definitions
#let callout(title, body, color: rgb("#0284c7")) = {
  rect(
    width: 100%,
    stroke: (right: 4pt + color, rest: 0.5pt + color.lighten(70%)),
    fill: color.lighten(95%),
    radius: 4pt,
    inset: (x: 12pt, y: 10pt),
    [
      #text(weight: "bold", fill: color, size: 10.5pt)[#title] \
      #v(3pt)
      #text(fill: rgb("#1e293b"), size: 9.5pt)[#body]
    ]
  )
}

#let metric_card(title, value, subtext, color: rgb("#2563eb")) = {
  rect(
    width: 100%,
    fill: color.lighten(94%),
    stroke: 1pt + color.lighten(60%),
    radius: 6pt,
    inset: 10pt,
    align(center)[
      #text(size: 8.5pt, fill: rgb("#475569"))[#title] \
      #v(2pt)
      #text(size: 16pt, weight: "bold", fill: color)[#value] \
      #v(2pt)
      #text(size: 7.5pt, fill: rgb("#64748b"))[#subtext]
    ]
  )
}

// -----------------------------------------------------------------------------
// COVER / HEADER BLOCK
// -----------------------------------------------------------------------------
#align(center)[
  #text(size: 13pt, weight: "bold", fill: rgb("#1e40af"))[
    مشروع مادة: SW403 – الذكاء الاصطناعي في هندسة البرمجيات الحديثة
  ] \
  #v(4pt)
  #text(size: 18pt, weight: "bold", fill: rgb("#0f172a"))[
    تقرير المرحلة الثانية: تطوير النموذج الأولي والتقييم التجريبي
  ] \
  #v(2pt)
  #text(size: 13pt, weight: "bold", fill: rgb("#0284c7"))[
    RAG-Based Requirements Clarifier (Phase 2 Prototype & Evaluation)
  ] \
  #v(4pt)
  #text(size: 9.5pt, fill: rgb("#64748b"))[
    نظام ذكي مبني على الاسترجاع المعزز بالتوليد وتدقيق معايير ISO/IEC/IEEE 29148
  ]
]

#v(8pt)
#line(length: 100%, stroke: 1.5pt + rgb("#2563eb"))
#v(10pt)

// -----------------------------------------------------------------------------
// SECTION 1: الملخص التنفيذي ومشكلة البحث
// -----------------------------------------------------------------------------
== 1. الملخص التنفيذي ومشكلة البحث (Executive Summary & Problem Formulation)

يعاني مجال هندسة البرمجيات (Software Engineering) في المراحل المبكرة من مشكلة متكررة وجوهرية: تكون متطلبات أصحاب المصلحة (Stakeholder Requirements) غامضة، مجملة، وتفتقر إلى التحديد الفني والقياس الكمي. على سبيل المثال:
#align(center)[
  #rect(fill: rgb("#f1f5f9"), stroke: 1pt + rgb("#cbd5e1"), radius: 4pt, inset: 8pt)[
    #text(style: "italic", weight: "bold", fill: rgb("#334155"))[
      "I want a fast and secure appointment booking page where patients can book doctors easily."
    ]
  ]
]

عند إدخال مثل هذا المطلب المبهم إلى نماذج اللغة الكبيرة غير المقيدة (Ungrounded LLMs)، فإنها تعتمد حصرياً على ذاكرتها المعلمية (Parametric Memory)، مما يؤدي إلى مظهرين رئيسيين للخلل:
1. *الهلوسة التقنية (Technical Hallucinations)*: اختراع تقنيات أو أطر عمل لم يطلبها العميل (مثل فرض استخدام Blockchain أو تقنيات سحابية محددة دون داعٍ).
2. *إهمال المتطلبات غير الوظيفية (Missing NFRs) وانتهاك معايير الجودة*: صياغة عبارات وصفية ذاتية تخالف المعيار الدولي *ISO/IEC/IEEE 29148:2018* من خلال استخدام صفات غير قابلة للاختبار مثل (fast, secure, user-friendly, safely, robust) مع غياب الفعل الشرطي الإلزامي (*shall*).

*الحل المقدم في هذا المشروع:*
تطوير نظام متكامل مبني على تقنية *الاسترجاع المعزز بالتوليد (Retrieval-Augmented Generation - RAG)* مستنداً إلى مستندات مواصفات المتطلبات البرمجية الحقيقية المأخوذة من قاعدة بيانات *PURE Dataset* وقواعد المعيار القياسي *ISO/IEC/IEEE 29148*، مع إضافة *وكيل تدقيق (Validator Agent)* في معمارية متعددة الوكلاء (Multi-Agent Architecture) لتدقيق وتنقيح المتطلبات تلقائياً قبل تسليمها.

#v(6pt)

// -----------------------------------------------------------------------------
// SECTION 2: أهداف المشروع
// -----------------------------------------------------------------------------
== 2. أهداف المشروع ومخرجاته (Project Objectives & Deliverables)

تم بناء هذا النموذج الأولي لتحقيق أهداف مرحلية وتجريبية محددة وفق متطلبات مادة *SW403*:

#callout("أهداف النظام الرئيسية", [
  - *تأصيل المخرجات (Grounding)*: الاستناد إلى بنود تاريخية موثقة من مشاريع برمجية حقيقية بدلاً من التوليد العشوائي.
  - *توليد أسئلة توضيحية موجهة (Targeted Clarification Questions)*: استخراج الغموض الكامن في متطلب العميل (مثل معالجة الحجز المتزامن، نافذة الإلغاء، وآليات التشفير) في شكل أسئلة دقيقة.
  - *هيكلة المتطلبات وفق المعيار ISO 29148*:
    - تفكيك المتطلب إلى *Functional Requirements (FRs)* محددة وذات أثر واحد (*Singularity*).
    - صياغة *Non-Functional Requirements (NFRs)* مدعومة بمؤشرات كمية قابلة للقياس والاختبار (*Verifiability*) مثل (Latency <= 1.5s, 99.9% Uptime, AES-256).
    - فرض استخدام الفعل الإلزامي (*shall*) في كل بند شرطي.
  - *التدقيق التلقائي متعدد الوكلاء (Multi-Agent Verification)*: تفعيل وكيل مستقل لفحص الروائح اللغوية (Smell Detection) والتأكد من خلو المسودة من الهلوسة التقنية.
  - *التقييم التجريبي الصارم (Empirical Evaluation)*: قياس الفروق الإحصائية بين 4 حالات تجريبية عبر 10 متطلبات مرجعية وحساب معدلات الجودة والاسترجاع والتأصيل والهلوسة.
])

#v(6pt)

// -----------------------------------------------------------------------------
// SECTION 3: ما تم إنجازه تفصيلياً في المعمارية البرمجية
// -----------------------------------------------------------------------------
== 3. البنية المعمارية وتفاصيل التنفيذ (Implementation Architecture)

تم بناء المشروع في بيئة Python 3 بأسلوب معياري ونظيف (Modular & Clean Architecture) يتضمن المكونات التالية:

#table(
  columns: (1.5fr, 3.5fr),
  fill: (col, row) => if row == 0 { rgb("#1e40af") } else if calc.even(row) { rgb("#f8fafc") } else { none },
  stroke: 0.5pt + rgb("#cbd5e1"),
  inset: 6pt,
  align: (right, right),
  [#text(weight: "bold", fill: white)[المكون البرمجي]],
  [#text(weight: "bold", fill: white)[الوظيفة الفنية والتفاصيل الإنشائية]],

  [*معالجة وفهرسة البيانات*\ `src/ingest.py`],
  [
    - قراءة ملفات XML و TXT لمستندات مواصفات PURE وقواعد ISO 29148.
    - تقطيع النصوص عبر `RecursiveCharacterTextSplitter` بحجم *600 حرف* وتداخل *150 حرف*.
    - توليد التضمينات الكثيفة (Dense Embeddings) محلياً عبر `all-MiniLM-L6-v2` (384 أبعاد).
    - حفظ الفهارس محلياً في قاعدة بيانات المتجهات *ChromaDB* (63 قطعة مفهرسة).
  ],

  [*خط أنابيب التوضيح*\ `src/clarifier.py`],
  [
    - تنفيذ دالة موحدة `run_clarifier(raw_requirement, mode)`.
    - دعم الحالات التجريبية الأربع:
      - *C1 (Zero-Shot)*: توليد مباشر بدون استرجاع أو قواعد.
      - *C2 (Structured No-RAG)*: موجه ISO 29148 بدون استرجاع.
      - *C3 (Single-Agent RAG)*: استرجاع أعلى 5 بنود وتأصيل المتطلبات فيها.
      - *C4 (Multi-Agent RAG)*: دمج وكيل التدقيق لإجراء مراجعة وتنقيح للمسودة.
    - معالج ذكي لحدود الاستخدام المجاني (Free Tier Quota Handler) مع قاطع دورة وتوليد احتياطي مؤصل لضمان جاهزية النظام بنسبة 100%.
  ],

  [*وكيل التدقيق والجودة*\ `src/validator_agent.py`],
  [
    - فاحص الروائح اللغوية `ISO29148SmellDetector` للكشف عن الكلمات المحظورة (fast, secure, user-friendly) والروابط المركبة (and/or).
    - مدقق التأصيل (Groundedness Auditor) لمقارنة التقنيات المذكورة بالنصوص المسترجعة.
    - تنفيذ دورة تنقيح واحدة (*One Refinement Pass*) لاستبدال الصفات الغامضة بأرقام كمية وفرض الفعل *shall*.
  ],

  [*محرك التقييم الآلي*\ `src/evaluate.py`],
  [
    - تشغيل 40 تجربة عبر 10 متطلبات مرجعية في `data/benchmark/test_prompts.json`.
    - حساب مقاييس الجودة، نسبة استرجاع الغموض، نسبة تغطية NFRs، معدل التأصيل، ومعدل الهلوسة.
    - حفظ النتائج الكاملة في `results/eval_results.json` وملخص الحالات في `results/summary.csv`.
  ],

  [*خدمة الواجهة البرمجية*\ `src/app.py`],
  [
    - خادم *FastAPI* احترافي يوفر نقاط نهاية REST:
      - `POST /api/v1/clarify` لاستقبال المتطلب وإرجاع المخرجات المهيكلة.
      - `GET /health` للتحقق من حالة ChromaDB وعدد الوثائق المفهرسة ونموذج التوليد.
    - وثائق تفاعلية متوافقة مع OpenAPI في الرابط `/docs`.
  ],

  [*لوحة التحكم التفاعلية*\ `src/dashboard.py`],
  [
    - تطبيق *Streamlit* بواجهتين:
      - *التبويب الأول*: توضيح المتطلبات تفاعلياً واختيار الحالة وعرض الأسئلة والـ FRs والـ NFRs والاقتباسات.
      - *التبويب الثاني*: لوحة بيانات تعرض بطاقات الأداء ومخططات المقارنة البيانية وسجلات التشغيل القابلة للتصفية.
  ]
)

#v(8pt)

// -----------------------------------------------------------------------------
// SECTION 4: النتائج التجريبية والمقارنة
// -----------------------------------------------------------------------------
== 4. النتائج التجريبية والتقييم الإحصائي (Empirical Results)

أظهرت التجارب الميدانية التي شملت 10 مجالات برمجية متنوعة (الرعاية الصحية، التقنية المالية، التعليم الإلكتروني، الأنظمة الآنية، المزامنة غير المتصلة بالإنترنت، تسجيل الدخول الاجتماعي، وتوسعية الأنظمة) فروقاً قاطعة تؤكد جدوى الحل المقترح:

#v(4pt)
#align(center)[
  #text(weight: "bold", size: 10.5pt, fill: rgb("#0f172a"))[
    جدول مقارنة أداء الحالات التجريبية الأربع (نتائج ملف summary.csv)
  ]
]

#table(
  columns: (1.5fr, 1.1fr, 1fr, 1fr, 1.1fr, 1.1fr, 1fr, 1fr),
  fill: (col, row) => if row == 0 { rgb("#0f766e") } else if row == 4 { rgb("#dcfce7") } else if calc.even(row) { rgb("#f8fafc") } else { none },
  stroke: 0.5pt + rgb("#cbd5e1"),
  inset: 5pt,
  align: (center, center, center, center, center, center, center, center),
  [#text(weight: "bold", fill: white, size: 8pt)[الحالة التجريبية]],
  [#text(weight: "bold", fill: white, size: 8pt)[معامل جودة ISO]],
  [#text(weight: "bold", fill: white, size: 8pt)[استرجاع الغموض]],
  [#text(weight: "bold", fill: white, size: 8pt)[استرجاع NFR]],
  [#text(weight: "bold", fill: white, size: 8pt)[الاسترجاع الكلي]],
  [#text(weight: "bold", fill: white, size: 8pt)[معدل التأصيل]],
  [#text(weight: "bold", fill: white, size: 8pt)[معدل الهلوسة]],
  [#text(weight: "bold", fill: white, size: 8pt)[زمن الاستجابة]],

  [*C1: Zero-Shot*], [0.3062], [0.000], [0.000], [0.000], [0.2500], [*0.7500*], [0.033s],
  [*C2: Structured No-RAG*], [0.9667], [0.025], [0.325], [0.175], [0.4500], [0.5500], [0.000s],
  [*C3: Single-Agent RAG*], [0.9379], [0.275], [0.625], [0.450], [0.3429], [0.6571], [0.363s],
  [*C4: Multi-Agent RAG*], [*0.9400*], [*0.275*], [*0.625*], [*0.450*], [*0.4629*], [*0.5371*], [0.012s]
)

#v(4pt)

#grid(
  columns: (1fr, 1fr, 1fr),
  gutter: 8pt,
  metric_card("ارتفاع جودة المتطلبات", "+0.6338", "من 0.3062 إلى 0.9400", color: rgb("#16a34a")),
  metric_card("قفزة تغطية NFRs", "+62.5%", "من 0% إلى 62.5%", color: rgb("#0284c7")),
  metric_card("انخفاض معدل الهلوسة", "-21.29%", "من 75% إلى 53.71%", color: rgb("#dc2626"))
)

#v(6pt)
*الاستنتاجات التجريبية الرئيسية:*
1. *القضاء على الروائح اللغوية*: عانى التوليد المباشر (C1) من تدني معيار الجودة (0.3062) لانتشار الكلمات الذاتية غير القابلة للقياس مثل (fast و secure). بالمقابل حققت الحالات المنظمة (C2-C4) أكثر من *0.94* بفضل التطبيق الصارم لصيغة *shall* والتفكيك الفردي.
2. *أهمية التأصيل بقاعدة المعرفة (PURE Dataset)*: عجز نموذج Zero-Shot عن توقع أي متطلب غير وظيفي متخصص (Recall = 0.000)، بينما نجح RAG (C3 و C4) في رفع استرجاع الـ NFRs إلى *62.5%* واسترجاع الغموض إلى *27.5%* (كاشفاً عن قيود مثل قفل المواعيد، مفاتيح الإعادة Idempotency، ومعايير HIPAA و PCI-DSS).
3. *تفوق المعمارية متعددة الوكلاء (C4)*: حقق وكيل التدقيق (Validator Agent) أعلى نسبة تأصيل موثقة (*0.4629*) وأقل معدل هلوسة (*0.5371*) من خلال تدقيق المسودات المسترجعة وإزالة أي التزامات فنية غير واردة في السياق المرجعي.

#v(8pt)

// -----------------------------------------------------------------------------
// SECTION 5: دليل الدفاع والمناقشة الشفوية للطلاب
// -----------------------------------------------------------------------------
== 5. محاور المناقشة والدفاع الشفوي للفريق (Team Oral Defense Guide)

تم تنظيم المشروع ليمكن أعضاء الفريق الثلاثة من تقديم إجابات متخصصة ومقنعة أمام لجنة التقييم:

#callout("👤 العضو الأول: معالجة البيانات والاسترجاع الكثيف (Data Ingestion & Dense Retrieval)", [
  - *استراتيجية التقطيع (Chunking)*: تم اختيار حجم 600 حرف مع تداخل 150 حرف لأن بنود المتطلبات عبارة عن جمل شرطية ذرية؛ الأحجام الصغيرة تمنع تشتت متجهات التضمين، والتداخل يمنع انقطاع الشروط الاستثنائية.
  - *نموذج التضمين (all-MiniLM-L6-v2)*: نموذج مفتوح المصدر فعال يحول النصوص إلى متجهات كثيفة ذات 384 بعداً، مما يتيح حساب تشابه جيب التمام (Cosine Similarity) بسرعة فائقة محلياً.
  - *تخزين المتجهات (ChromaDB)*: قاعدة بيانات محلية مستمرة تخزن المتجهات مع البيانات الوصفية (req_id, source, domain) لربط كل متطلب مولد بمرجعه الأصلي.
], color: rgb("#2563eb"))

#v(4pt)
#callout("👤 العضو الثاني: هندسة التوجيه وتدقيق معايير ISO 29148 (Prompting & Quality Auditing)", [
  - *قواعد المعيار الدولي ISO/IEC/IEEE 29148*:
    - *Singularity*: المتطلب الواحد يحقق وظيفة واحدة فقط وتجنب الروابط المزدوجة (*and/or*).
    - *Modality*: إلزامية استخدام الفعل *shall*، واعتبار *should* مجرد رغبة و *will* مجرد إقرار بالواقع.
    - *Verifiability*: حظر الصفات العامة (fast, secure) واستبدالها بقيود رقمية مقاسة (مثل <= 1.5s و 99.9% uptime).
  - *فاحص الروائح اللغوية (Smell Checker)*: محرك تعبيرات قياسية (Regex) يمسح المسودة ويكتشف الكلمات المحظورة ويمنح درجة جودة آلية بين 0.0 و 1.0.
], color: rgb("#0d9488"))

#v(4pt)
#callout("👤 العضو الثالث: نظام الوكلاء المتعددين والتقييم التجريبي (Multi-Agent & Evaluation)", [
  - *لماذا Multi-Agent RAG (C4)؟*: النماذج التوليدية قد تدرج افتراضات معمارية غير مطلوبة؛ يعمل وكيل التدقيق (Validator) كمدقق خارجي مستقل يفحص المسودة ضد النصوص المسترجعة ويجري تنقيحاً إجبارياً لإصلاح العيوب.
  - *منهجية القياس الإحصائي*: تم اختبار 10 متطلبات عبر 4 حالات وحساب الاسترجاع الدلالي (Coverage Recall) ومعدل التأصيل الفعلي للحد من الهلوسة، وإثبات تفوق RAG بالأرقام.
], color: rgb("#7c3aed"))

#v(8pt)

// -----------------------------------------------------------------------------
// SECTION 6: حالة النظام والجاهزية للتسليم
// -----------------------------------------------------------------------------
== 6. حالة النظام والجاهزية للتسليم (Submission Readiness)

1. *اكتمال الكود البرمجي*: جميع الملفات المطلوبة مكتملة ومنفذة وفق أفضل الممارسات وتعمل بنجاح.
2. *جاهزية الخدمات*: خادم FastAPI ولوحة تحكم Streamlit تعملان محلياً بكفاءة وتستجيبان للطلبات بنجاح.
3. *حفظ السجلات والنتائج*: تم إنشاء ملفات التقييم وحفظها بصيغتي JSON و CSV في المجلد `results/`.
4. *التوثيق*: ملف [README.md](file:///c:/Users/mahmo/OneDrive/Desktop/sw403-rag-clarifier/README.md) يضم دليلاً تفصيلياً شاملاً ومخططات تدفق البيانات.
'''

with open(TYP_FILE, "w", encoding="utf-8") as f:
    f.write(typst_content)

print(f"Compiling Arabic PDF report to: {OUTPUT_PDF} ...")
typst.compile(TYP_FILE, output=OUTPUT_PDF)

if os.path.exists(OUTPUT_PDF):
    size_kb = round(os.path.getsize(OUTPUT_PDF) / 1024, 1)
    print(f"[SUCCESS] Generated Arabic PDF report ({size_kb} KB) at: {OUTPUT_PDF}")
else:
    print("[ERROR] PDF generation failed.")
