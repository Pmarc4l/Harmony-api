ITALIAN_PROVINCES = {
    "agrigento", "alessandria", "ancona", "arezzo", "ascoli piceno", "asti",
    "avellino", "bari", "barletta-andria-trani", "belluno", "benevento",
    "bergamo", "biella", "bologna", "bolzano", "brescia", "brindisi",
    "cagliari", "caltanissetta", "campobasso", "caserta", "catania",
    "catanzaro", "chieti", "como", "cosenza", "cremona", "crotone",
    "cuneo", "enna", "ferrara", "firenze", "foggia", "forlì-cesena",
    "frosinone", "genova", "gorizia", "grosseto", "imperia", "isernia",
    "l'aquila", "la spezia", "latina", "lecce", "lecco", "livorno",
    "lodi", "lucca", "macerata", "mantova", "massa-carrara", "matera",
    "messina", "milano", "modena", "monza e della brianza", "napoli",
    "novara", "nuoro", "oristano", "padova", "palermo", "parma",
    "pavia", "perugia", "pesaro e urbino", "pescara", "piacenza",
    "pisa", "pistoia", "pordenone", "potenza", "prato", "ragusa",
    "ravenna", "reggio calabria", "reggio emilia", "rieti", "rimini",
    "roma", "rovigo", "salerno", "sassari", "savona", "siena",
    "siracusa", "sondrio", "taranto", "teramo", "terni", "torino",
    "trapani", "trento", "treviso", "trieste", "udine", "varese",
    "venezia", "verbania-cusio-ossola", "vercelli", "verona", "vibo valentia", "vicenza", "viterbo"
}


def validate_province(value: str) -> str:
    cleaned = value.strip().lower()
    if cleaned in ITALIAN_PROVINCES:
        return cleaned.title()
    return value.strip().title()