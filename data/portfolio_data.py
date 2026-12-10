from app.models import ArchiveEntry, CatalogItem, ProfileData
from data.github_repositories import GITHUB_REPOSITORY_ITEMS


PROFILE_DATA = ProfileData(
    name="Mainak Sen",
    headline=(
        "Final-year CSE (AI & ML) undergrad at SRMIST, building RAG, agentic "
        "guardrails, and applied ML systems."
    ),
    graduation_year=2027,
    email="ms3844@srmist.edu.in",
    phone="+91 7439138261",
    location="Potheri, Kattankulathur, Chennai, Tamil Nadu - 603203",
    github_url="https://github.com/Mainak156",
    linkedin_url="https://www.linkedin.com/in/techmainak001/",
    instagram_url="https://www.instagram.com/mainak_builds/",
    elevator_pitch=(
        "I'm Mainak, a final-year CSE (AI & ML) undergrad at SRMIST "
        "(9.42 CGPA). Browse my builds like products—check the architecture "
        "behind my RAG and agentic guardrail systems, ask my AI concierge "
        "anything about how I built them, or shortlist what fits your team "
        "and download a tailored brief."
    ),
    skills_grouped={
        "AI, RAG & LLM Systems": [
            "LangChain",
            "RAG Pipelines",
            "Agentic AI Guardrails",
            "Hugging Face Embeddings",
            "ChromaDB",
            "Open Knowledge Format (OKF)",
            "PyMuPDF",
            "NLTK",
            "spaCy",
            "Groq API",
        ],
        "AI / Agentic Tooling": [
            "MCP",
            "Claude Code",
            "Codex",
            "Prompt Engineering",
            "Tool Calling",
        ],
        "Machine Learning & Data": [
            "Python",
            "scikit-learn",
            "TensorFlow",
            "TF-IDF",
            "NLP",
            "Machine Learning",
            "Deep Learning",
            "IoT Data Visualization",
        ],
        "Backend, Web & Databases": [
            "FastAPI",
            "Java",
            "Spring Boot",
            "Laravel (MVC)",
            "PostgreSQL",
            "MySQL",
            "SQL",
            "Flask",
            "Streamlit",
            "Pydantic",
            "pytest",
        ],
        "Core CS & Tooling": [
            "Git",
            "GitHub",
            "VSCode",
            "Database Management Systems",
            "Computer Organization & Architecture",
            "Operating Systems",
            "Computer Networks",
        ],
    },
    languages=[
        "English (Professional Working Proficiency)",
        "Bengali (Native Proficiency)",
        "Hindi (Professional Working Proficiency)",
        "German (Fundamental Proficiency)",
    ],
    featured_items=[
        CatalogItem(
            id="proofrag",
            title="ProofRAG — Evidence-Verified Retrieval-Augmented Generation Framework",
            category="project",
            domain_tags=[
                "RAG & LLM Reliability",
                "Full-Stack & Enterprise Systems",
            ],
            is_featured_domain=True,
            priority_rank=1,
            subtitle="Personal project — Sep 2026 – Oct 2026",
            summary=(
                "A citation-first RAG framework that checks its evidence before "
                "answering and refuses requests it cannot support safely."
            ),
            highlights=[
                "Supports PDF, Markdown, and TXT ingestion.",
                "Uses ChromaDB, Hugging Face embeddings, and OKF source/page provenance.",
                "Applies two-layer citation verification through NLTK keyword overlap and embedding similarity.",
                "Provides safe refusal behavior plus Python API, REST API, and CLI interfaces.",
                "Includes 8 automated pytest modules.",
            ],
            tech_stack=[
                "Python",
                "LangChain",
                "FastAPI",
                "ChromaDB",
                "Hugging Face",
                "Groq API",
                "OKF",
                "PyMuPDF",
                "NLTK",
                "Pydantic",
                "pytest",
            ],
            proof_label="8 automated pytest modules",
        ),
        CatalogItem(
            id="agentic-ai-guardrails",
            title="Guardrails for Agentic AI Systems",
            category="experience",
            domain_tags=[
                "Agentic AI & Guardrails",
                "RAG & LLM Reliability",
            ],
            is_featured_domain=True,
            priority_rank=2,
            subtitle="Samsung PRISM Research Intern — Apr 2025 – Sep 2025",
            location="Remote",
            summary=(
                "My Samsung PRISM internship work focused on a modular guardrail "
                "framework for agentic AI decisions, with logging and testing "
                "that make failures easier to inspect."
            ),
            highlights=[
                "Benchmarked 6+ LLMs across 500+ agent runs.",
                "Analyzed failure modes and detected unsafe outputs.",
                "Strengthened reliability, alignment, and controlled decision-making.",
                "Added structured CSV/JSON logging for reproducible analysis.",
            ],
            tech_stack=["Python", "Groq API", "LLMs", "CSV/JSON Logging"],
            proof_label="6+ LLMs · 500+ agent runs",
        ),
        CatalogItem(
            id="judicial-document-system",
            title=(
                "Document Tracking System & AI-Based Legal Document "
                "Classification System"
            ),
            category="experience",
            domain_tags=[
                "Applied ML & Predictive Analytics",
                "Full-Stack & Enterprise Systems",
            ],
            is_featured_domain=True,
            priority_rank=3,
            subtitle="High Court at Calcutta — IT Department — Jun 2025 – Jul 2025",
            location="Howrah/Kolkata",
            summary=(
                "A judicial workflow and legal-document system with role-based "
                "access, live tracking, SMS alerts, and NLP classification."
            ),
            highlights=[
                "Built RBAC judicial workflow management for 1,000+ records.",
                "Added real-time tracking and SMS alerts, cutting manual effort by ~70%.",
                "Created an NLP pipeline processing 1,200+ legal PDFs.",
                "Reached ~92% classification accuracy.",
                "Processed 500 files in under 20 minutes.",
            ],
            tech_stack=[
                "Python",
                "scikit-learn",
                "TF-IDF",
                "PyMuPDF",
                "Laravel (PHP)",
                "PostgreSQL",
                "Tailwind CSS",
                "Twilio SMS API",
                "Java",
                "Spring Boot",
            ],
            proof_label="~92% accuracy · 1,200+ PDFs",
        ),
        CatalogItem(
            id="ai-exam-preparation",
            title="AI Exam Preparation & Auto-Evaluation System",
            category="project",
            domain_tags=[
                "RAG & LLM Reliability",
                "Applied ML & Predictive Analytics",
            ],
            is_featured_domain=True,
            priority_rank=4,
            subtitle="SRMIST — Aug 2025 – Oct 2026",
            summary=(
                "A RAG-based exam prep system that generates questions and "
                "evaluates answers across several formats."
            ),
            highlights=[
                "Supports 6+ question types.",
                "Uses Chroma and LangChain with Llama-3.3-70B.",
                "Achieves ~85–90% answer relevance accuracy.",
                "Cuts manual evaluation effort by 60%+.",
            ],
            tech_stack=[
                "Python",
                "LangChain",
                "Hugging Face Embeddings",
                "Vector DB",
                "LLMs",
            ],
            proof_label="~85–90% relevance · 60%+ less manual evaluation",
        ),
        CatalogItem(
            id="industrial-iot-dashboarding",
            title="Industrial IoT Data Visualization & Dashboarding",
            category="experience",
            domain_tags=[
                "IoT, Digital Twins & Edge Systems",
                "Full-Stack & Enterprise Systems",
            ],
            is_featured_domain=True,
            priority_rank=5,
            subtitle=(
                "TANSAM & Siemens Industry 4.0 CoE — Oct 2025 – Nov 2025"
            ),
            location="Tidel Park, Chennai",
            summary=(
                "An industrial IoT internship where I turned telemetry into "
                "dashboards and applied Industry 4.0 analytics in practice."
            ),
            highlights=[
                "Worked with industrial IoT telemetry.",
                "Built data visualizations and dashboards.",
                "Applied Industry 4.0 analytics concepts in a practical setting.",
            ],
            tech_stack=["IoT Analytics", "Data Visualization", "Dashboards"],
        ),
        *GITHUB_REPOSITORY_ITEMS,
    ],
    secondary_items=[
        CatalogItem(
            id="btech-cse-ai-ml",
            title="B.Tech CSE (AI & ML) — SRM Institute of Science and Technology",
            category="education",
            domain_tags=[],
            is_featured_domain=False,
            priority_rank=6,
            subtitle="SRMIST — 2027 · CGPA 9.42/10",
            location="Kattankulathur, Chennai",
            summary=(
                "My B.Tech in CSE (AI & ML) covers artificial intelligence, "
                "data-driven systems, and applied machine learning."
            ),
            highlights=[
                "CGPA: 9.42/10.",
                "Focused on AI, data-driven systems, and applied ML.",
            ],
            tech_stack=[
                "Artificial Intelligence",
                "Machine Learning",
                "Data Systems",
            ],
            proof_label="CGPA 9.42/10",
        ),
        CatalogItem(
            id="nptel-introduction-to-machine-learning",
            title="Introduction to Machine Learning",
            category="certification",
            domain_tags=["Applied ML & Predictive Analytics"],
            is_featured_domain=False,
            priority_rank=7,
            subtitle="NPTEL (IIT Kharagpur / SWAYAM) — Oct 2025",
            summary="An NPTEL machine learning certification with Elite standing.",
            highlights=[
                "75% Elite score.",
                "Top 5% of 9,715 candidates.",
            ],
            tech_stack=["Machine Learning"],
            proof_label="75% Elite · Top 5% of 9,715",
        ),
        CatalogItem(
            id="dreamland-class-xii",
            title="Dreamland School — Class XII",
            category="education",
            domain_tags=["Full-Stack & Enterprise Systems"],
            is_featured_domain=False,
            priority_rank=8,
            subtitle="CISCE MPC — 2023",
            summary="Completed Class XII under CISCE with Mathematics, Physics, and Chemistry.",
            highlights=["92.5% aggregate."],
            tech_stack=["Mathematics", "Physics", "Chemistry"],
            proof_label="92.5%",
        ),
        CatalogItem(
            id="dreamland-class-x",
            title="Dreamland School — Class X",
            category="education",
            domain_tags=["Full-Stack & Enterprise Systems"],
            is_featured_domain=False,
            priority_rank=9,
            subtitle="CISCE Science with Computer Application — 2021",
            summary="Completed Class X under CISCE with Science and Computer Application.",
            highlights=["96% aggregate."],
            tech_stack=["Science", "Computer Application"],
            proof_label="96%",
        ),
    ],
    archive_entries=[
        ArchiveEntry(
            section="volunteering",
            title="Team Envision & Aaruush (SRMIST)",
            meta="Volunteer, PEM Education & Technology · Sep 2023 – Oct 2024",
            detail="Supported education and technology initiatives across the university community.",
        ),
        ArchiveEntry(
            section="conferences_workshops",
            title="Edge AI Workshop",
            meta="Edge Impulse @ IIT Madras Research Park · May 2025",
        ),
        ArchiveEntry(
            section="conferences_workshops",
            title="Generative AI Mastermind",
            meta="Outskill · Feb 2025",
        ),
        ArchiveEntry(
            section="conferences_workshops",
            title="GDG DevFest Kolkata '24",
            meta="Dec 2024",
        ),
        ArchiveEntry(
            section="conferences_workshops",
            title="QWIK DEVSTART Workshop",
            meta="SRMIST · Sep 2024",
        ),
        ArchiveEntry(
            section="conferences_workshops",
            title="GDG DevFest Kolkata '23",
            meta="Dec 2023",
        ),
        ArchiveEntry(
            section="school_tests",
            title="ISC",
            meta="Feb 2023 · 92.5%",
        ),
        ArchiveEntry(
            section="school_tests",
            title="ICSE",
            meta="Feb 2021 · 96%",
        ),
        ArchiveEntry(
            section="extracurriculars",
            title="Bengali Recitation",
            meta="Public speaking and performance",
            detail="Develops voice modulation, stage confidence, and expressive delivery.",
        ),
        ArchiveEntry(
            section="extracurriculars",
            title="Cricket",
            meta="Recreational player and enthusiast",
            detail="Builds teamwork, coordination, and a consistent competitive spirit.",
        ),
        ArchiveEntry(
            section="interests",
            title="Cinema, web series, and music",
            meta="Bengali, Hindi, English, Tamil, Telugu, and Malayalam",
            detail="Interest in cinema and web series, plus music across multiple languages.",
        ),
    ],
)
