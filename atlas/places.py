"""Turn a written place into a jurisdiction code. An unclear place stays unknown; it is never guessed."""
from __future__ import annotations

import re

from .names import plain

STATES = dict(x.split(":") for x in (
    "AL:Alabama AK:Alaska AZ:Arizona AR:Arkansas CA:California CO:Colorado CT:Connecticut DE:Delaware FL:Florida GA:Georgia "
    "HI:Hawaii ID:Idaho IL:Illinois IN:Indiana IA:Iowa KS:Kansas KY:Kentucky LA:Louisiana ME:Maine MD:Maryland "
    "MA:Massachusetts MI:Michigan MN:Minnesota MS:Mississippi MO:Missouri MT:Montana NE:Nebraska NV:Nevada "
    "NH:New_Hampshire NJ:New_Jersey NM:New_Mexico NY:New_York NC:North_Carolina ND:North_Dakota OH:Ohio "
    "OK:Oklahoma OR:Oregon PA:Pennsylvania RI:Rhode_Island SC:South_Carolina SD:South_Dakota TN:Tennessee "
    "TX:Texas UT:Utah VT:Vermont VA:Virginia WA:Washington WV:West_Virginia WI:Wisconsin WY:Wyoming").split())
STATE_BY_NAME = {v.replace("_", " ").lower(): k for k, v in STATES.items()}
STATE_BY_NAME["district of columbia"] = "DC"
CITIES = {"brooklyn": "US-NY", "manhattan": "US-NY", "new york city": "US-NY", "queens": "US-NY",
          "bronx": "US-NY", "staten island": "US-NY", "chicago": "US-IL", "philadelphia": "US-PA",
          "los angeles": "US-CA", "san francisco": "US-CA", "london": "GB-ENG"}
COUNTRIES = {
    "US": "united states|united states of america|usa|u.s.a.|us|u.s.", "GB-ENG": "england", "GB-WLS": "wales",
    "GB-SCT": "scotland", "GB-NIR": "northern ireland", "IE": "ireland|irish free state|republic of ireland|eire",
    "CA": "canada|ontario|quebec|manitoba|saskatchewan|alberta|nova scotia|new brunswick|british columbia|newfoundland|prince edward island",
    "DE": "germany|deutschland|prussia|bavaria|bayern|saxony|hesse|baden|wurttemberg|preussen",
    "ES": "spain|espana", "FR": "france", "IT": "italy|italia", "NL": "netherlands|holland|nederland",
    "MX": "mexico", "CU": "cuba", "VE": "venezuela", "PL": "poland|polska", "AT": "austria", "CZ": "czechia|bohemia|moravia",
    "HU": "hungary", "SE": "sweden", "NO": "norway", "DK": "denmark", "PT": "portugal", "BE": "belgium",
    "AU": "australia|new south wales|victoria, australia|queensland|south australia|tasmania", "NZ": "new zealand",
    "PR": "puerto rico", "UA": "ukraine", "LT": "lithuania", "RU": "russia", "CH": "switzerland"}
BY_COUNTRY = {n: c for c, names in COUNTRIES.items() for n in names.split("|")}


def region(place: str) -> str | None:
    parts = [re.sub(r"\s+", " ", plain(x)).strip().lower() for x in (place or "").split(",") if x.strip()]
    if not parts:
        return None
    country = BY_COUNTRY.get(parts[-1])
    rest = parts[:-1] if country else parts
    if country and country != "US":
        return country
    for i, x in enumerate(reversed(rest)):
        # 'Georgia' counts as the state only when the country is written; it may be Tbilisi
        if x in STATE_BY_NAME and (x != "georgia" or country):
            return f"US-{STATE_BY_NAME[x]}"
        if x.upper() in STATES and i == 0 and (country or len(parts) > 1):
            return f"US-{x.upper()}"
    for x in rest:
        if x in CITIES and (country in (None, "US")) and len(parts) == 1 or (x in CITIES and country == "US"):
            return CITIES[x]
    return country


def covers(rule_where: list[str], code: str | None) -> bool:
    if "*" in rule_where:
        return True
    return bool(code) and any(code == w or code.startswith(w + "-") for w in rule_where)
