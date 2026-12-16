import type { TruckRoute } from "../../types/route";

interface RouteCardProps {
  route: TruckRoute;
  selected: boolean;
  recommended: boolean;
  onSelect: (routeId: string) => void;
}

function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);

  return `${hours}h ${minutes}m`;
}

function getAverageRiskLabel(score: number): string {
  if (score < 1.5) return "Low";
  if (score < 2.5) return "Moderate";
  if (score < 3.5) return "High";
  if (score < 4.5) return "Severe";
  return "No Travel";
}

export default function RouteCard({
  route,
  selected,
  recommended,
  onSelect,
}: RouteCardProps) {
  const { metrics } = route;

  const riskLabel = !metrics.evaluated
    ? "Incomplete"
    : !metrics.travel_allowed
      ? "No Travel"
      : getAverageRiskLabel(metrics.average_risk);

  return (
    <button
      type="button"
      className={`route-card ${selected ? "selected" : ""}`}
      onClick={() => onSelect(route.id)}
      aria-pressed={selected}
    >
      <div className="route-card-header">
        <div>
          <h3>{route.label}</h3>
          <p>
            {recommended ? "Recommended route" : "Alternative route"}
          </p>
        </div>

        <div className="route-card-badges">
          {recommended && (
            <span className="route-badge recommended-badge">
              Recommended
            </span>
          )}

          {selected && (
            <span className="route-badge selected-badge">
              Selected
            </span>
          )}
        </div>
      </div>

      <div className="route-card-stats">
        <div>
          <strong>{route.distance_miles.toFixed(2)}</strong>
          <span>Distance (mi)</span>
        </div>

        <div>
          <strong>{formatDuration(route.duration_seconds)}</strong>
          <span>Duration</span>
        </div>

        <div>
          <strong className={`risk-text risk-${riskLabel.toLowerCase().replace(" ", "-")}`}>
            {riskLabel}
          </strong>
          <span>Average risk</span>
        </div>
      </div>

      <div className="route-card-metrics">
        <div>
          <span>Severe miles</span>
          <strong>
            {metrics.evaluated
              ? `${metrics.severe_miles.toFixed(1)} mi`
              : "—"}
          </strong>
        </div>

        <div>
          <span>High-risk miles</span>
          <strong>
            {metrics.evaluated
              ? `${metrics.high_miles.toFixed(1)} mi`
              : "—"}
          </strong>
        </div>

        <div>
          <span>No-travel miles</span>
          <strong>
            {metrics.evaluated
              ? `${metrics.no_travel_miles.toFixed(1)} mi`
              : "—"}
          </strong>
        </div>
      </div>

      {!metrics.evaluated && (
        <p className="route-warning">
          Weather data is incomplete. This route cannot be fully evaluated.
        </p>
      )}

      {metrics.evaluated && !metrics.travel_allowed && (
        <p className="route-warning">
          This route is not recommended for travel under the current conditions.
        </p>
      )}

      <span className="route-card-action">
        {selected ? "Currently viewing" : "Select this route"}
      </span>
    </button>
  );
}