
document.addEventListener("DOMContentLoaded", function () {

    // ==========================================
    // CONFIGURATION
    // ==========================================

    const BUCHAREST_CENTER = [44.4268, 26.1025];

    const DEFAULT_ZOOM = 12;

    const PAGE_SIZE = 30;

    const mapElement = document.getElementById("recyclingMap");

    const stationData = document.getElementById("stationData");

    const stationSearch = document.getElementById("stationSearch");

    const sectorFilter = document.getElementById("sectorFilter");

    const returnTypeFilter = document.getElementById("returnTypeFilter");

    const radiusFilter = document.getElementById("radiusFilter");

    const sortFilter = document.getElementById("sortFilter");

    const locationButton = document.getElementById("locationButton");

    const pickLocationButton = document.getElementById("pickLocationButton");

    const resetMapButton = document.getElementById("resetMapButton");

    const loadMoreButton = document.getElementById("loadMoreButton");

    const locationStatus = document.getElementById("locationStatus");

    const stationList = document.getElementById("stationList");

    const stationCount = document.getElementById("stationCount");

    const nearestDistance = document.getElementById("nearestDistance");


    if (!mapElement || !stationData) {
        return;
    }


    // ==========================================
    // LOAD STATION DATA
    // ==========================================

    let stations = [];

    try {

        const rawData = JSON.parse(stationData.textContent);

        stations = rawData

            .filter(station =>

                station.latitude !== null

                && station.longitude !== null

                && station.latitude !== ""

                && station.longitude !== ""

                && Number.isFinite(Number(station.latitude))

                && Number.isFinite(Number(station.longitude))

            )

            .map(station => ({

                ...station,

                latitude: Number(station.latitude),

                longitude: Number(station.longitude),

                return_type: String(
                    station.return_type || "UNKNOWN"
                ).toUpperCase().trim()

            }))

            .filter(station =>

                Math.abs(station.latitude) <= 90

                && Math.abs(station.longitude) <= 180

            );

    } catch (error) {

        locationStatus.textContent =
            "Could not load recycling point data.";

        locationStatus.className = "map-status error";

        console.error(error);

        return;

    }


    // ==========================================
    // APPLICATION STATE
    // ==========================================

    let referenceLocation = null;

    let referenceMarker = null;

    let radiusCircle = null;

    let accuracyCircle = null;

    let filteredStations = [];

    let visibleCount = PAGE_SIZE;

    let pickingLocation = false;

    let locationRequestId = 0;

    let searchTimer = null;

    const markerIndex = new Map();


    // ==========================================
    // MAP INITIALIZATION
    // ==========================================

    if (typeof L === "undefined") {

        locationStatus.textContent =
            "Map library could not load. Check your internet connection.";

        locationStatus.className = "map-status error";

        return;

    }


    const map = L.map("recyclingMap", {

        minZoom: 5,

        maxZoom: 19

    }).setView(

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


    // Use normal markers if clustering fails to load.

    const clusteringAvailable =
        typeof L.markerClusterGroup === "function";


    const markerLayer = clusteringAvailable

        ? L.markerClusterGroup({

            maxClusterRadius: 60,

            showCoverageOnHover: false,

            zoomToBoundsOnClick: true,

            spiderfyOnMaxZoom: true,

            animate: false,

            removeOutsideVisibleBounds: true,

            iconCreateFunction: function (cluster) {

                return L.divIcon({

                    html:

                        '<div class="eco-cluster">' +

                        cluster.getChildCount() +

                        '</div>',

                    className: "eco-cluster-wrapper",

                    iconSize: [48, 48],

                    iconAnchor: [24, 24]

                });

            }

        })

        : L.layerGroup();


    markerLayer.addTo(map);


    // ==========================================
    // TEXT AND DOM HELPERS
    // ==========================================

    function normalizeText(value) {

        return String(value || "")

            .toLowerCase()

            .normalize("NFD")

            .replace(/[\u0300-\u036f]/g, "")

            .trim();

    }


    function createElement(tag, className, text) {

        const element = document.createElement(tag);

        if (className) {

            element.className = className;

        }

        if (text !== undefined) {

            element.textContent = text;

        }

        return element;

    }


    function createIcon(iconName) {

        const icon = document.createElement("i");

        icon.className = "fa-solid fa-" + iconName;

        icon.setAttribute("aria-hidden", "true");

        return icon;

    }


    function setStatus(message, type = "") {

        locationStatus.textContent = message;

        locationStatus.className =
            "map-status" + (type ? " " + type : "");

    }


    // ==========================================
    // RETURN TYPE INFORMATION
    // ==========================================

    
    function getReturnType(station) {

        if (station.return_type === "RVM") {

            return {

                key: "RVM",

                label: station.return_label || "Automatic (RVM)",

                className: "automatic",

                icon: "recycle"

            };

        }


        if (station.return_type === "MANUAL") {

            return {

                key: "MANUAL",

                label: station.return_label || "Manual Return",

                className: "manual",

                icon: "store"

            };

        }


        return {

            key: "UNKNOWN",

            label: station.return_label || "Unconfirmed Type",

            className: "unknown",

            icon: "question"

        };

    }


    // ==========================================
    // DISTANCE CALCULATION
    // ==========================================

    function getDistance(lat1, lon1, lat2, lon2) {

        const EARTH_RADIUS = 6371;

        const radians = value =>
            value * Math.PI / 180;

        const dLat = radians(lat2 - lat1);

        const dLon = radians(lon2 - lon1);


        const a =

            Math.sin(dLat / 2) ** 2

            +

            Math.cos(radians(lat1))

            * Math.cos(radians(lat2))

            * Math.sin(dLon / 2) ** 2;


        return EARTH_RADIUS * 2 * Math.atan2(

            Math.sqrt(Math.min(1, a)),

            Math.sqrt(Math.max(0, 1 - a))

        );

    }


    function formatDistance(distance) {

        if (!Number.isFinite(distance)) {

            return "—";

        }

        if (distance < 1) {

            return Math.round(distance * 1000) + " m";

        }

        return distance.toFixed(1) + " km";

    }


    function getStationDistance(station) {

        if (!referenceLocation) {

            return null;

        }

        return getDistance(

            referenceLocation.latitude,

            referenceLocation.longitude,

            station.latitude,

            station.longitude

        );

    }


    // ==========================================
    // GOOGLE MAPS DIRECTIONS
    // ==========================================

    function createDirectionsLink(station) {

        const params = new URLSearchParams({

            api: "1",

            destination:

                station.latitude + "," + station.longitude

        });


        if (referenceLocation) {

            params.set(

                "origin",

                referenceLocation.latitude + "," +

                referenceLocation.longitude

            );

        }


        const link = createElement(

            "a",

            "map-button secondary"

        );


        link.href =

            "https://www.google.com/maps/dir/?" +

            params.toString();

        link.target = "_blank";

        link.rel = "noopener noreferrer";

        link.append(

            createIcon("route"),

            document.createTextNode("Directions")

        );

        return link;

    }


    // ==========================================
    // MAP MARKERS
    // ==========================================

    function createMarkerIcon(station) {

        const type = getReturnType(station);

        return L.divIcon({

            html:

                '<div class="eco-map-marker ' +

                type.className +

                '">' +

                '<i class="fa-solid fa-' +

                type.icon +

                '"></i></div>',

            className: "eco-marker-wrapper",

            iconSize: [34, 34],

            iconAnchor: [17, 34],

            popupAnchor: [0, -30]

        });

    }


    function createPopup(station) {

        const type = getReturnType(station);

        const popup = createElement(

            "div",

            "station-popup"

        );

        popup.appendChild(

            createElement(

                "h3",

                "",

                station.name || "SGR Return Point"

            )

        );


        popup.appendChild(

            createElement(

                "p",

                "",

                station.address || "Address unavailable"

            )

        );


        popup.appendChild(

            createElement(

                "p",

                "",

                "Return type: " + type.label

            )

        );


        popup.appendChild(

            createElement(

                "p",

                "",

                station.sector

                    ? "Sector " + station.sector

                    : "Unknown sector"

            )

        );


        if (station.operator) {

            popup.appendChild(

                createElement(

                    "p",

                    "",

                    "Operator: " + station.operator

                )

            );

        }


        popup.appendChild(

            createElement(

                "p",

                "",

                "Opening hours: " +

                (station.opening_hours || "Not available")

            )

        );


        popup.appendChild(

            createElement(

                "p",

                "",

                "Source: " + (station.source || "Unknown")

            )

        );


        popup.appendChild(

            createElement(

                "p",

                "",

                "Public access and current availability not verified."

            )

        );


        if (referenceLocation) {

            popup.appendChild(

                createElement(

                    "p",

                    "",

                    "Distance: " +

                    formatDistance(station.distance)

                )

            );

        }


        popup.appendChild(

            createDirectionsLink(station)

        );

        return popup;

    }


    function renderMarkers() {

        markerLayer.clearLayers();

        markerIndex.clear();


        const markers = filteredStations.map(station => {

            const marker = L.marker(

                [station.latitude, station.longitude],

                {

                    icon: createMarkerIcon(station),

                    title: station.name || "SGR Return Point"

                }

            );


            marker.bindPopup(

                () => createPopup(station)

            );


            markerIndex.set(

                station.id,

                marker

            );

            return marker;

        });


        if (clusteringAvailable) {

            markerLayer.addLayers(markers);

        } else {

            markers.forEach(marker =>

                markerLayer.addLayer(marker)

            );

        }

    }


    function focusStation(station) {

        const marker = markerIndex.get(station.id);

        if (!marker) {

            return;

        }


        mapElement.scrollIntoView({

            behavior: "auto",

            block: "nearest"

        });


        map.invalidateSize();


        map.setView(

            [station.latitude, station.longitude],

            Math.max(map.getZoom(), 17)

        );


        if (clusteringAvailable) {

            markerLayer.zoomToShowLayer(

                marker,

                function () {

                    if (markerLayer.hasLayer(marker)) {

                        marker.openPopup();

                    }

                }

            );

        } else {

            marker.openPopup();

        }

    }


    // ==========================================
    // RESULTS LIST
    // ==========================================

    function createStationCard(station) {

        const type = getReturnType(station);


        const card = createElement(

            "article",

            "station-item"

        );


        const heading = createElement(

            "div",

            "station-item-heading"

        );


        const icon = createElement(

            "div",

            "station-item-icon " + type.className

        );

        icon.appendChild(createIcon(type.icon));


        const info = createElement(

            "div",

            "station-item-info"

        );


        info.appendChild(

            createElement(

                "h3",

                "",

                station.name || "SGR Return Point"

            )

        );


        info.appendChild(

            createElement(

                "p",

                "",

                station.address || "Address unavailable"

            )

        );


        heading.append(icon, info);


        if (referenceLocation) {

            heading.appendChild(

                createElement(

                    "span",

                    "station-distance",

                    formatDistance(station.distance)

                )

            );

        }


        const tags = createElement(

            "div",

            "station-tags"

        );


        tags.appendChild(

            createElement(

                "span",

                "station-tag " + type.className,

                type.label

            )

        );


        tags.appendChild(

            createElement(

                "span",

                "station-tag",

                station.sector

                    ? "Sector " + station.sector

                    : "Unknown sector"

            )

        );


        tags.appendChild(

            createElement(

                "span",

                "station-tag",

                station.source || "Unknown source"

            )

        );


        const actions = createElement(

            "div",

            "station-actions"

        );


        const viewButton = createElement(

            "button",

            "map-button primary"

        );

        viewButton.type = "button";

        viewButton.append(

            createIcon("map-location-dot"),

            document.createTextNode("View on Map")

        );


        viewButton.addEventListener(

            "click",

            () => focusStation(station)

        );


        actions.append(

            viewButton,

            createDirectionsLink(station)

        );


        card.append(heading, tags, actions);

        return card;

    }


    function updateResultCount() {

        const shown = Math.min(

            visibleCount,

            filteredStations.length

        );


        stationCount.textContent =

            "Showing " + shown +

            " of " + filteredStations.length +

            " matching points";


        loadMoreButton.hidden =

            shown >= filteredStations.length;

    }


    function renderStationList(append = false) {

        const start = append

            ? stationList.children.length

            : 0;


        if (!append) {

            stationList.replaceChildren();

            stationList.scrollTop = 0;

        }


        if (filteredStations.length === 0) {

            const empty = createElement(

                "div",

                "map-empty"

            );

            empty.append(

                createIcon("magnifying-glass-location"),

                createElement(

                    "p",

                    "",

                    "No recycling points match your filters. " +

                    "Try a larger radius or different filters."

                )

            );


            stationList.appendChild(empty);

            updateResultCount();

            return;

        }


        const fragment = document.createDocumentFragment();


        filteredStations

            .slice(start, visibleCount)

            .forEach(station => {

                fragment.appendChild(

                    createStationCard(station)

                );

            });


        stationList.appendChild(fragment);

        updateResultCount();

    }


    // ==========================================
    // STATISTICS
    // ==========================================

    function updateTotalStatistics() {

        const returoStations = stations.filter(station =>

            normalizeText(station.source) === "returo"

        );


        document.getElementById("totalPoints").textContent =

            returoStations.length.toLocaleString("en-US");


        document.getElementById("automaticPoints").textContent =

            returoStations.filter(station =>

                getReturnType(station).key === "RVM"

            ).length.toLocaleString("en-US");


        document.getElementById("manualPoints").textContent =

            returoStations.filter(station =>

                getReturnType(station).key === "MANUAL"

            ).length.toLocaleString("en-US");

    }


    function updateNearestDistance() {

        if (!referenceLocation || !filteredStations.length) {

            nearestDistance.textContent = "—";

            return;

        }


        const nearest = Math.min(

            ...filteredStations.map(station => station.distance)

        );

        nearestDistance.textContent =

            formatDistance(nearest);

    }


    // ==========================================
    // SEARCH RADIUS
    // ==========================================

    function updateRadiusCircle() {

        if (radiusCircle) {

            map.removeLayer(radiusCircle);

            radiusCircle = null;

        }


        if (

            !referenceLocation

            || radiusFilter.value === "all"

        ) {

            return;

        }


        radiusCircle = L.circle(

            [

                referenceLocation.latitude,

                referenceLocation.longitude

            ],

            {

                radius: Number(radiusFilter.value) * 1000,

                color: "#7c3aed",

                weight: 2,

                dashArray: "6 6",

                fillColor: "#a78bfa",

                fillOpacity: 0.07,

                interactive: false

            }

        ).addTo(map);

    }


    // ==========================================
    // APPLY FILTERS
    // ==========================================

    function applyFilters() {

        const search = normalizeText(stationSearch.value);

        const sector = sectorFilter.value;

        const returnType = returnTypeFilter.value;

        const radius = radiusFilter.value;


        filteredStations = stations

            .filter(station => {

                const type = getReturnType(station).key;


                // Search by name, address or operator.

                const searchable = normalizeText(

                    [

                        station.name,

                        station.address,

                        station.operator,

                        station.sector

                            ? "Sector " + station.sector

                            : ""

                    ].join(" ")

                );


                const searchMatches = search

                    .split(/\s+/)

                    .every(word => searchable.includes(word));


                if (!searchMatches) {

                    return false;

                }


                // Filter by sector.

                if (

                    sector === "unknown"

                    && station.sector

                ) {

                    return false;

                }


                if (

                    sector !== "all"

                    && sector !== "unknown"

                    && String(station.sector) !== sector

                ) {

                    return false;

                }


                // Filter by return type.

                if (

                    returnType === "confirmed"

                    && type === "UNKNOWN"

                ) {

                    return false;

                }


                if (

                    returnType !== "all"

                    && returnType !== "confirmed"

                    && type !== returnType

                ) {

                    return false;

                }


                return true;

            })


            // Calculate distance only once per station.

            .map(station => ({

                ...station,

                distance: getStationDistance(station)

            }))


            // Filter by radius.

            .filter(station => {

                if (

                    !referenceLocation

                    || radius === "all"

                ) {

                    return true;

                }


                return station.distance <= Number(radius);

            });


        // Sort results.

        filteredStations.sort((a, b) => {

            if (

                sortFilter.value === "nearest"

                && referenceLocation

            ) {

                const difference = a.distance - b.distance;

                if (difference !== 0) {

                    return difference;

                }

            }


            return String(a.name || "").localeCompare(

                String(b.name || ""),

                "ro"

            );

        });


        visibleCount = PAGE_SIZE;

        renderMarkers();

        renderStationList();

        updateNearestDistance();

        updateRadiusCircle();

    }


    function fitFilteredStations() {

        if (!filteredStations.length) {

            return;

        }


        const coordinates = filteredStations.map(station => [

            station.latitude,

            station.longitude

        ]);


        map.fitBounds(

            L.latLngBounds(coordinates),

            {

                padding: [35, 35],

                maxZoom: 15

            }

        );

    }


    // ==========================================
    // PICK LOCATION ON MAP
    // ==========================================

    function setPickingMode(enabled) {

        pickingLocation = enabled;

        mapElement.classList.toggle(

            "picking-location",

            enabled

        );

        pickLocationButton.classList.toggle(

            "active",

            enabled

        );

        pickLocationButton.setAttribute(

            "aria-pressed",

            String(enabled)

        );


        if (enabled) {

            setStatus(

                "Click anywhere on the map to choose your search location.",

                "info"

            );

            mapElement.scrollIntoView({

                behavior: "auto",

                block: "nearest"

            });

        }

    }


    // ==========================================
    // REFERENCE LOCATION
    // ==========================================

    function setReferenceLocation(

        latitude,

        longitude,

        accuracy = null

    ) {

        referenceLocation = {

            latitude,

            longitude

        };


        radiusFilter.disabled = false;


        if (radiusFilter.value === "all") {

            radiusFilter.value = "2";

        }


        sortFilter.value = "nearest";


        if (referenceMarker) {

            map.removeLayer(referenceMarker);

        }


        if (accuracyCircle) {

            map.removeLayer(accuracyCircle);

            accuracyCircle = null;

        }


        referenceMarker = L.circleMarker(

            [latitude, longitude],

            {

                radius: 9,

                color: "#ffffff",

                weight: 3,

                fillColor: "#7c3aed",

                fillOpacity: 1

            }

        ).addTo(map);


        referenceMarker.bindPopup(

            "Your selected location"

        );


        if (

            Number.isFinite(accuracy)

            && accuracy > 0

        ) {

            accuracyCircle = L.circle(

                [latitude, longitude],

                {

                    radius: accuracy,

                    color: "#7c3aed",

                    weight: 1,

                    fillOpacity: 0.05,

                    interactive: false

                }

            ).addTo(map);

        }


        applyFilters();


        const distanceFromBucharest = getDistance(

            latitude,

            longitude,

            BUCHAREST_CENTER[0],

            BUCHAREST_CENTER[1]

        );


        if (distanceFromBucharest > 30) {

            map.setView(

                BUCHAREST_CENTER,

                DEFAULT_ZOOM

            );

            setStatus(

                "Your selected location is outside the Bucharest area. " +

                "EcoQuest currently covers Bucharest only.",

                "info"

            );

            return;

        }


        if (radiusCircle) {

            map.fitBounds(

                radiusCircle.getBounds(),

                {

                    padding: [25, 25],

                    maxZoom: 16

                }

            );

        } else {

            map.setView(

                [latitude, longitude],

                15

            );

        }


        let message =

            "Location selected. Showing points near your location.";


        if (Number.isFinite(accuracy)) {

            message +=

                " Estimated location accuracy: " +

                Math.round(accuracy) + " m.";

        }


        setStatus(message, "success");

    }


    map.on("click", function (event) {

        if (!pickingLocation) {

            return;

        }


        locationRequestId++;

        locationButton.disabled = false;

        setPickingMode(false);


        setReferenceLocation(

            event.latlng.lat,

            event.latlng.lng

        );

    });


    pickLocationButton.addEventListener(

        "click",

        function () {

            locationRequestId++;

            locationButton.disabled = false;

            setPickingMode(!pickingLocation);


            if (!pickingLocation) {

                setStatus(

                    "Location selection cancelled.",

                    "info"

                );

            }

        }

    );


    // ==========================================
    // BROWSER GEOLOCATION
    // ==========================================

    locationButton.addEventListener(

        "click",

        function () {

            setPickingMode(false);


            if (!navigator.geolocation) {

                setStatus(

                    "Geolocation is not supported by your browser.",

                    "error"

                );

                return;

            }


            if (!window.isSecureContext) {

                setStatus(

                    "Location access requires HTTPS or localhost.",

                    "error"

                );

                return;

            }


            const requestId = ++locationRequestId;


            locationButton.disabled = true;


            setStatus(

                "Detecting your location...",

                "info"

            );


            navigator.geolocation.getCurrentPosition(

                function (position) {

                    if (requestId !== locationRequestId) {

                        return;

                    }


                    locationButton.disabled = false;


                    setReferenceLocation(

                        position.coords.latitude,

                        position.coords.longitude,

                        position.coords.accuracy

                    );

                },


                function (error) {

                    if (requestId !== locationRequestId) {

                        return;

                    }


                    locationButton.disabled = false;


                    const messages = {

                        1: "Location permission denied.",

                        2: "Your location could not be determined.",

                        3: "Location request timed out."

                    };


                    setStatus(

                        (messages[error.code] || "Location unavailable.") +

                        " You can select your location directly on the map.",

                        "error"

                    );

                },


                {

                    enableHighAccuracy: true,

                    timeout: 20000,

                    maximumAge: 0

                }

            );

        }

    );


    // ==========================================
    // RESET MAP
    // ==========================================

    resetMapButton.addEventListener(

        "click",

        function () {

            locationRequestId++;

            clearTimeout(searchTimer);

            locationButton.disabled = false;

            setPickingMode(false);


            referenceLocation = null;


            [

                referenceMarker,

                radiusCircle,

                accuracyCircle

            ].forEach(layer => {

                if (layer) {

                    map.removeLayer(layer);

                }

            });


            referenceMarker = null;

            radiusCircle = null;

            accuracyCircle = null;


            stationSearch.value = "";

            sectorFilter.value = "all";

            returnTypeFilter.value = "confirmed";

            radiusFilter.value = "all";

            radiusFilter.disabled = true;

            sortFilter.value = "nearest";


            setStatus(

                "Use your current location or select a point " +

                "on the map to calculate nearby distances."

            );


            applyFilters();


            if (filteredStations.length) {

                fitFilteredStations();

            } else {

                map.setView(

                    BUCHAREST_CENTER,

                    DEFAULT_ZOOM

                );

            }

        }

    );


    // ==========================================
    // EVENT LISTENERS
    // ==========================================

    stationSearch.addEventListener(

        "input",

        function () {

            clearTimeout(searchTimer);

            searchTimer = setTimeout(

                function () {

                    applyFilters();

                    if (!referenceLocation) {

                        fitFilteredStations();

                    }

                },

                250

            );

        }

    );


    sectorFilter.addEventListener(

        "change",

        function () {

            applyFilters();

            if (!referenceLocation) {

                fitFilteredStations();

            }

        }

    );


    returnTypeFilter.addEventListener(

        "change",

        applyFilters

    );


    sortFilter.addEventListener(

        "change",

        applyFilters

    );


    radiusFilter.addEventListener(

        "change",

        function () {

            applyFilters();


            if (radiusCircle) {

                map.fitBounds(

                    radiusCircle.getBounds(),

                    {

                        padding: [25, 25],

                        maxZoom: 16

                    }

                );

            }

        }

    );


    loadMoreButton.addEventListener(

        "click",

        function () {

            visibleCount += PAGE_SIZE;

            renderStationList(true);

        }

    );


    // ==========================================
    // INITIAL RENDER
    // ==========================================

    updateTotalStatistics();

    applyFilters();

    fitFilteredStations();


    if (!clusteringAvailable) {

        setStatus(

            "Marker clustering could not load. " +

            "Individual markers are displayed instead.",

            "info"

        );

    }


    setTimeout(

        () => map.invalidateSize(),

        150

    );

});
