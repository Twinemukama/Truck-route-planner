
import { ArrowRight, CloudSun } from "lucide-react";
import { Button } from "@mantine/core";

interface ForecastSliderProps {
  departureTime: string;
  offsetHours: number;
  onOffsetChange: (hours: number) => void;
  onApply: () => void;
  loading: boolean;
}

export default function ForecastSlider({
  departureTime,
  offsetHours,
  onOffsetChange,
  onApply,
  loading,
}: ForecastSliderProps) {
  const adjustedDeparture = new Date(
    new Date(departureTime).getTime() +
      offsetHours * 60 * 60 * 1000
  );

  const formattedDeparture = adjustedDeparture.toLocaleString(
    undefined,
    {
      weekday: "short",
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }
  );

  return (
    <section className="forecast-slider">
      <div className="forecast-slider-heading">
        <div>
          <p className="eyebrow forecast-eyebrow">
            <CloudSun aria-hidden="true" />
            Weather forecast
          </p>
          <h2>Explore departure conditions</h2>
          <p>
            Adjust your departure time to see how weather risks
            change along your route.
          </p>
        </div>

        <div className="forecast-offset">
          <strong>{offsetHours}h</strong>
          <span>from original departure</span>
        </div>
      </div>

      <div className="forecast-time">
        <span>Proposed departure</span>
        <strong>{formattedDeparture}</strong>
      </div>

      <input
        className="forecast-range"
        type="range"
        min="0"
        max="48"
        step="1"
        value={offsetHours}
        onChange={(event) =>
          onOffsetChange(Number(event.target.value))
        }
        disabled={loading}
        aria-label="Hours after original departure"
      />

      <div className="forecast-range-labels">
        <span>Now (0h)</span>
        <span>12h</span>
        <span>24h</span>
        <span>36h</span>
        <span>48h</span>
      </div>

      <Button
        className="forecast-apply-button"
        onClick={onApply}
        disabled={loading || offsetHours === 0}
        loading={loading}
        fullWidth
        rightSection={!loading ? <ArrowRight size={17} /> : undefined}
      >
        {loading ? "Updating forecast..." : "Apply forecast time"}
      </Button>

      <p className="forecast-help">
        Applying a new departure time recalculates route options,
        checkpoint arrival times and weather risk.
      </p>
    </section>
  );
}
