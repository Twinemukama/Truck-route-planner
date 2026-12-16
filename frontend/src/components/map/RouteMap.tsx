
import { useEffect, useRef } from "react";
import mapboxgl from "mapbox-gl";
import "mapbox-gl/dist/mapbox-gl.css";

import type {
    RouteAnalysisResponse,
    TruckRoute,
    Checkpoint,
} from "../../types/route";

interface RouteMapProps {
    result: RouteAnalysisResponse;
    selectedRouteId: string | null;
}

const MAPBOX_TOKEN = import.meta.env.VITE_MAPBOX_ACCESS_TOKEN;

function formatRisk(risk: string | null) {
    return risk ?? "Unavailable";
}

function createCheckpointPopup(checkpoint: Checkpoint) {
    const content = document.createElement("div");
    content.style.color = "#111827";

    const title = document.createElement("strong");
    title.textContent = `Checkpoint ${checkpoint.checkpoint_number}`;

    const details = document.createElement("div");
    details.style.marginTop = "8px";
    details.style.fontSize = "12px";
    details.style.lineHeight = "1.7";

    const weather = checkpoint.weather;

    details.textContent = weather
        ? [
            `Distance: ${checkpoint.distance_miles} miles`,
            `Wind: ${weather.wind_mph} mph (${formatRisk(checkpoint.wind_risk)})`,
            `Rain: ${weather.rain_inches_per_hour} in/hr (${formatRisk(checkpoint.rain_risk)})`,
            `Snow: ${weather.snow_inches_per_hour} in/hr (${formatRisk(checkpoint.snow_risk)})`,
            `Overall risk: ${formatRisk(checkpoint.risk_level)}`,
            `Forecast: ${new Date(checkpoint.forecast_time).toLocaleString()}`,
        ].join("\n")
        : "Weather data is unavailable for this checkpoint.";

    details.style.whiteSpace = "pre-line";

    content.append(title, details);

    return content;
}

function getRouteColor(
    route: TruckRoute,
    selectedRouteId: string | null
) {
    return route.id === selectedRouteId
        ? "#138a5b"
        : "#64748b";
}

function getCheckpointColor(checkpoint: Checkpoint): string {
    if (!checkpoint.weather_available || !checkpoint.risk_level) {
        return "#94a3b8"; // Grey - unavailable
    }

    const colors: Record<string, string> = {
        Low: "#16803c",
        Moderate: "#9a7200",
        High: "#c2410c",
        Severe: "#dc2626",
        "No Travel": "#991b1b",
    };

    return colors[checkpoint.risk_level] ?? "#94a3b8";
}

export default function RouteMap({
    result,
    selectedRouteId,
}: RouteMapProps) {
    const mapContainer = useRef<HTMLDivElement | null>(null);
    const mapInstance = useRef<mapboxgl.Map | null>(null);

    useEffect(() => {
        if (!mapContainer.current || !MAPBOX_TOKEN) {
            return;
        }

        mapboxgl.accessToken = MAPBOX_TOKEN;

        const map = new mapboxgl.Map({
            container: mapContainer.current,
            style: "mapbox://styles/mapbox/light-v11",
            center: [
                result.origin.longitude,
                result.origin.latitude,
            ],
            zoom: 6,
        });

        mapInstance.current = map;
        map.on("load", () => {
            map.resize();
        });

        map.addControl(
            new mapboxgl.NavigationControl(),
            "top-right"
        );

        map.on("load", () => {
            const bounds = new mapboxgl.LngLatBounds();

            // Draw alternative routes first, then the recommended route.
            const sortedRoutes = [...result.routes].sort(
                (a, b) =>
                    Number(a.id === selectedRouteId) -
                    Number(b.id === selectedRouteId)
            );

            sortedRoutes.forEach((route, index) => {
                const coordinates = route.coordinates.map(
                    ([latitude, longitude]) =>
                        [longitude, latitude] as [number, number]
                );

                coordinates.forEach((coordinate) => {
                    bounds.extend(coordinate);
                });

                const sourceId = `route-source-${index}`;
                const layerId = `route-layer-${index}`;

                map.addSource(sourceId, {
                    type: "geojson",
                    data: {
                        type: "Feature",
                        properties: {
                            routeId: route.id,
                            label: route.label,
                        },
                        geometry: {
                            type: "LineString",
                            coordinates,
                        },
                    },
                });

                map.addLayer({
                    id: layerId,
                    type: "line",
                    source: sourceId,
                    layout: {
                        "line-join": "round",
                        "line-cap": "round",
                    },
                    paint: {
                        "line-color": getRouteColor(route, selectedRouteId),
                        "line-width": route.id === selectedRouteId ? 6 : 3,
                        "line-opacity": route.id === selectedRouteId ? 1 : 0.55,
                    },
                });
            });

            // Origin marker.
            new mapboxgl.Marker({ color: "#3b82f6" })
                .setLngLat([
                    result.origin.longitude,
                    result.origin.latitude,
                ])
                .setPopup(
                    new mapboxgl.Popup().setText(
                        `Origin: ${result.origin.label}`
                    )
                )
                .addTo(map);

            // Destination marker.
            new mapboxgl.Marker({ color: "#f97316" })
                .setLngLat([
                    result.destination.longitude,
                    result.destination.latitude,
                ])
                .setPopup(
                    new mapboxgl.Popup().setText(
                        `Destination: ${result.destination.label}`
                    )
                )
                .addTo(map);

            // Display weather checkpoints for the selected route.
            const selectedRoute = result.routes.find(
                (route) => route.id === selectedRouteId
            );

            selectedRoute?.checkpoints.forEach((checkpoint) => {
                const markerColor = getCheckpointColor(checkpoint);

                new mapboxgl.Marker({
                    color: markerColor,
                    scale: 0.75,
                })
                    .setLngLat([
                        checkpoint.longitude,
                        checkpoint.latitude,
                    ])
                    .setPopup(
                        new mapboxgl.Popup({
                            offset: 20,
                        }).setDOMContent(
                            createCheckpointPopup(checkpoint)
                        )
                    )
                    .addTo(map);
            });

            if (!bounds.isEmpty()) {
                map.fitBounds(bounds, {
                    padding: 60,
                    maxZoom: 9,
                });
            }
        });

        return () => {
            map.remove();
            mapInstance.current = null;
        };
    }, [result, selectedRouteId]);

    if (!MAPBOX_TOKEN) {
        return (
            <div className="map-error">
                Mapbox token missing. Add
                VITE_MAPBOX_ACCESS_TOKEN to your frontend .env file.
            </div>
        );
    }

    return (
        <section className="map-section">
            <div className="map-heading">
                <div>
                    <h2>Route visualization</h2>
                    <p>
                        Explore route alternatives and weather checkpoints.
                    </p>
                </div>
            </div>

            <div
                ref={mapContainer}
                className="route-map"
                style={{
                    display: "block",
                    width: "100%",
                    height: "520px",
                    minHeight: "520px",
                }}
            />

           <div className="map-legend">
    <span>
        <i className="legend-dot recommended" />
        Recommended route
    </span>

    <span>
        <i className="legend-dot alternate" />
        Alternative routes
    </span>

    <span>
        <i className="legend-dot low" />
        Low risk
    </span>

    <span>
        <i className="legend-dot moderate" />
        Moderate risk
    </span>

    <span>
        <i className="legend-dot high" />
        High risk
    </span>

    <span>
        <i className="legend-dot severe" />
        Severe
    </span>

    <span>
        <i className="legend-dot no-travel" />
        No Travel
    </span>

    <span>
        <i className="legend-dot unavailable" />
        Unavailable
    </span>
</div>
        </section>
    );
}
