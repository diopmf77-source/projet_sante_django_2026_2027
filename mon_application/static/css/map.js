const categoryColors = {
    "Hôpital": "#e92525",
    "Hôpital privé": "#e92525",
    "Hôpital public": "#e92525",
    "Clinique": "#e92525",
    "Centre de santé": "#247bcc",
    "Poste de santé": "#1cdd46",
    "Centre médico social": "#9e9e9e",
    "Cabinet médical": "#9e9e9e",
    "Pharmacie": "#9e9e9e",
    "Autre structure de santé": "#2b4d63"
};

const legend = L.control({ position: "bottomright" });

legend.onAdd = function () {
    const container = L.DomUtil.create("div", "info legend");
    const title = document.createElement("h4");
    title.textContent = "Établissements sanitaires";
    container.appendChild(title);

    Object.entries(categoryColors).forEach(([category, color]) => {
        const row = document.createElement("div");
        const marker = document.createElement("span");
        marker.className = "legend-marker";
        marker.style.backgroundColor = color;
        row.append(marker, document.createTextNode(category));
        container.appendChild(row);
    });

    return container;
};

function styleFeature(feature) {
    const category = feature.properties && feature.properties.categorie;
    return {
        radius: 8,
        fillColor: categoryColors[category] || "#2b4d63",
        color: "#263746",
        weight: 1,
        opacity: 1,
        fillOpacity: 0.9
    };
}

window.map_init_basic = function (map) {
    map.setView([14.791, -16.961], 16);
};

window.addEventListener("map:init", function (event) {
    const map = event.detail.map;
    const mapPage = document.getElementById("map-page");
    const errorMessage = document.getElementById("map-error");

    function fetchFeatureCollection(url) {
        return fetch(url).then(function (response) {
            if (!response.ok) {
                throw new Error(`Erreur HTTP ${response.status} pour ${url}`);
            }
            return response.json();
        }).then(function (data) {
            if (data.type !== "FeatureCollection" || !Array.isArray(data.features)) {
                throw new Error(`Réponse GeoJSON invalide pour ${url}`);
            }
            return data;
        });
    }

    Promise.all([
        fetchFeatureCollection(mapPage.dataset.geojsonUrl),
        fetchFeatureCollection(mapPage.dataset.communesUrl)
    ])
        .then(function ([establishmentData, communeData]) {
            const communes = L.geoJSON(communeData, {
                style: {
                    color: "#087f8c",
                    weight: 2,
                    fillColor: "#38a3a5",
                    fillOpacity: 0.08
                },
                onEachFeature: function (feature, layer) {
                    const popup = document.createElement("strong");
                    popup.textContent = feature.properties.nom;
                    layer.bindPopup(popup);
                }
            }).addTo(map);

            if (map.layerscontrol) {
                map.layerscontrol.addOverlay(communes, "Communes");
            }

            const establishments = L.geoJSON(establishmentData, {
                pointToLayer: function (feature, latlng) {
                    return L.circleMarker(latlng, styleFeature(feature));
                },
                onEachFeature: function (feature, layer) {
                    const popup = document.createElement("strong");
                    popup.textContent = feature.properties.nom;
                    layer.bindPopup(popup);
                }
            }).addTo(map);

            if (map.layerscontrol) {
                map.layerscontrol.addOverlay(establishments, "Établissements");
            }

            const bounds = establishments.getBounds().isValid()
                ? establishments.getBounds()
                : communes.getBounds();
            if (bounds.isValid()) {
                map.fitBounds(bounds, { padding: [24, 24] });
            }
            legend.addTo(map);
            if (establishmentData.features.length === 0) {
                errorMessage.textContent = "Aucun établissement géolocalisé à afficher.";
                errorMessage.hidden = false;
            }
        })
        .catch(function (error) {
            console.error("Impossible de charger les établissements GeoJSON.", error);
            errorMessage.textContent = "Impossible de charger les établissements. Réessayez plus tard.";
            errorMessage.hidden = false;
        });
});
