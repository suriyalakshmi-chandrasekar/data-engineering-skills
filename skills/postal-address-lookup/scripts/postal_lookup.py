"""Check city, state and postal code against a GeoNames postal code file.

Data: https://download.geonames.org/export/zip/ (CC BY 4.0, credit GeoNames).
python postal_lookup.py ../examples/sample_postal.txt US "Lakeview" NA 10001
"""
import csv
import re
import sys
import unicodedata
from collections import defaultdict

FIELDS = ["country", "postal", "place", "state_name", "state"]  # first 5 of 12 tab-separated columns


def norm(text):
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).casefold()
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    text = re.sub(r"\bsaint\b", "st", text)
    text = re.sub(r"\bfort\b", "ft", text)
    return re.sub(r"\s+", " ", text).strip()


def norm_postal(country, postal):
    postal = re.sub(r"[^A-Za-z0-9]", "", postal or "").upper()
    if country == "US":
        # Spreadsheets drop leading zeros, and ZIP+4 is more than we need.
        return postal.zfill(5)[:5] if postal else ""
    if country == "CA":
        return postal[:3]  # the standard GeoNames CA file holds the first three characters
    return postal


class PostalLookup:
    def __init__(self, lines):
        self.by_postal, self.by_city = defaultdict(set), defaultdict(set)
        for rec in csv.reader(lines, delimiter="\t", quoting=csv.QUOTE_NONE):
            if len(rec) < 5:
                continue
            r = dict(zip(FIELDS, rec))
            country, postal = r["country"], norm_postal(r["country"], r["postal"])
            self.by_postal[country, postal].add((norm(r["place"]), r["state"]))
            self.by_city[country, norm(r["place"]), r["state"]].add(postal)

    def postals(self, country, city, state):
        return sorted(self.by_city.get((country, norm(city), state.strip().upper()), []))

    def check(self, country, city, state, postal):
        country, state = country.strip().upper(), state.strip().upper()
        places = self.by_postal.get((country, norm_postal(country, postal)))
        if not places:
            return "unknown postal code"
        if (norm(city), state) in places:
            return "ok"
        if state not in {s for _, s in places}:
            return "postal code is in another state"
        if self.postals(country, city, state):
            return "city and postal code do not match"
        return "unknown city name for this state"


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8", newline="") as f:
        print(PostalLookup(f).check(*sys.argv[2:6]))
