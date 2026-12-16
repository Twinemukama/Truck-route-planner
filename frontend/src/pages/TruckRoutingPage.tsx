import { useState } from "react";
import { CloudSun, Route } from "lucide-react";

import TripForm from "../components/forms/TripForm";
import RouteCard from "../components/routes/RouteCard";
import RouteMap from "../components/map/RouteMap";
import ForecastSlider from "../components/weather/ForecastSlider";

import { analyzeRoutes } from "../services/routeApi";

import type {
    RouteAnalysisRequest,
    RouteAnalysisResponse,
} from "../types/route";

export default function TruckRoutingPage() {
    const [result, setResult] =
        useState<RouteAnalysisResponse | null>(null);

    const [selectedRouteId, setSelectedRouteId] =
        useState<string | null>(null);

    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const [baseRequest, setBaseRequest] =
        useState<RouteAnalysisRequest | null>(null);

    const [forecastOffset, setForecastOffset] = useState(0);

    async function handleAnalyze(payload: RouteAnalysisRequest) {
        setLoading(true);
        setError("");
        setResult(null);
        setSelectedRouteId(null);
        setForecastOffset(0);
        setBaseRequest(payload);

        try {
            const response = await analyzeRoutes(payload);

            setResult(response);

            setSelectedRouteId(
                response.recommended_route ??
                response.routes[0]?.id ??
                null
            );
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Something went wrong."
            );
        } finally {
            setLoading(false);
        }
    }

    async function handleForecastUpdate() {
        if (!baseRequest || forecastOffset === 0) {
            return;
        }

        setLoading(true);
        setError("");

        try {
            const originalDeparture = new Date(
                baseRequest.departure_time
            );

            const adjustedDeparture = new Date(
                originalDeparture.getTime() +
                forecastOffset * 60 * 60 * 1000
            );

            const updatedRequest: RouteAnalysisRequest = {
                ...baseRequest,
                departure_time: adjustedDeparture.toISOString(),
            };

            const response = await analyzeRoutes(updatedRequest);

            setResult(response);

            setSelectedRouteId(
                response.recommended_route ??
                response.routes[0]?.id ??
                null
            );
        } catch (err) {
            setError(
                err instanceof Error
                    ? err.message
                    : "Unable to update forecast."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <>
        <main className="dashboard">
            <header className="dashboard-header">
                <div className="dashboard-brand">
                    <div className="brand-mark" aria-hidden="true">
                        <CloudSun />
                    </div>
                    <div className="dashboard-header-copy">
                        <h1>Truck Route Planner</h1>
                        <p>
                            Plan smarter journeys with route and weather risk analysis.
                        </p>
                    </div>
                </div>
            </header>

            <TripForm
                onSubmit={handleAnalyze}
                loading={loading}
            />

            {error && (
                <p className="error-message">{error}</p>
            )}

            {result && (
                <section className="results">
                    <div className="results-heading">
                        <div>
                            <p className="eyebrow">Your route analysis</p>
                            <h2>
                                {result.origin.label} → {result.destination.label}
                            </h2>
                            <p>
                                Compare each option and select a route to inspect its weather checkpoints.
                            </p>
                        </div>
                        <div className="results-route-count">
                            <Route aria-hidden="true" />
                            <span>
                                <strong>{result.routes.length}</strong>
                                {result.routes.length === 1 ? " route" : " routes"}
                            </span>
                        </div>
                    </div>

                    {baseRequest && (
                        <ForecastSlider
                            departureTime={baseRequest.departure_time}
                            offsetHours={forecastOffset}
                            onOffsetChange={setForecastOffset}
                            onApply={handleForecastUpdate}
                            loading={loading}
                        />
                    )}

                    <div className="route-cards">
                        {result.routes.map((route) => (
                            <RouteCard
                                key={route.id}
                                route={route}
                                selected={selectedRouteId === route.id}
                                recommended={
                                    result.recommended_route === route.id
                                }
                                onSelect={setSelectedRouteId}
                            />
                        ))}
                    </div>

                    <RouteMap
                        result={result}
                        selectedRouteId={selectedRouteId}
                    />
                </section>
            )}
        </main>
        <footer className="dashboard-footer">
            <p>
                © {new Date().getFullYear()} Truck Route Planner. All rights reserved.
            </p>
        </footer>
        </>
    );
}