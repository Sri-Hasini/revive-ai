"""R3 scenario estimates. Sources and assumptions: R3_IMPACT_METHOD.md."""
WARM_URL = "https://www.epa.gov/system/files/documents/2024-01/warm_management_practices_v16_dec.pdf"
TEXTILE_URL = "https://ckh.wrap.org.uk/clothingKnowledgeHub/detail/143"
# WARM v16 Exhibit 1-1: source reduction, recycling, landfill.
# Units are metric tonnes CO2e per US short ton (907.18474 kg).
WARM = {
    "Mixed electronics": (-20.79, -0.90, 0.02),
    "Portable electronic devices": (-29.83, -1.06, 0.02),
    "Mixed plastics": (-1.87, -0.93, 0.02),
    "Glass": (-0.53, -0.28, 0.02),
    "Mixed metals": (-3.65, -4.39, 0.02),
    "Mixed paper": (-6.07, -3.55, 0.07),
    "Textbooks": (-9.02, -3.10, 1.13),
    "Solid wood (lumber proxy)": (-2.11, -1.66, -0.92),
}
MATERIALS = list(WARM) + ["Clothing / household textiles", "Unknown"]
BY_CATEGORY = {
    "Electronics": ["Mixed electronics", "Portable electronic devices"],
    "Furniture": ["Solid wood (lumber proxy)", "Mixed metals", "Mixed plastics", "Glass"],
    "Clothing": ["Clothing / household textiles"],
    "Books": ["Textbooks", "Mixed paper"],
    "Plastic": ["Mixed plastics"],
    "Glass": ["Glass"],
    "Metal": ["Mixed metals"],
    "Paper": ["Mixed paper"],
}
POINTS = {"REUSE": 30, "REPAIR": 50, "DONATE": 40, "RECYCLE": 20}

def options(category):
    return BY_CATEGORY.get(category, MATERIALS[:-1]) + ["Unknown"]

def factor(material, action):
    """Return kg CO2e per kg, or None where the material lacks evidence.
    These are indicative savings, not lifecycle measurements.
    """
    if material == "Unknown":
        return None
    if material == "Clothing / household textiles":
        # WRAP cites a 2010 UK study (4 kg/kg reuse; 0.7 kg/kg recycling).
        # Repair and donation are reuse proxies, not directly measured pathways.
        return 0.7 if action == "RECYCLE" else 4.0 if action == "REUSE" else 2.0
    source_reduction, recycling, landfill = WARM[material]
    if action == "RECYCLE":
        # Lumber recycling is modelled as reuse, not actual material recycling.
        if material == "Solid wood (lumber proxy)":
            return None
        return round((landfill - recycling) * 1000 / 907.18474, 6)
    # 50% scenario discount for uncertain displacement/additional impacts.
    # A project assumption, not an EPA-provided repair/donation factor.
    return round((landfill - source_reduction) * 1000 / 907.18474 * 0.5, 6)

def estimate(material, action, weight):
    f = factor(material, action)
    return (None if f is None else round(weight * f, 3), f)

def badge(points):
    return "Sustainability Champion" if points >= 300 else "Eco Warrior" if points >= 100 else "Eco Beginner"
