
import type {
  RouteAnalysisRequest,
  RouteAnalysisResponse,
} from "../types/route";

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "";

export async function analyzeRoutes(
  payload: RouteAnalysisRequest
): Promise<RouteAnalysisResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/routes/analyze/`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    }
  );

  if (!response.ok) {
    const error = await response.json();
    throw new Error(
      error.detail || "Unable to analyze routes."
    );
  }

  return response.json();
}
