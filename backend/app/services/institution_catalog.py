"""
Curated, deduplicated starter directory of recognized Indian and international institutions,
plus multi-discipline degree and specialization mappings for KHARIZENT AI onboarding.

Provenance & Coverage Notice:
This module contains a verified starter subset of publicly known universities and institutes.
It does NOT claim complete nationwide AISHE/UGC/AICTE coverage. Unlisted Indian and
international institutions are supported seamlessly via custom entry.
"""

from typing import Any, Dict, List, TypedDict


class InstitutionEntry(TypedDict):
    id: str
    name: str
    abbreviation: str
    city: str
    district: str
    state: str
    country: str
    institution_type: str


DATASET_PROVENANCE = {
    "source": "Curated public starter subset (recognized Indian & international universities/institutes)",
    "coverage": "Starter subset — not exhaustive AISHE/UGC nationwide coverage; custom entry enabled for all unlisted & international institutions.",
    "updated_at": "2026-12-16",
}

COUNTRIES: List[str] = [
    "India",
    "United States",
    "United Kingdom",
    "Canada",
    "Germany",
    "Singapore",
    "Australia",
    "United Arab Emirates",
    "Other",
]

ACADEMIC_STATUS_OPTIONS: List[str] = [
    "1st Year Student",
    "2nd Year Student",
    "3rd Year Student",
    "4th / Final Year Student",
    "Postgraduate Student",
    "Recent Graduate",
    "Working Professional / Career Switcher",
]

# Deduplicated verified starter dataset across Indian states and global hubs
_RAW_INSTITUTIONS: List[InstitutionEntry] = [
    {"id": "iisc-blr", "name": "Indian Institute of Science", "abbreviation": "IISc Bangalore", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "Institute of Eminence"},
    {"id": "iit-b", "name": "Indian Institute of Technology Bombay", "abbreviation": "IIT Bombay", "city": "Mumbai", "district": "Mumbai Suburban", "state": "Maharashtra", "country": "India", "institution_type": "IIT"},
    {"id": "iit-d", "name": "Indian Institute of Technology Delhi", "abbreviation": "IIT Delhi", "city": "New Delhi", "district": "South Delhi", "state": "Delhi", "country": "India", "institution_type": "IIT"},
    {"id": "iit-m", "name": "Indian Institute of Technology Madras", "abbreviation": "IIT Madras", "city": "Chennai", "district": "Chennai", "state": "Tamil Nadu", "country": "India", "institution_type": "IIT"},
    {"id": "iit-k", "name": "Indian Institute of Technology Kanpur", "abbreviation": "IIT Kanpur", "city": "Kanpur", "district": "Kanpur Nagar", "state": "Uttar Pradesh", "country": "India", "institution_type": "IIT"},
    {"id": "iit-kgp", "name": "Indian Institute of Technology Kharagpur", "abbreviation": "IIT Kharagpur", "city": "Kharagpur", "district": "Paschim Medinipur", "state": "West Bengal", "country": "India", "institution_type": "IIT"},
    {"id": "iit-r", "name": "Indian Institute of Technology Roorkee", "abbreviation": "IIT Roorkee", "city": "Roorkee", "district": "Haridwar", "state": "Uttarakhand", "country": "India", "institution_type": "IIT"},
    {"id": "iit-g", "name": "Indian Institute of Technology Guwahati", "abbreviation": "IIT Guwahati", "city": "Guwahati", "district": "Kamrup", "state": "Assam", "country": "India", "institution_type": "IIT"},
    {"id": "iit-h", "name": "Indian Institute of Technology Hyderabad", "abbreviation": "IIT Hyderabad", "city": "Sangareddy", "district": "Sangareddy", "state": "Telangana", "country": "India", "institution_type": "IIT"},
    {"id": "nit-t", "name": "National Institute of Technology Tiruchirappalli", "abbreviation": "NIT Trichy", "city": "Tiruchirappalli", "district": "Tiruchirappalli", "state": "Tamil Nadu", "country": "India", "institution_type": "NIT"},
    {"id": "nit-k", "name": "National Institute of Technology Karnataka", "abbreviation": "NITK Surathkal", "city": "Mangaluru", "district": "Dakshina Kannada", "state": "Karnataka", "country": "India", "institution_type": "NIT"},
    {"id": "nit-w", "name": "National Institute of Technology Warangal", "abbreviation": "NIT Warangal", "city": "Warangal", "district": "Hanumakonda", "state": "Telangana", "country": "India", "institution_type": "NIT"},
    {"id": "nit-r", "name": "National Institute of Technology Rourkela", "abbreviation": "NIT Rourkela", "city": "Rourkela", "district": "Sundargarh", "state": "Odisha", "country": "India", "institution_type": "NIT"},
    {"id": "nit-c", "name": "National Institute of Technology Calicut", "abbreviation": "NIT Calicut", "city": "Kozhikode", "district": "Kozhikode", "state": "Kerala", "country": "India", "institution_type": "NIT"},
    {"id": "mnnit-a", "name": "Motilal Nehru National Institute of Technology Allahabad", "abbreviation": "MNNIT Prayagraj", "city": "Prayagraj", "district": "Prayagraj", "state": "Uttar Pradesh", "country": "India", "institution_type": "NIT"},
    {"id": "iiit-h", "name": "International Institute of Information Technology Hyderabad", "abbreviation": "IIIT Hyderabad", "city": "Hyderabad", "district": "Rangareddy", "state": "Telangana", "country": "India", "institution_type": "IIIT"},
    {"id": "iiit-b", "name": "International Institute of Information Technology Bangalore", "abbreviation": "IIIT Bangalore", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "IIIT"},
    {"id": "iiit-d", "name": "Indraprastha Institute of Information Technology Delhi", "abbreviation": "IIIT Delhi", "city": "New Delhi", "district": "South East Delhi", "state": "Delhi", "country": "India", "institution_type": "IIIT"},
    {"id": "du", "name": "University of Delhi", "abbreviation": "DU", "city": "New Delhi", "district": "North Delhi", "state": "Delhi", "country": "India", "institution_type": "Central University"},
    {"id": "jnu", "name": "Jawaharlal Nehru University", "abbreviation": "JNU", "city": "New Delhi", "district": "New Delhi", "state": "Delhi", "country": "India", "institution_type": "Central University"},
    {"id": "dtu", "name": "Delhi Technological University", "abbreviation": "DTU", "city": "New Delhi", "district": "North West Delhi", "state": "Delhi", "country": "India", "institution_type": "State University"},
    {"id": "nsut", "name": "Netaji Subhas University of Technology", "abbreviation": "NSUT", "city": "New Delhi", "district": "South West Delhi", "state": "Delhi", "country": "India", "institution_type": "State University"},
    {"id": "bhu", "name": "Banaras Hindu University", "abbreviation": "BHU", "city": "Varanasi", "district": "Varanasi", "state": "Uttar Pradesh", "country": "India", "institution_type": "Central University"},
    {"id": "jadavpur", "name": "Jadavpur University", "abbreviation": "JU", "city": "Kolkata", "district": "Kolkata", "state": "West Bengal", "country": "India", "institution_type": "State University"},
    {"id": "anna-u", "name": "Anna University", "abbreviation": "AU Chennai", "city": "Chennai", "district": "Chennai", "state": "Tamil Nadu", "country": "India", "institution_type": "State University"},
    {"id": "vtu", "name": "Visvesvaraya Technological University", "abbreviation": "VTU Belagavi", "city": "Belagavi", "district": "Belagavi", "state": "Karnataka", "country": "India", "institution_type": "State Technological University"},
    {"id": "ksit-blr", "name": "K.S. Institute of Technology", "abbreviation": "KSIT Bengaluru", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "Affiliated Engineering College (VTU)"},
    {"id": "rvce-blr", "name": "R.V. College of Engineering", "abbreviation": "RVCE", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "Autonomous Engineering College"},
    {"id": "bmsce-blr", "name": "B.M.S. College of Engineering", "abbreviation": "BMSCE", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "Autonomous Engineering College"},
    {"id": "msrit-blr", "name": "Ramaiah Institute of Technology", "abbreviation": "MSRIT", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "Autonomous Engineering College"},
    {"id": "pesu-blr", "name": "PES University", "abbreviation": "PESU", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "Private University"},
    {"id": "christ-blr", "name": "Christ University", "abbreviation": "CHRIST", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "Deemed University"},
    {"id": "manipal", "name": "Manipal Academy of Higher Education", "abbreviation": "MAHE / MIT Manipal", "city": "Manipal", "district": "Udupi", "state": "Karnataka", "country": "India", "institution_type": "Deemed University"},
    {"id": "vit-vellore", "name": "Vellore Institute of Technology", "abbreviation": "VIT Vellore", "city": "Vellore", "district": "Vellore", "state": "Tamil Nadu", "country": "India", "institution_type": "Deemed University"},
    {"id": "srm-ktr", "name": "SRM Institute of Science and Technology", "abbreviation": "SRMIST", "city": "Kattankulathur", "district": "Chengalpattu", "state": "Tamil Nadu", "country": "India", "institution_type": "Deemed University"},
    {"id": "psg-cbe", "name": "PSG College of Technology", "abbreviation": "PSG Tech", "city": "Coimbatore", "district": "Coimbatore", "state": "Tamil Nadu", "country": "India", "institution_type": "Autonomous Engineering College"},
    {"id": "bits-pilani", "name": "Birla Institute of Technology and Science, Pilani", "abbreviation": "BITS Pilani", "city": "Pilani", "district": "Jhunjhunu", "state": "Rajasthan", "country": "India", "institution_type": "Deemed University"},
    {"id": "coep", "name": "COEP Technological University", "abbreviation": "COEP Pune", "city": "Pune", "district": "Pune", "state": "Maharashtra", "country": "India", "institution_type": "State Technological University"},
    {"id": "sppu", "name": "Savitribai Phule Pune University", "abbreviation": "SPPU", "city": "Pune", "district": "Pune", "state": "Maharashtra", "country": "India", "institution_type": "State University"},
    {"id": "mu", "name": "University of Mumbai", "abbreviation": "MU", "city": "Mumbai", "district": "Mumbai", "state": "Maharashtra", "country": "India", "institution_type": "State University"},
    {"id": "vjti", "name": "Veermata Jijabai Technological Institute", "abbreviation": "VJTI Mumbai", "city": "Mumbai", "district": "Mumbai", "state": "Maharashtra", "country": "India", "institution_type": "Autonomous Engineering Institute"},
    {"id": "osmania", "name": "Osmania University", "abbreviation": "OU Hyderabad", "city": "Hyderabad", "district": "Hyderabad", "state": "Telangana", "country": "India", "institution_type": "State University"},
    {"id": "jntuh", "name": "Jawaharlal Nehru Technological University Hyderabad", "abbreviation": "JNTUH", "city": "Hyderabad", "district": "Medchal-Malkajgiri", "state": "Telangana", "country": "India", "institution_type": "State Technological University"},
    {"id": "cusat", "name": "Cochin University of Science and Technology", "abbreviation": "CUSAT", "city": "Kochi", "district": "Ernakulam", "state": "Kerala", "country": "India", "institution_type": "State University"},
    {"id": "thapar", "name": "Thapar Institute of Engineering and Technology", "abbreviation": "TIET Patiala", "city": "Patiala", "district": "Patiala", "state": "Punjab", "country": "India", "institution_type": "Deemed University"},
    {"id": "amrita", "name": "Amrita Vishwa Vidyapeetham", "abbreviation": "Amrita", "city": "Coimbatore", "district": "Coimbatore", "state": "Tamil Nadu", "country": "India", "institution_type": "Deemed University"},
    {"id": "nirma", "name": "Nirma University", "abbreviation": "Nirma Ahmedabad", "city": "Ahmedabad", "district": "Ahmedabad", "state": "Gujarat", "country": "India", "institution_type": "Private University"},
    {"id": "iim-a", "name": "Indian Institute of Management Ahmedabad", "abbreviation": "IIM Ahmedabad", "city": "Ahmedabad", "district": "Ahmedabad", "state": "Gujarat", "country": "India", "institution_type": "IIM"},
    {"id": "iim-b", "name": "Indian Institute of Management Bangalore", "abbreviation": "IIM Bangalore", "city": "Bengaluru", "district": "Bengaluru Urban", "state": "Karnataka", "country": "India", "institution_type": "IIM"},
    {"id": "nus-sg", "name": "National University of Singapore", "abbreviation": "NUS", "city": "Singapore", "district": "Singapore", "state": "Singapore", "country": "Singapore", "institution_type": "International University"},
    {"id": "ntu-sg", "name": "Nanyang Technological University", "abbreviation": "NTU Singapore", "city": "Singapore", "district": "Singapore", "state": "Singapore", "country": "Singapore", "institution_type": "International University"},
    {"id": "tum-de", "name": "Technical University of Munich", "abbreviation": "TUM", "city": "Munich", "district": "Munich", "state": "Bavaria", "country": "Germany", "institution_type": "International University"},
]

# Deduplicate defensively by normalized (name, country)
_SEEN = set()
INSTITUTION_DIRECTORY: List[InstitutionEntry] = []
for _entry in _RAW_INSTITUTIONS:
    _key = (_entry["name"].strip().lower(), _entry["country"].strip().lower())
    if _key not in _SEEN:
        _SEEN.add(_key)
        INSTITUTION_DIRECTORY.append(_entry)


def search_institutions(
    query: str = "",
    country: str = "",
    limit: int = 15,
    offset: int = 0,
) -> Dict[str, Any]:
    """Search institutions by name, abbreviation, city, district, or state with pagination."""
    q = " ".join(query.strip().lower().split())
    country_filter = country.strip().lower()

    matched: List[InstitutionEntry] = []
    for inst in INSTITUTION_DIRECTORY:
        if country_filter and country_filter != "all" and inst["country"].lower() != country_filter:
            continue
        if q:
            haystack = " ".join(
                [
                    inst["name"],
                    inst["abbreviation"],
                    inst["city"],
                    inst["district"],
                    inst["state"],
                    inst["country"],
                ]
            ).lower()
            if not all(token in haystack for token in q.split()):
                continue
        matched.append(inst)

    total = len(matched)
    page = matched[offset : offset + limit]
    return {
        "items": page,
        "total": total,
        "offset": offset,
        "limit": limit,
        "has_more": (offset + len(page)) < total,
        "provenance": DATASET_PROVENANCE,
    }


class DegreeOption(TypedDict):
    id: str
    label: str
    category: str
    specializations: List[str]


DEGREE_QUALIFICATION_CATALOG: List[DegreeOption] = [
    {
        "id": "btech-be",
        "label": "B.Tech / B.E. (Bachelor of Engineering / Technology)",
        "category": "Engineering & Technology",
        "specializations": [
            "Computer Science & Engineering",
            "Artificial Intelligence & Machine Learning",
            "Data Science & Engineering",
            "Information Technology",
            "Electronics & Communication Engineering",
            "Electrical & Electronics Engineering",
            "Mechanical Engineering",
            "Civil Engineering",
            "Cybersecurity",
            "Robotics & Automation",
        ],
    },
    {
        "id": "bsc",
        "label": "B.Sc. (Bachelor of Science)",
        "category": "Science",
        "specializations": [
            "Computer Science",
            "Data Science & Statistics",
            "Mathematics",
            "Physics",
            "Electronics",
            "Biotechnology",
            "Information Technology",
        ],
    },
    {
        "id": "bca",
        "label": "BCA (Bachelor of Computer Applications)",
        "category": "Computer Applications",
        "specializations": [
            "Software Development",
            "Cloud & Web Technologies",
            "Data Analytics",
            "Cybersecurity & Networking",
        ],
    },
    {
        "id": "bcom",
        "label": "B.Com. (Bachelor of Commerce)",
        "category": "Commerce & Finance",
        "specializations": [
            "Accounting & Finance",
            "Business Analytics",
            "Banking & FinTech",
            "Corporate Economics",
            "Taxation & Auditing",
        ],
    },
    {
        "id": "ba",
        "label": "B.A. (Bachelor of Arts)",
        "category": "Arts & Humanities",
        "specializations": [
            "Economics",
            "Psychology",
            "English & Communication",
            "Public Policy & Governance",
            "Digital Media & Design",
        ],
    },
    {
        "id": "bba-bms",
        "label": "BBA / BMS (Bachelor of Business Administration)",
        "category": "Management",
        "specializations": [
            "Business Analytics",
            "Marketing & Growth",
            "Finance",
            "Operations & Supply Chain",
            "Human Resources",
            "Entrepreneurship",
        ],
    },
    {
        "id": "diploma",
        "label": "Diploma / Polytechnic",
        "category": "Diploma",
        "specializations": [
            "Computer Engineering",
            "Information Technology",
            "Electronics & Embedded Systems",
            "Mechanical Engineering",
            "Electrical Engineering",
        ],
    },
    {
        "id": "mtech-me",
        "label": "M.Tech / M.E. (Master of Engineering / Technology)",
        "category": "Postgraduate Engineering",
        "specializations": [
            "Computer Science & Systems",
            "Artificial Intelligence",
            "Data Engineering",
            "VLSI & Embedded Systems",
            "Cloud & Distributed Systems",
            "Cybersecurity",
        ],
    },
    {
        "id": "msc",
        "label": "M.Sc. (Master of Science)",
        "category": "Postgraduate Science",
        "specializations": [
            "Computer Science",
            "Data Science & Analytics",
            "Applied Mathematics & Statistics",
            "Physics",
            "Bioinformatics",
        ],
    },
    {
        "id": "mca",
        "label": "MCA (Master of Computer Applications)",
        "category": "Postgraduate Computing",
        "specializations": [
            "Full-Stack Engineering",
            "AI & Machine Learning",
            "Cloud Computing",
            "Enterprise Software Systems",
        ],
    },
    {
        "id": "mba-pgdm",
        "label": "MBA / PGDM (Master of Business Administration)",
        "category": "Postgraduate Management",
        "specializations": [
            "Business Analytics & Strategy",
            "Product Management",
            "Finance & FinTech",
            "Operations & Consulting",
            "Marketing",
        ],
    },
    {
        "id": "phd-research",
        "label": "Ph.D. / Doctoral Research",
        "category": "Postgraduate Research",
        "specializations": [
            "Computer Science & AI",
            "Data Science",
            "Engineering Systems",
            "Applied Sciences",
        ],
    },
]
