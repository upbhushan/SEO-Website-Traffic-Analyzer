"""Settings: report types, keyword rules and thresholds."""

METRICS = ["clicks", "impressions", "ctr", "position"]

# First column header in the GSC export -> report type.
REPORT_TYPES = {
    "date": "dates",
    "top pages": "pages",
    "page": "pages",
    "top queries": "queries",
    "query": "queries",
}

# Keyword group rules, checked top to bottom: the first match wins.
# Edit these words to suit your own site.
KEYWORD_GROUPS = {
    "Price": ["price", "prices", "rate", "rates", "cost", "cheap", "cheapest"],
    "Supplier": [
        "supplier",
        "suppliers",
        "manufacturer",
        "manufacturers",
        "dealer",
        "dealers",
        "wholesale",
        "wholesaler",
        "exporter",
    ],
    "Local": [
        "near me",
        "delhi",
        "mumbai",
        "pune",
        "chennai",
        "bangalore",
        "kolkata",
        "hyderabad",
        "ahmedabad",
    ],
    "Informational": ["how", "what", "why", "which", "types", "uses", "vs", "meaning", "guide"],
}

# CTR falls smaller than this (percentage points) are treated as noise.
MIN_CTR_FALL = 0.1

TRACKING_PARAMS = {"gclid", "fbclid", "msclkid"}


# Upload limits, so a damaged or hostile ZIP cannot exhaust memory.
MAX_ZIP_FILES = 50
MAX_UNZIPPED_BYTES = 50 * 1024 * 1024
