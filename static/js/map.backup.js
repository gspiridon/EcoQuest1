
document.addEventListener("DOMContentLoaded", function () {

    const mapElement = document.getElementById("recyclingMap");
    const dataElement = document.getElementById("stationData");

    if (!mapElement || !dataElement) {
        return;
    }

    const stations = JSON.parse(dataElement.textContent);

    const searchInput = document.getElementById("stationSearch");
    const sectorFilter = document.getElementById("sectorFilter");
    const locationButton = document.getElementById("locationButton");
    const resetButton = document.getElementById("resetMapButton");

    const stationList = document.getElementById("stationList");
    const stationCount = document.getElementById("stationCount");
    const locationStatus = document.getElementById("locationStatus");
    const nearestDistance = document.getElementById("nearestDistance");


    const BUCHAREST_CENTER = [44.4268, 26.1025];
    const DEFAULT_ZOOM = 12;


    let userLocation = null;
    let userMarker = null;
    let accuracyCircle = null;
    let map = null;
    let stationLayer = null;

    let locationRequestId = 0;

    const markers = new Map();


    // INITIALIZE MAP

    if (typeof L !== "undefined") {

        map = L.map("recyclingMap").setView(
            BUCHAREST_CENTER,
            DEFAULT_ZOOM
        );

        L.tileLayer(
            "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            {
                maxZoom: 19,

                attribution:
                    '&copy; <a href="https://www.openstreetmap.org/copyright">' +
                    'OpenStreetMap</a> contributors'
            }
        ).addTo(map);

        stationLayer = L.layerGroup().addTo(map);

    } else {

        mapElement.textContent =
            "Map could not load. You can still browse the station list.";

    }


    // CREATE STATION ICON

    function createStationIcon() {

        return L.divIcon({

            className: "custom-map-marker",

            html: `
                <div class="recycling-marker">
                    <i class="fa-solid fa-recycle"></i>
                </div>
            `,

            iconSize: [36, 36],

            iconAnchor: [18, 36],

            popupAnchor: [0, -36]

        });

    }


    // CALCULATE DISTANCE - HAVERSINE FORMULA

    function calculateDistance(lat1, lon1, lat2, lon2) {

        const EARTH_RADIUS = 6371;

        function radians(degrees) {
            return degrees * Math.PI / 180;
        }

        const deltaLat = radians(lat2 - lat1);
        const deltaLon = radians(lon2 - lon1);

        const a =
            Math.sin(deltaLat / 2) ** 2 +

            Math.cos(radians(lat1)) *
            Math.cos(radians(lat2)) *

            Math.sin(deltaLon / 2) ** 2;

        const safeA = Math.min(1, Math.max(0, a));

        const c = 2 * Math.atan2(
            Math.sqrt(safeA),
            Math.sqrt(1 - safeA)
        );

        return EARTH_RADIUS * c;

    }


    function getDistance(station) {

        if (!userLocation) {
            return null;
        }

        return calculateDistance(
            userLocation.lat,
            userLocation.lng,
            station.latitude,
            station.longitude
        );

    }


    function formatDistance(distance) {

        if (distance === null) {
            return "—";
        }

        if (distance < 1) {

            return Math.round(distance * 1000) + " m";

        }

        return distance.toFixed(1) + " km";

    }


    // GOOGLE MAPS DIRECTIONS

    function getDirectionsUrl(station) {

        const destination =
            station.latitude + "," + station.longitude;

        const params = new URLSearchParams({
            api: "1",
            destination: destination
        });

        if (userLocation) {

            params.set(
                "origin",
                userLocation.lat + "," + userLocation.lng
            );

        }

        return "https://www.google.com/maps/dir/?" +
               params.toString();

    }


    // CREATE SAFE HTML ELEMENTS

    function createTextElement(tag, className, text) {

        const element = document.createElement(tag);

        element.className = className;

        element.textContent = text;

        return element;

    }


    function createDirectionsLink(station) {

        const link = createTextElement(
            "a",
            "btn-outline directions-link",
            "Get directions ↗"
        );

        link.href = getDirectionsUrl(station);

        link.target = "_blank";

        link.rel = "noopener noreferrer";

        return link;

    }


    // MAP POPUP

    function createPopup(station) {

        const popup = document.createElement("div");

        popup.className = "station-popup";

        popup.appendChild(
            createTextElement(
                "h3",
                "popup-title",
                station.name
            )
        );

        popup.appendChild(
            createTextElement(
                "p",
                "popup-address",
                station.address
            )
        );

        if (station.operator) {

            popup.appendChild(
                createTextElement(
                    "p",
                    "popup-operator",
                    "Operator: " + station.operator
                )
            );

        }

        if (station.opening_hours) {

            popup.appendChild(
                createTextElement(
                    "p",
                    "popup-hours",
                    "Listed hours: " + station.opening_hours
                )
            );

        }

        popup.appendChild(
            createTextElement(
                "p",
                "popup-source",
                "SGR status: unverified"
            )
        );

        if (userLocation) {

            popup.appendChild(
                createTextElement(
                    "p",
                    "popup-distance",
                    formatDistance(getDistance(station)) +
                    " away (straight line)"
                )
            );

        }

        popup.appendChild(
            createDirectionsLink(station)
        );

        return popup;

    }


    // DISPLAY MAP MARKERS

    function renderMarkers(filteredStations) {

        if (!map) {
            return;
        }

        stationLayer.clearLayers();

        markers.clear();

        filteredStations.forEach(function (station) {

            const marker = L.marker(
                [
                    station.latitude,
                    station.longitude
                ],
                {
                    icon: createStationIcon(),
                    title: station.name,
                    alt: station.name
                }
            );

            marker.bindPopup(createPopup(station));

            marker.addTo(stationLayer);

            markers.set(station.id, marker);

        });

    }


    // DISPLAY STATION LIST

    function renderStationList(filteredStations) {

        stationList.replaceChildren();

        stationCount.textContent =
            filteredStations.length + " locations found";

        if (filteredStations.length === 0) {

            const empty = createTextElement(
                "div",
                "station-empty",
                stations.length === 0
                    ? "No stations imported yet."
                    : "No stations match your search."
            );

            stationList.appendChild(empty);

            return;

        }

        filteredStations.forEach(function (station) {

            const card = document.createElement("article");

            card.className = "station-item";

            const icon = document.createElement("div");

            icon.className = "station-item-icon";

            icon.innerHTML =
                '<i class="fa-solid fa-recycle"></i>';

            const info = document.createElement("div");

            info.className = "station-item-info";

            info.appendChild(
                createTextElement(
                    "h3",
                    "station-name",
                    station.name
                )
            );

            info.appendChild(
                createTextElement(
                    "p",
                    "station-address",
                    station.address
                )
            );

            info.appendChild(
                createTextElement(
                    "small",
                    "station-sector",
                    station.sector
                        ? "Sector " + station.sector
                        : "Sector unavailable"
                )
            );

            const topRow = document.createElement("div");

            topRow.className = "station-item-top";

            topRow.append(icon, info);

            card.appendChild(topRow);

            const details = document.createElement("div");

            details.className = "station-details";

            details.appendChild(
                createTextElement(
                    "span",
                    "station-status",
                    "Unverified"
                )
            );

            if (userLocation) {

                details.appendChild(
                    createTextElement(
                        "span",
                        "station-distance",
                        formatDistance(getDistance(station))
                    )
                );

            }

            card.appendChild(details);

            const actions = document.createElement("div");

            actions.className = "station-actions";

            if (map) {

                const viewButton = createTextElement(
                    "button",
                    "btn-primary",
                    "View on map"
                );

                viewButton.type = "button";

                viewButton.addEventListener(
                    "click",
                    function () {

                        map.setView(
                            [
                                station.latitude,
                                station.longitude
                            ],
                            17
                        );

                        const marker = markers.get(station.id);

                        if (marker) {
                            marker.openPopup();
                        }

                        mapElement.scrollIntoView({
                            behavior: "smooth",
                            block: "nearest"
                        });

                    }
                );

                actions.appendChild(viewButton);

            }

            actions.appendChild(
                createDirectionsLink(station)
            );

            card.appendChild(actions);

            stationList.appendChild(card);

        });

    }


    // UPDATE NEAREST STATION

    function updateNearestStation() {

        if (!userLocation || stations.length === 0) {

            nearestDistance.textContent = "—";

            return;

        }

        const distances = stations.map(getDistance);

        const nearest = Math.min(...distances);

        nearestDistance.textContent =
            formatDistance(nearest);

    }


    // SEARCH AND FILTER

    function normalizeText(text) {

        return String(text || "")
            .normalize("NFD")
            .replace(/[\u0300-\u036f]/g, "")
            .toLowerCase()
            .trim();

    }


    function applyFilters() {

        const searchTerm = normalizeText(
            searchInput.value
        );

        const selectedSector = sectorFilter.value;

        let filteredStations = stations.filter(
            function (station) {

                const searchableText = normalizeText(
                    [
                        station.name,
                        station.address,
                        station.operator,
                        station.sector
                            ? "Sector " + station.sector
                            : ""
                    ].join(" ")
                );

                const matchesSearch =
                    searchableText.includes(searchTerm);

                const matchesSector =
                    selectedSector === "all" ||

                    (
                        selectedSector === "unknown" &&
                        station.sector === null
                    ) ||

                    String(station.sector) === selectedSector;

                return matchesSearch && matchesSector;

            }
        );

        if (userLocation) {

            filteredStations.sort(function (a, b) {

                return getDistance(a) - getDistance(b);

            });

        }

        renderMarkers(filteredStations);

        renderStationList(filteredStations);

        updateNearestStation();

        return filteredStations;

    }


    // USER GEOLOCATION

    locationButton.addEventListener("click", function () {

        if (!navigator.geolocation) {

            locationStatus.textContent =
                "Geolocation is not supported by your browser.";

            return;

        }

        if (!window.isSecureContext) {

            locationStatus.textContent =
                "Geolocation requires HTTPS or localhost.";

            return;

        }

        const requestId = ++locationRequestId;

        locationStatus.textContent =
            "Finding your location...";

        locationButton.disabled = true;

        navigator.geolocation.getCurrentPosition(

            function (position) {

                if (requestId !== locationRequestId) {
                    return;
                }

                userLocation = {

                    lat: position.coords.latitude,

                    lng: position.coords.longitude

                };

                if (map) {

                    if (userMarker) {
                        map.removeLayer(userMarker);
                    }

                    if (accuracyCircle) {
                        map.removeLayer(accuracyCircle);
                    }

                    userMarker = L.circleMarker(
                        [userLocation.lat, userLocation.lng],
                        {
                            radius: 9,
                            color: "#ffffff",
                            weight: 3,
                            fillColor: "#2563eb",
                            fillOpacity: 1
                        }
                    ).addTo(map);

                    userMarker.bindPopup("Your location");

                    accuracyCircle = L.circle(
                        [userLocation.lat, userLocation.lng],
                        {
                            radius: position.coords.accuracy,
                            color: "#2563eb",
                            weight: 1,
                            fillOpacity: 0.1
                        }
                    ).addTo(map);

                }

                locationStatus.textContent =
                    "Location found. Approximate accuracy: " +
                    Math.round(position.coords.accuracy) +
                    " m. Results sorted by distance.";

                locationButton.disabled = false;

                const filtered = applyFilters();

                const outsideCity = calculateDistance(
                    userLocation.lat,
                    userLocation.lng,
                    BUCHAREST_CENTER[0],
                    BUCHAREST_CENTER[1]
                ) > 30;

                if (outsideCity) {

                    locationStatus.textContent =
                        "You are outside the Bucharest area. " +
                        "Distances refer to Bucharest stations.";

                    if (map) {

                        map.setView(
                            BUCHAREST_CENTER,
                            DEFAULT_ZOOM
                        );

                    }

                } else if (map) {

                    const bounds = L.latLngBounds([
                        [
                            userLocation.lat,
                            userLocation.lng
                        ]
                    ]);

                    if (filtered.length > 0) {

                        bounds.extend([
                            filtered[0].latitude,
                            filtered[0].longitude
                        ]);

                    }

                    map.fitBounds(bounds, {
                        padding: [40, 40],
                        maxZoom: 15
                    });

                }

            },

            function (error) {

                if (requestId !== locationRequestId) {
                    return;
                }

                if (error.code === 1) {

                    locationStatus.textContent =
                        "Location permission denied.";

                } else if (error.code === 2) {

                    locationStatus.textContent =
                        "Your location could not be determined.";

                } else {

                    locationStatus.textContent =
                        "Location request timed out.";

                }

                locationButton.disabled = false;

            },

            {
                enableHighAccuracy: false,
                timeout: 20000,
                maximumAge: 0
            }

        );

    });


    // RESET MAP

    resetButton.addEventListener("click", function () {

        locationRequestId++;

        searchInput.value = "";

        sectorFilter.value = "all";

        userLocation = null;

        locationButton.disabled = false;

        locationStatus.textContent = "";

        if (map) {

            if (userMarker) {

                map.removeLayer(userMarker);

                userMarker = null;

            }

            if (accuracyCircle) {

                map.removeLayer(accuracyCircle);

                accuracyCircle = null;

            }

            map.setView(
                BUCHAREST_CENTER,
                DEFAULT_ZOOM
            );

        }

        applyFilters();

    });


    // FILTER EVENTS

    searchInput.addEventListener(
        "input",
        applyFilters
    );

    sectorFilter.addEventListener(
        "change",
        applyFilters
    );


    // INITIAL RENDER

applyFilters();

if (map && stations.length > 0) {

    const bounds = L.latLngBounds(
        stations.map(station => [
            station.latitude,
            station.longitude
        ])
    );

    map.fitBounds(bounds, {
        padding: [40, 40],
        maxZoom: 14
    });

}

});