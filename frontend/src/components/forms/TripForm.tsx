
import { useState } from "react";
import type { FormEvent } from "react";
import {
  Button,
  NumberInput,
  Select,
  TextInput,
} from "@mantine/core";
import { DateTimePicker } from "@mantine/dates";
import {
  ArrowRight,
  CalendarClock,
  MapPin,
  Route,
  Weight,
} from "lucide-react";
import type { RouteAnalysisRequest } from "../../types/route";

interface TripFormProps {
  onSubmit: (data: RouteAnalysisRequest) => void;
  loading: boolean;
}

function formatLocalDateTime(departure: Date) {
  const year = departure.getFullYear();
  const month = String(departure.getMonth() + 1).padStart(2, "0");
  const day = String(departure.getDate()).padStart(2, "0");
  const hours = String(departure.getHours()).padStart(2, "0");
  const minutes = String(departure.getMinutes()).padStart(2, "0");

  return `${year}-${month}-${day}T${hours}:${minutes}`;
}

function getMinimumDepartureTime() {
  const minimum = new Date();
  minimum.setSeconds(0, 0);
  minimum.setMinutes(minimum.getMinutes() + 1);
  return minimum;
}

export default function TripForm({
  onSubmit,
  loading,
}: TripFormProps) {
  const [origin, setOrigin] = useState("");
  const [destination, setDestination] = useState("");
  const [departureTime, setDepartureTime] = useState("");
  const [loadWeight, setLoadWeight] = useState("");
  const [interval, setInterval] = useState<"10" | "25" | "50" | null>(null);
  const [formError, setFormError] = useState("");

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (
      !origin.trim() ||
      !destination.trim() ||
      !departureTime ||
      !loadWeight ||
      !interval
    ) {
      setFormError("Complete all trip details before analyzing routes.");
      return;
    }

    if (new Date(departureTime).getTime() <= Date.now()) {
      setFormError("Departure date and time must be in the future.");
      return;
    }

    setFormError("");

    const payload: RouteAnalysisRequest = {
      origin: origin.trim(),
      destination: destination.trim(),
      departure_time: new Date(departureTime).toISOString(),
      load_weight_lb: Number(loadWeight),
      checkpoint_interval_miles: Number(interval) as 10 | 25 | 50,
    };

    onSubmit(payload);
  }

  return (
    <form onSubmit={handleSubmit} className="trip-form">
      <div className="form-heading">
        <div className="form-heading-icon" aria-hidden="true">
          <Route />
        </div>
        <div>
          <p className="eyebrow">Trip details</p>
          <h2>Plan your journey</h2>
          <p>Set your truck and departure details to compare safer routes.</p>
        </div>
      </div>

      <TextInput
        label="Origin"
        placeholder="e.g. Kampala, Uganda"
        leftSection={<MapPin size={16} aria-hidden="true" />}
        value={origin}
        onChange={(event) => {
          setOrigin(event.currentTarget.value);
          setFormError("");
        }}
        required
      />

      <TextInput
        label="Destination"
        placeholder="e.g. Mbarara, Uganda"
        leftSection={<MapPin size={16} aria-hidden="true" />}
        value={destination}
        onChange={(event) => {
          setDestination(event.currentTarget.value);
          setFormError("");
        }}
        required
      />

      <DateTimePicker
        label="Departure date and time"
        placeholder="Choose departure time"
        leftSection={<CalendarClock size={16} aria-hidden="true" />}
        minDate={getMinimumDepartureTime()}
        value={departureTime ? new Date(departureTime) : null}
        onChange={(value) => {
          setDepartureTime(
            value ? formatLocalDateTime(new Date(value)) : ""
          );
          setFormError("");
        }}
        valueFormat="MMM D, YYYY HH:mm"
        required
      />

      <NumberInput
        label="Load weight (lbs)"
        placeholder="Enter cargo weight"
        leftSection={<Weight size={16} aria-hidden="true" />}
        min={0}
        step={0.01}
        decimalScale={2}
        value={loadWeight}
        onChange={(value) => {
          setLoadWeight(String(value));
          setFormError("");
        }}
        required
      />

      <Select
        label="Weather checkpoint interval"
        value={interval}
        placeholder="Choose checkpoint interval"
        data={[
          { value: "10", label: "Every 10 miles" },
          { value: "25", label: "Every 25 miles" },
          { value: "50", label: "Every 50 miles" },
        ]}
        onChange={(value) => {
          if (value === "10" || value === "25" || value === "50") {
            setInterval(value);
          } else {
            setInterval(null);
          }
          setFormError("");
        }}
        allowDeselect={false}
        comboboxProps={{ withinPortal: true }}
        required
      />

      {formError && (
        <p className="trip-form-error" role="alert">
          {formError}
        </p>
      )}

      <Button
        type="submit"
        className="trip-submit-button"
        fullWidth
        loading={loading}
        rightSection={!loading ? <ArrowRight size={17} /> : undefined}
      >
        {loading ? "Analyzing routes..." : "Analyze routes"}
      </Button>
    </form>
  );
}
