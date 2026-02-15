import re
import streamlit as st
from dataclasses import dataclass

st.set_page_config(page_title="ICP TLS Package Generator v1.0", layout="wide")

RED_FLAG_TERMS = [
    "office", "office space", "modular office", "workstation", "administrative",
    "container", "sustainment container", "accountability", "workflow",
    "personnel tracking", "coordination", "containment", "liner", "barrier",
    "utility", "infrastructure", "facility upgrade", "retrofit", "fixed-position",
    "environmental protection",
]

HIGH_RISK_CATEGORIES = {
    "office/workspace",
    "container/packaging",
    "admin/workflow/accountability",
    "environmental containment",
    "facility/infrastructure",
    "utility support (generic)",
}

SAFE_LANE_CATEGORIES = {
    "dive",
    "lighting",
    "communications",
    "ruggedized computing",
    "fire training",
    "shelter",
    "equipment staging",
    "maintenance support equipment",
}

@dataclass
class Inputs:
    manufacturer: str
    part_number: str
    item_title: str
    category: str
    operational_anchor: str
    contains_categories: str
    portable: bool
    non_structural: bool
    needs_installation: bool
    taa: bool
    bom_single: bool

def normalize(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip())

def scan_red_flags(text: str):
    t = (text or "").lower()
    return sorted(set(term for term in RED_FLAG_TERMS if term in t))

def generate_column_h(inp: Inputs) -> str:
    title = normalize(inp.item_title)
    title = re.sub(r"\b(office|container|accountability|workflow|utility)\b", "", title, flags=re.I)
    return title[:120]

def generate_column_i(inp: Inputs) -> str:
    p1 = f"This item consists of commercial {inp.category} equipment used to support {normalize(inp.operational_anchor)}."
    p2 = f"The package contains {normalize(inp.contains_categories)} required to support mission execution and operational efficiency."
    p3 = "All components are commercial"
    if inp.portable:
        p3 += " and portable"
    if inp.taa:
        p3 += ", TAA compliant"
    p3 += ". No installation, construction, facility modification, or permanent structural integration is included."

    parts = [p1, p2, p3]

    if inp.bom_single:
        parts.append("This requirement shall be treated as a single Bill of Materials to ensure operational completeness of the system.")

    return "\n\n".join(parts)

def generate_column_r(inp: Inputs) -> str:
    if inp.bom_single:
        return "Treat as a single Bill of Materials to ensure operational completeness of the system."
    return ""

def risk_score(inp: Inputs, full_text: str):
    score = 0
    reasons = []

    if inp.category.lower() in HIGH_RISK_CATEGORIES:
        score += 4
        reasons.append("Category historically out-of-scope.")

    if len(inp.operational_anchor.split()) < 4:
        score += 2
        reasons.append("Operational anchor too vague.")

    if inp.needs_installation:
        score += 2
        reasons.append("Installation should be separate line item.")

    hits = scan_red_flags(full_text)
    if hits:
        score += min(3, len(hits))
        reasons.append("Red-flag terms detected: " + ", ".join(hits))

    if not inp.portable:
        score += 1
        reasons.append("Not explicitly portable.")

    if not inp.non_structural:
        score += 1
        reasons.append("Not explicitly non-structural.")

    if score <= 2:
        level = "LOW"
    elif score <= 6:
        level = "MEDIUM"
    else:
        level = "HIGH"

    return score, level, reasons

st.title("🔒 ICP TLS Package Generator v1.0")

manufacturer = st.text_input("Manufacturer", "ICP")
part_number = st.text_input("Manufacturer Part Number")
item_title = st.text_input("Column H Title")

category = st.selectbox(
    "Category",
    [
        "equipment staging",
        "maintenance support equipment",
        "dive",
        "communications",
        "lighting",
        "ruggedized computing",
        "fire training",
        "shelter",
        "office/workspace",
        "container/packaging",
        "admin/workflow/accountability",
        "environmental containment",
        "facility/infrastructure",
        "utility support (generic)",
    ]
)

operational_anchor = st.text_input("Used to support ______")
contains_categories = st.text_area("General contents (no part numbers)")

portable = st.checkbox("Portable", True)
non_structural = st.checkbox("Non-structural", True)
needs_installation = st.checkbox("Requires installation")
taa = st.checkbox("TAA compliant", True)
bom_single = st.checkbox("Single BOM")

if st.button("Generate TLS Text"):
    inp = Inputs(
        manufacturer, part_number, item_title, category,
        operational_anchor, contains_categories,
        portable, non_structural, needs_installation, taa, bom_single
    )

    col_h = generate_column_h(inp)
    col_i = generate_column_i(inp)
    col_r = generate_column_r(inp)
    score, level, reasons = risk_score(inp, col_h + col_i + col_r)

    st.subheader("Risk Level: " + level + f" (Score {score})")

    st.markdown("### Column H")
    st.code(col_h)

    st.markdown("### Column I")
    st.code(col_i)

    st.markdown("### Column R")
    st.code(col_r if col_r else "[none]")

    if reasons:
        st.markdown("### Flags")
        for r in reasons:
            st.write("- " + r)
