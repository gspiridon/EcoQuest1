
import csv

from import_stations import (
    CSV_FILE,
    FIELDS,
    get_coordinates,
    import_stations
)


NEW_STATIONS = [
    {
        "osm_id": "node/13236285710",
        "name": "La Doi Pasi - Economu Cezarescu",
        "address": "Strada Economu Cezarescu 42, Bucharest",
        "sector": 6,
        "operator": "La Doi Pasi"
    },
    {
        "osm_id": "node/9990622878",
        "name": "Profi - Drajna",
        "address": "Strada Drajna 3A, Bucharest",
        "sector": 6,
        "operator": "Profi"
    },
    {
        "osm_id": "node/8727848532",
        "name": "Profi - Splaiul Independentei",
        "address": "Splaiul Independentei 313B, Bucharest",
        "sector": 6,
        "operator": "Profi"
    }
]


def expand_stations():

    existing_rows = []

    if CSV_FILE.exists():

        with CSV_FILE.open(
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            existing_rows = list(reader)

    existing_ids = {
        row["osm_id"]
        for row in existing_rows
    }

    added = 0

    print("Expanding Bucharest station dataset...")

    for station in NEW_STATIONS:

        if station["osm_id"] in existing_ids:

            print(
                f"Already exists: {station['name']}"
            )

            continue

        print(
            f"Downloading: {station['name']}"
        )

        try:

            latitude, longitude = get_coordinates(
                station["osm_id"]
            )

            row = station.copy()

            row["latitude"] = latitude
            row["longitude"] = longitude
            row["opening_hours"] = ""

            row["source"] = (
                "OpenStreetMap / EcoAtlas"
            )

            existing_rows.append(row)

            existing_ids.add(station["osm_id"])

            added += 1

            print("Coordinates found.")

        except Exception as error:

            print(f"Download failed: {error}")

    if added > 0:

        temporary_file = CSV_FILE.with_suffix(".tmp")

        with temporary_file.open(
            "w",
            encoding="utf-8",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=FIELDS
            )

            writer.writeheader()

            writer.writerows(existing_rows)

        temporary_file.replace(CSV_FILE)

    print()
    print(f"New stations added: {added}")
    print(f"Total CSV stations: {len(existing_rows)}")

    if existing_rows:

        import_stations()


if __name__ == "__main__":

    expand_stations()
