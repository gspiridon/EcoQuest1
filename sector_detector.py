
import json
import re

from pathlib import Path
from shapely.geometry import shape, Point


BASE_DIR = Path(__file__).resolve().parent

SECTORS_FILE = BASE_DIR / "bucharest_sectors.geojson"


def load_sectors():

    with SECTORS_FILE.open(
        "r",
        encoding="utf-8-sig"
    ) as file:

        data = json.load(file)

    sectors = {}

    for feature in data["features"]:

        properties = feature.get("properties", {})

        sector_number = None

        for key in ["sector", "name", "denumire", "label"]:

            value = str(properties.get(key, ""))

            match = re.search(
                r"sector(?:ul)?\s*([1-6])\b",
                value,
                re.IGNORECASE
            )

            if match:

                sector_number = int(match.group(1))

                break

            if value.strip() in ["1", "2", "3", "4", "5", "6"]:

                sector_number = int(value.strip())

                break

        if sector_number is None:

            continue

        geometry = shape(feature["geometry"])

        if not geometry.is_valid:

            geometry = geometry.buffer(0)

        if sector_number in sectors:

            sectors[sector_number] = (
                sectors[sector_number].union(geometry)
            )

        else:

            sectors[sector_number] = geometry

    if set(sectors) != set(range(1, 7)):

        raise ValueError(
            f"Expected 6 sectors, found {list(sectors)}"
        )

    return sectors


SECTORS = load_sectors()


def get_sector(latitude, longitude):

    point = Point(longitude, latitude)

    matches = [
        number
        for number, geometry in SECTORS.items()
        if geometry.covers(point)
    ]

    if len(matches) == 1:

        return matches[0]

    return None


if __name__ == "__main__":

    print("Bucharest sectors loaded successfully.")

    print("Available sectors:", sorted(SECTORS))

    print(
        "Test location:",
        get_sector(44.435, 26.047)
    )
