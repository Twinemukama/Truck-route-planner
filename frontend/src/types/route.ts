
export type RiskLevel =
  | "Low"
  | "Moderate"
  | "High"
  | "Severe"
  | "No Travel";

export interface Location {
  latitude: number;
  longitude: number;
  label: string;
}

export interface WeatherMeasurements {
  wind_mph: number;
  rain_inches_per_hour: number;
  snow_inches_per_hour: number;
}

export interface Checkpoint {
  checkpoint_number: number;
  latitude: number;
  longitude: number;
  distance_miles: number;
  elapsed_seconds: number;
  estimated_arrival: string;
  forecast_time: string;
  weather_available: boolean;
  weather: WeatherMeasurements | null;
  wind_risk: RiskLevel | null;
  rain_risk: RiskLevel | null;
  snow_risk: RiskLevel | null;
  risk_level: RiskLevel | null;
  risk_score: number | null;
  travel_allowed: boolean | null;
}

export interface RouteMetrics {
  evaluated: boolean;
  distance_miles: number;
  severe_miles: number;
  high_miles: number;
  no_travel_miles: number;
  average_risk: number;
  travel_allowed: boolean;
}

export interface TruckRoute {
  id: string;
  label: string;
  coordinates: [number, number][];
  distance_meters: number;
  distance_miles: number;
  duration_seconds: number;
  notices: string[];
  checkpoints: Checkpoint[];
  metrics: RouteMetrics;
}

export interface RouteAnalysisRequest {
  origin: string;
  destination: string;
  departure_time: string;
  load_weight_lb: number;
  checkpoint_interval_miles: 10 | 25 | 50;
}

export interface RouteAnalysisResponse {
  origin: Location;
  destination: Location;
  departure_time: string;
  load_weight_lb: number;
  checkpoint_interval_miles: number;
  recommended_route: string | null;
  routes: TruckRoute[];
}
