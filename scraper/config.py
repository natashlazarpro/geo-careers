"""Settings for the GeoCareers job agent."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WORKBOOK = DATA_DIR / "gis_employers.xlsx"      # input AND output (rows are added/filled, never deleted)
JOBS_FILE = DATA_DIR / "jobs.json"
GEOJSON_FILE = DATA_DIR / "companies.geojson"
GPKG_FILE = DATA_DIR / "companies.gpkg"
MAP_JSON_FILE = DATA_DIR / "companies.json"      # what the website loads (via the data-schield Worker)
AGENT_CACHE = DATA_DIR / "agent_cache.json"

# Top 10 German cities: name used in searches -> (sheet name, centre lat, lon)
CITIES = {
    "Berlin": ("berlin", 52.5200, 13.4050),
    "Hamburg": ("hamburg", 53.5511, 9.9937),
    "München": ("munich", 48.1351, 11.5820),
    "Köln": ("cologne", 50.9375, 6.9603),
    "Frankfurt am Main": ("frankfurt", 50.1109, 8.6821),
    "Stuttgart": ("stuttgart", 48.7758, 9.1829),
    "Düsseldorf": ("dusseldorf", 51.2277, 6.7735),
    "Leipzig": ("leipzig", 51.3397, 12.3731),
    "Dortmund": ("dortmund", 51.5136, 7.4653),
    "Essen": ("essen", 51.4556, 7.0116),
    # GIS hubs (added Nov 2026)
    "Potsdam": ("potsdam", 52.3906, 13.0645),
    "Bonn": ("bonn", 50.7374, 7.0982),
    "Karlsruhe": ("karlsruhe", 49.0069, 8.4037),
    "Darmstadt": ("darmstadt", 49.8728, 8.6512),
    "Dresden": ("dresden", 51.0504, 13.7373),
    "Hannover": ("hannover", 52.3759, 9.7320),
    "Bremen": ("bremen", 53.0793, 8.8017),
    "Münster": ("muenster", 51.9607, 7.6261),
    "Freiburg im Breisgau": ("freiburg", 47.9990, 7.8421),
    "Kiel": ("kiel", 54.3233, 10.1228),
}
# German cities: the job sources (Arbeitsagentur, LinkedIn) search only these
JOB_CITIES = list(CITIES)
CITY_COUNTRY = {c: "Germany" for c in CITIES}

# Other European cities (added Dec 2026): employers come from research, not from job boards
INTERNATIONAL = {
    "Vienna": ("vienna", 48.2082, 16.3738, "Austria"),
    "Graz": ("graz", 47.0707, 15.4395, "Austria"),
    "Linz": ("linz", 48.3069, 14.2858, "Austria"),
    "Salzburg": ("salzburg", 47.8095, 13.0550, "Austria"),
    "Innsbruck": ("innsbruck", 47.2692, 11.4041, "Austria"),
    "Zurich": ("zurich", 47.3769, 8.5417, "Switzerland"),
    "Geneva": ("geneva", 46.2044, 6.1432, "Switzerland"),
    "Basel": ("basel", 47.5596, 7.5886, "Switzerland"),
    "Lausanne": ("lausanne", 46.5197, 6.6323, "Switzerland"),
    "Bern": ("bern", 46.9480, 7.4474, "Switzerland"),
    "Madrid": ("madrid", 40.4168, -3.7038, "Spain"),
    "Barcelona": ("barcelona", 41.3874, 2.1686, "Spain"),
    "Lisbon": ("lisbon", 38.7223, -9.1393, "Portugal"),
    "London": ("london", 51.5072, -0.1276, "United Kingdom"),
    "Bristol": ("bristol", 51.4545, -2.5879, "United Kingdom"),
    "Amsterdam": ("amsterdam", 52.3676, 4.9041, "Netherlands"),
    "Paris": ("paris", 48.8566, 2.3522, "France"),
    "Belgrade": ("belgrade", 44.7866, 20.4489, "Serbia"),
    "Tbilisi": ("tbilisi", 41.7151, 44.8271, "Georgia"),
}
for _c, (_sheet, _lat, _lon, _country) in INTERNATIONAL.items():
    CITIES[_c] = (_sheet, _lat, _lon)
    CITY_COUNTRY[_c] = _country
# digits of a postcode, to restore leading zeros Excel drops (None = keep as written, e.g. UK / NL / PT)
POSTAL_DIGITS = {"Germany": 5, "Austria": 4, "Switzerland": 4, "Spain": 5, "France": 5, "Serbia": 5, "Georgia": 4}

CITY_ALIASES = {"munich": "München", "cologne": "Köln", "frankfurt": "Frankfurt am Main",
                "dusseldorf": "Düsseldorf", "duesseldorf": "Düsseldorf", "hanover": "Hannover",
                "munster": "Münster", "muenster": "Münster", "freiburg": "Freiburg im Breisgau",
                "wien": "Vienna", "zürich": "Zurich", "zuerich": "Zurich", "genf": "Geneva", "genève": "Geneva",
                "geneve": "Geneva", "lissabon": "Lisbon", "lisboa": "Lisbon", "belgrad": "Belgrade", "beograd": "Belgrade",
                "tiflis": "Tbilisi", "basel-stadt": "Basel"}
CITY_RADIUS_KM = 25

# Columns of the employer table, in order (same as Natasha's workbook)
COLUMNS = ["id", "c_name", "c_url", "adress", "postal_code", "city", "sector", "g_role", "g_stack",
           "size", "kp_url", "kununu_url", "kununu_rate", "li_url", "eng", "de", "sprach",
           # rating page (kununu, or Glassdoor outside German-speaking countries) and the description in the local language
           "rate_url", "rate", "desc_lang", "desc_local"]
# Extra columns the agent maintains to the right
EXTRA_COLUMNS = ["lat", "lon", "open_jobs", "job_titles", "job_links", "first_seen", "last_seen", "source", "agent_check", "agent_notes"]

# Allowed values (from the "Reference Lists" sheet)
SIZES = ["1-10", "11-50", "51-200", "201-500", "500+"]
G_ROLES = ["Core product", "Dedicated team", "Side tool"]
SECTORS = ["Renewable Energy", "Development & Social", "Climate", "Surveying & Geodesy",
           "Environment & Conservation", "GIS", "Geoinformatics", "Remote Sensing", "Hydrology", "Geology",
           "Transport Planning", "Urban & Spatial Planning", "Other"]   # = scraper/branchen.py
LANGS = ["DE", "ENG", "DE/ENG"]
# language codes for sprach; several are joined with "/" (e.g. "FR/ENG")
LANG_CODES = ["DE", "ENG", "FR", "IT", "ES", "CA", "PT", "NL", "SR", "KA"]

# --- Bundesagentur für Arbeit (free) ---------------------------------------
BA_SEARCH_TERMS = ["GIS", "Geoinformatik", "Geodaten", "ArcGIS", "QGIS", "Kartographie"]
BA_DAYS_BACK = 30
BA_PAGE_SIZE = 100

# --- SocialCrawl (LinkedIn jobs; 10 credits per page) ----------------------
SOCIALCRAWL_API_KEY = os.environ.get("SOCIALCRAWL_API_KEY", "")
SOCIALCRAWL_QUERY = "GIS"
SOCIALCRAWL_DATE_POSTED = "month"         # month | week | day
SOCIALCRAWL_PAGES_PER_CITY = 1
SOCIALCRAWL_MAX_CREDITS = int(os.environ.get("SOCIALCRAWL_MAX_CREDITS", "100"))

# --- Research agent (Claude API with web search) ---------------------------
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
AGENT_MODEL = os.environ.get("AGENT_MODEL", "claude-sonnet-5-5")
AGENT_MAX_COMPANIES = int(os.environ.get("AGENT_MAX_COMPANIES", "40"))   # per run, cost guard
AGENT_MAX_SEARCHES = 8                   # web searches per company ($10 per 1,000)
AGENT_MAX_FETCHES = 6                    # page fetches per company (token cost only)

EXPIRY_DAYS = {"ba": 3, "linkedin": 14}

RELEVANCE_KEYWORDS = [
    "gis", "geoinform", "geodat", "geospatial", "geo-", "geodät", "arcgis", "qgis",
    "kartograph", "cartograph", "fernerkundung", "remote sensing", "spatial",
    "vermess", "geomatik", "geomatics", "mapping", "geodata", "geoinformation", "postgis",
]

USER_AGENT = "GeoCareers-job-map/1.0 (+https://natashlazarpro.github.io/gis-jobs-berlin)"
