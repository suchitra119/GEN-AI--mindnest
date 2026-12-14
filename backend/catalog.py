"""
Built-in Curriculum & Topic Catalog for MindNest.

Provides structured, subject-wise topics across school classes (Class 6–12),
College / Undergraduate courses, Competitive Exams, and General / Others,
plus personalized recommendations based on a student's profile.
"""

from typing import Optional

from backend.models import CatalogTopicItem

GRADE_LEVELS: list[str] = [
    "Class 6",
    "Class 7",
    "Class 8",
    "Class 9",
    "Class 10",
    "Class 11",
    "Class 12",
    "College / Undergraduate",
    "Competitive Exams",
    "Others",
]

BUILTIN_CATALOG: list[CatalogTopicItem] = [
    # ==================== CLASS 6 ====================
    CatalogTopicItem(
        grade_level="Class 6",
        subject="Mathematics",
        topic_name="Fractions and Decimals",
        short_description="Understand proper, improper, and equivalent fractions along with decimal operations.",
        key_concepts=["Equivalent fractions", "Comparing fractions", "Decimal place value", "Addition & subtraction"],
    ),
    CatalogTopicItem(
        grade_level="Class 6",
        subject="Mathematics",
        topic_name="Knowing Our Numbers & Integers",
        short_description="Place value systems, rounding numbers, and negative/positive integers on a number line.",
        key_concepts=["Indian & International systems", "Number line", "Additive inverse", "Ordering integers"],
    ),
    CatalogTopicItem(
        grade_level="Class 6",
        subject="Science",
        topic_name="Components of Food & Nutrition",
        short_description="Learn about carbohydrates, proteins, fats, vitamins, minerals, and balanced diets.",
        key_concepts=["Macronutrients", "Vitamins & deficiency diseases", "Dietary fiber", "Balanced diet"],
    ),
    CatalogTopicItem(
        grade_level="Class 6",
        subject="Science",
        topic_name="Electricity and Circuits",
        short_description="Explore electric cells, bulbs, open vs. closed circuits, conductors, and insulators.",
        key_concepts=["Electric cell terminals", "Switch & closed circuit", "Conductors", "Insulators"],
    ),
    CatalogTopicItem(
        grade_level="Class 6",
        subject="Social Science",
        topic_name="Our Solar System & Motions of the Earth",
        short_description="Planets, rotation, revolution, day/night cycle, and how seasons change.",
        key_concepts=["Rotation vs. Revolution", "Solstice & Equinox", "Planets", "Axis tilt"],
    ),
    CatalogTopicItem(
        grade_level="Class 6",
        subject="English",
        topic_name="Parts of Speech & Sentence Structure",
        short_description="Master nouns, pronouns, verbs, adjectives, adverbs, and building clear sentences.",
        key_concepts=["Nouns & Pronouns", "Action & linking verbs", "Adjectives vs. Adverbs", "Subject & Predicate"],
    ),

    # ==================== CLASS 7 ====================
    CatalogTopicItem(
        grade_level="Class 7",
        subject="Mathematics",
        topic_name="Simple Equations & Algebraic Expressions",
        short_description="Translate word problems into equations and solve for unknown variables.",
        key_concepts=["Variables & constants", "Balancing equations", "Transposition", "Like terms"],
    ),
    CatalogTopicItem(
        grade_level="Class 7",
        subject="Mathematics",
        topic_name="Lines, Angles & Triangles",
        short_description="Complementary, supplementary, parallel line angles, and triangle angle-sum property.",
        key_concepts=["Parallel lines & transversal", "Angle sum property", "Exterior angle theorem", "Congruence"],
    ),
    CatalogTopicItem(
        grade_level="Class 7",
        subject="Science",
        topic_name="Acids, Bases and Salts",
        short_description="Properties of acids and bases, natural indicators like litmus, and neutralization.",
        key_concepts=["Litmus & turmeric indicators", "pH concept", "Neutralization reaction", "Everyday salts"],
    ),
    CatalogTopicItem(
        grade_level="Class 7",
        subject="Science",
        topic_name="Nutrition in Plants & Photosynthesis",
        short_description="How autotrophs make food using sunlight, chlorophyll, water, and carbon dioxide.",
        key_concepts=["Chlorophyll & stomata", "Photosynthesis equation", "Autotrophs vs. Heterotrophs", "Symbiosis"],
    ),
    CatalogTopicItem(
        grade_level="Class 7",
        subject="Social Science",
        topic_name="Environment & Inside Our Earth",
        short_description="Ecosystems, rock cycle, and the layers of Earth: crust, mantle, and core.",
        key_concepts=["Crust, Mantle, Core", "Igneous, Sedimentary, Metamorphic", "Natural vs. Human environment"],
    ),

    # ==================== CLASS 8 ====================
    CatalogTopicItem(
        grade_level="Class 8",
        subject="Mathematics",
        topic_name="Linear Equations in One Variable",
        short_description="Solve multi-step linear equations and real-life age, ratio, and geometry word problems.",
        key_concepts=["Linear expressions", "Cross-multiplication", "Word problem translation", "Verification"],
    ),
    CatalogTopicItem(
        grade_level="Class 8",
        subject="Mathematics",
        topic_name="Squares, Cubes & Exponents",
        short_description="Laws of exponents, square roots, cube roots, and scientific notation.",
        key_concepts=["Prime factorization", "Negative exponents", "Standard form", "Pythagorean triplets"],
    ),
    CatalogTopicItem(
        grade_level="Class 8",
        subject="Science",
        topic_name="Cell Structure and Microorganisms",
        short_description="Plant vs. animal cells, organelles, and helpful vs. harmful microorganisms.",
        key_concepts=["Nucleus & cytoplasm", "Cell wall vs. Membrane", "Bacteria, Fungi, Viruses", "Nitrogen fixation"],
    ),
    CatalogTopicItem(
        grade_level="Class 8",
        subject="Science",
        topic_name="Force, Pressure and Friction",
        short_description="Contact and non-contact forces, fluid pressure, and ways to increase or reduce friction.",
        key_concepts=["P = Force / Area", "Atmospheric pressure", "Static vs. Sliding friction", "Lubricants"],
    ),
    CatalogTopicItem(
        grade_level="Class 8",
        subject="Computer Science",
        topic_name="Introduction to Algorithms & Flowcharts",
        short_description="Break down problems into step-by-step logic using pseudocode and flowchart symbols.",
        key_concepts=["Input/Process/Output", "Decision diamond", "Loops in flowcharts", "Dry running"],
    ),

    # ==================== CLASS 9 ====================
    CatalogTopicItem(
        grade_level="Class 9",
        subject="Mathematics",
        topic_name="Polynomials & Algebraic Identities",
        short_description="Degree, zeroes of a polynomial, remainder/factor theorem, and standard identities.",
        key_concepts=["Degree & coefficients", "Factor Theorem", "(a+b)^2 and a^3+b^3 identities", "Factorization"],
    ),
    CatalogTopicItem(
        grade_level="Class 9",
        subject="Mathematics",
        topic_name="Triangles & Heron's Formula",
        short_description="Congruence rules (SAS, ASA, SSS, RHS) and calculating triangle area from side lengths.",
        key_concepts=["Congruence criteria", "Isosceles triangle theorem", "Semi-perimeter", "Heron's formula"],
    ),
    CatalogTopicItem(
        grade_level="Class 9",
        subject="Science",
        topic_name="Motion & Laws of Motion",
        short_description="Distance vs. displacement, equations of motion, inertia, and Newton's three laws.",
        key_concepts=["v = u + at", "Velocity-time graphs", "F = ma", "Conservation of momentum"],
    ),
    CatalogTopicItem(
        grade_level="Class 9",
        subject="Science",
        topic_name="Atoms, Molecules & Mole Concept",
        short_description="Dalton's theory, chemical formulae, atomic mass, and calculating moles.",
        key_concepts=["Law of conservation of mass", "Valency & criss-cross rule", "Avogadro number", "Molar mass"],
    ),
    CatalogTopicItem(
        grade_level="Class 9",
        subject="Social Science",
        topic_name="The French Revolution & Constitutional Design",
        short_description="Causes of the 1789 revolution, democratic ideals, and how constitutions protect rights.",
        key_concepts=["Three Estates", "Declaration of Rights", "Preamble ideals", "Rule of law"],
    ),

    # ==================== CLASS 10 ====================
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Mathematics",
        topic_name="Quadratic Equations",
        short_description="Standard form ax^2+bx+c=0, factorization, quadratic formula, and nature of roots.",
        key_concepts=["Discriminant D = b^2 - 4ac", "Quadratic formula", "Real vs. equal roots", "Word problems"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Mathematics",
        topic_name="Introduction to Trigonometry",
        short_description="Trigonometric ratios (sin, cos, tan), standard angles, identities, and heights & distances.",
        key_concepts=["SOH-CAH-TOA", "sin^2θ + cos^2θ = 1", "0°, 30°, 45°, 60°, 90° table", "Angle of elevation"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Mathematics",
        topic_name="Arithmetic Progressions (AP)",
        short_description="Common difference, nth term formula, and sum of first n terms in sequences.",
        key_concepts=["an = a + (n-1)d", "Sn = n/2 [2a + (n-1)d]", "Common difference", "Real-world series"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Science",
        topic_name="Chemical Reactions and Equations",
        short_description="Balancing chemical equations and types of reactions: combination, decomposition, redox.",
        key_concepts=["Balancing atoms", "Displacement & double displacement", "Oxidation & Reduction", "Corrosion"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Science",
        topic_name="Life Processes (Nutrition, Respiration & Transport)",
        short_description="Photosynthesis, human digestion, aerobic/anaerobic respiration, heart circulation, and nephrons.",
        key_concepts=["Autotrophic nutrition", "ATP & Cellular respiration", "Double circulation", "Excretion"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Science",
        topic_name="Light: Reflection and Refraction",
        short_description="Spherical mirrors, lenses, ray diagrams, mirror/lens formulas, and refractive index.",
        key_concepts=["Concave vs. Convex", "1/f = 1/v + 1/u", "Snell's Law", "Power of a lens (Dioptre)"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Science",
        topic_name="Electricity & Ohm's Law",
        short_description="Electric current, potential difference, resistance, series/parallel circuits, and Joule heating.",
        key_concepts=["V = IR", "Resistivity", "Series vs. Parallel", "P = VI and kWh"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Social Science",
        topic_name="Nationalism in India",
        short_description="Non-Cooperation, Civil Disobedience, Dandi March, and collective belonging in freedom struggle.",
        key_concepts=["Satyagraha", "Non-Cooperation Movement", "Salt March", "Poona Pact"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Social Science",
        topic_name="Federalism & Power Sharing",
        short_description="Vertical and horizontal power sharing, Union/State/Concurrent lists, and decentralization.",
        key_concepts=["Three-tier government", "Constitutional lists", "Linguistic states", "Panchayati Raj"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="English",
        topic_name="Tenses, Reported Speech & Formal Letter Writing",
        short_description="Tense consistency, direct-to-indirect speech rules, and structured formal writing.",
        key_concepts=["12 Tense forms", "Reporting verbs & pronoun shifts", "Subject-verb concord", "Letter format"],
    ),
    CatalogTopicItem(
        grade_level="Class 10",
        subject="Computer Applications",
        topic_name="HTML Basics & Cyber Ethics",
        short_description="Build structured web pages with HTML tags, tables, links, and practice safe digital behavior.",
        key_concepts=["HTML tags & attributes", "Lists & tables", "Hyperlinks", "Plagiarism & privacy"],
    ),

    # ==================== CLASS 11 ====================
    CatalogTopicItem(
        grade_level="Class 11",
        subject="Physics",
        topic_name="Vectors & Projectile Motion",
        short_description="Vector addition, dot/cross product, and 2D motion under gravity.",
        key_concepts=["Unit vectors", "Dot & Cross product", "Time of flight & Range", "Parabolic trajectory"],
    ),
    CatalogTopicItem(
        grade_level="Class 11",
        subject="Chemistry",
        topic_name="Structure of Atom & Quantum Numbers",
        short_description="Bohr model, de Broglie wavelength, Heisenberg uncertainty, and orbital configurations.",
        key_concepts=["n, l, m, s quantum numbers", "Aufbau principle", "Pauli exclusion", "Hund's rule"],
    ),
    CatalogTopicItem(
        grade_level="Class 11",
        subject="Mathematics",
        topic_name="Limits and Derivatives",
        short_description="Intuition of limits, standard limit theorems, and first-principles differentiation.",
        key_concepts=["Left/Right-hand limits", "Product & Quotient rules", "Derivative of x^n & trig", "Rate of change"],
    ),
    CatalogTopicItem(
        grade_level="Class 11",
        subject="Computer Science",
        topic_name="Python Fundamentals, Loops & Lists",
        short_description="Variables, data types, conditionals, for/while loops, and list manipulation in Python.",
        key_concepts=["Mutable vs. Immutable", "List slicing", "Nested loops", "Input/Output"],
    ),

    # ==================== CLASS 12 ====================
    CatalogTopicItem(
        grade_level="Class 12",
        subject="Physics",
        topic_name="Electrostatics & Gauss's Law",
        short_description="Coulomb's law, electric field lines, electric flux, and applications of Gauss's theorem.",
        key_concepts=["Coulomb force", "Electric dipole", "Electric flux", "Gauss's law"],
    ),
    CatalogTopicItem(
        grade_level="Class 12",
        subject="Chemistry",
        topic_name="Electrochemistry & Nernst Equation",
        short_description="Galvanic cells, standard electrode potential, Nernst equation, and conductance.",
        key_concepts=["Anode vs. Cathode", "EMF of cell", "Nernst equation", "Faraday's laws"],
    ),
    CatalogTopicItem(
        grade_level="Class 12",
        subject="Mathematics",
        topic_name="Integrals & Differential Equations",
        short_description="Indefinite/definite integration, substitution, integration by parts, and solving ODEs.",
        key_concepts=["Integration by substitution", "Integration by parts", "Fundamental theorem", "Order & degree"],
    ),
    CatalogTopicItem(
        grade_level="Class 12",
        subject="Biology",
        topic_name="Molecular Basis of Inheritance (DNA & RNA)",
        short_description="DNA double helix, replication, transcription, genetic code, and lac operon.",
        key_concepts=["Watson-Crick model", "Semiconservative replication", "Transcription & Translation", "Lac operon"],
    ),
    CatalogTopicItem(
        grade_level="Class 12",
        subject="Computer Science",
        topic_name="SQL & Python File Handling",
        short_description="Relational database queries with SQL and reading/writing text, CSV, and binary files.",
        key_concepts=["SELECT, GROUP BY, JOIN", "with open() context", "CSV & pickle", "Exception handling"],
    ),

    # ==================== COLLEGE / UNDERGRADUATE ====================
    CatalogTopicItem(
        grade_level="College / Undergraduate",
        subject="Computer Science",
        topic_name="Data Structures: Stacks, Queues & Trees",
        short_description="Linear and hierarchical data structures, time complexity, and tree traversals.",
        key_concepts=["LIFO vs. FIFO", "Binary Search Trees", "Inorder/Preorder/Postorder", "Big-O notation"],
    ),
    CatalogTopicItem(
        grade_level="College / Undergraduate",
        subject="Computer Science",
        topic_name="Python Object-Oriented Programming (OOP)",
        short_description="Classes, objects, inheritance, encapsulation, polymorphism, and magic methods.",
        key_concepts=["__init__ & self", "Inheritance & super()", "Encapsulation", "Method overriding"],
    ),
    CatalogTopicItem(
        grade_level="College / Undergraduate",
        subject="Computer Science",
        topic_name="Database Management Systems (DBMS) & Normalization",
        short_description="ER diagrams, ACID properties, 1NF/2NF/3NF/BCNF, and indexing.",
        key_concepts=["Primary & Foreign keys", "ACID transactions", "Normalization forms", "SQL joins"],
    ),
    CatalogTopicItem(
        grade_level="College / Undergraduate",
        subject="Artificial Intelligence",
        topic_name="Machine Learning Fundamentals (Supervised & Unsupervised)",
        short_description="Linear regression, classification, clustering, train/test split, and overfitting.",
        key_concepts=["Gradient descent", "Bias-variance tradeoff", "Precision & Recall", "K-Means clustering"],
    ),
    CatalogTopicItem(
        grade_level="College / Undergraduate",
        subject="Mathematics",
        topic_name="Linear Algebra: Matrices & Eigenvalues",
        short_description="Vector spaces, matrix rank, determinants, eigenvalues, and eigenvectors.",
        key_concepts=["Gaussian elimination", "Determinant & inverse", "Characteristic equation", "Orthogonality"],
    ),

    # ==================== COMPETITIVE EXAMS ====================
    CatalogTopicItem(
        grade_level="Competitive Exams",
        subject="Quantitative Aptitude",
        topic_name="Percentages, Profit & Loss and Ratios",
        short_description="Fast mental shortcuts for percentage change, successive discounts, and ratio proportions.",
        key_concepts=["Fraction equivalents", "Markup & discount", "Partnership ratios", "Weighted average"],
    ),
    CatalogTopicItem(
        grade_level="Competitive Exams",
        subject="Logical Reasoning",
        topic_name="Syllogisms, Seating Arrangements & Puzzles",
        short_description="Venn diagram deductions and linear/circular seating arrangement strategies.",
        key_concepts=["All/Some/No Venn rules", "Circular direction clues", "Constraint elimination"],
    ),
    CatalogTopicItem(
        grade_level="Competitive Exams",
        subject="General Awareness",
        topic_name="Indian Constitution & Fundamental Rights",
        short_description="Key Articles (12–35), Directive Principles, Parliament structure, and constitutional amendments.",
        key_concepts=["6 Fundamental Rights", "Writs (Article 32)", "Lok Sabha vs. Rajya Sabha", "Schedules"],
    ),

    # ==================== OTHERS (GENERAL / LIFELONG LEARNING) ====================
    CatalogTopicItem(
        grade_level="Others",
        subject="Personal Finance",
        topic_name="Budgeting, Compound Interest & Smart Saving",
        short_description="50/30/20 rule, power of compounding, emergency funds, and avoiding debt traps.",
        key_concepts=["50/30/20 budget", "Compound growth formula", "Emergency fund", "Inflation impact"],
    ),
    CatalogTopicItem(
        grade_level="Others",
        subject="Productivity & Memory",
        topic_name="Active Recall & Spaced Repetition Science",
        short_description="How the Ebbinghaus forgetting curve works and practical memory retention techniques.",
        key_concepts=["Forgetting curve", "Retrieval practice", "Feynman technique", "Pomodoro focus"],
    ),
    CatalogTopicItem(
        grade_level="Others",
        subject="Technology & Digital Skills",
        topic_name="Cybersecurity Hygiene & Prompt Engineering",
        short_description="Staying safe from phishing, managing passwords, and writing clear AI prompts.",
        key_concepts=["Two-factor auth", "Phishing red flags", "Clear AI context & constraints"],
    ),
    CatalogTopicItem(
        grade_level="Others",
        subject="Communication",
        topic_name="Effective Public Speaking & Presentation Skills",
        short_description="Structuring talks, managing stage nerves, storytelling, and clear slide design.",
        key_concepts=["Hook-Body-Takeaway", "Body language", "Voice pacing", "Handling Q&A"],
    ),
]


def get_grade_levels() -> list[str]:
    """Return all supported grade/education levels."""
    return GRADE_LEVELS


def search_catalog(
    query: str = "",
    grade_level: str = "All Classes",
    subject: str = "All Subjects",
) -> list[CatalogTopicItem]:
    """Filter built-in topics by search text, class/grade level, and subject."""
    q = query.strip().lower()
    items = BUILTIN_CATALOG

    if grade_level and grade_level != "All Classes":
        items = [item for item in items if item.grade_level.lower() == grade_level.lower()]

    if subject and subject != "All Subjects":
        items = [item for item in items if item.subject.lower() == subject.lower()]

    if q:
        items = [
            item
            for item in items
            if q in item.topic_name.lower()
            or q in item.subject.lower()
            or q in item.short_description.lower()
            or any(q in c.lower() for c in item.key_concepts)
        ]

    return items


def get_recommendations_for_user(
    education_level: str = "",
    course: str = "",
    limit: int = 6,
) -> list[CatalogTopicItem]:
    """Return personalized built-in topics matching the user's class and course."""
    edu = education_level.strip().lower()
    course_kw = course.strip().lower()

    matched = [
        item for item in BUILTIN_CATALOG if edu and item.grade_level.lower() == edu
    ]

    if not matched:
        matched = list(BUILTIN_CATALOG)

    if course_kw:
        prioritized = [
            item
            for item in matched
            if course_kw in item.subject.lower()
            or course_kw in item.topic_name.lower()
            or course_kw in item.short_description.lower()
        ]
        others = [item for item in matched if item not in prioritized]
        matched = prioritized + others

    return matched[:limit]


def find_catalog_item(
    topic_name: str,
    grade_level: Optional[str] = None,
) -> Optional[CatalogTopicItem]:
    """Find an exact or closest matching built-in topic by name."""
    target = topic_name.strip().lower()
    for item in BUILTIN_CATALOG:
        if item.topic_name.lower() == target:
            if grade_level and item.grade_level.lower() != grade_level.lower():
                continue
            return item
    for item in BUILTIN_CATALOG:
        if target in item.topic_name.lower():
            return item
    return None