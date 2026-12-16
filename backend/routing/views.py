from django.shortcuts import render

# Create your views here.
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from routing.serializers import RouteAnalysisSerializer
from routing.services.route_analysis import analyze_routes

from routing.services.here_geocoding_client import GeocodingServiceError
from routing.services.here_client import RoutingServiceError
from weather.services.open_meteo_client import WeatherServiceError


class AnalyzeRoutesView(APIView):

    def post(self, request):
        serializer = RouteAnalysisSerializer(data=request.data)

        if not serializer.is_valid():
            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            result = analyze_routes(**serializer.validated_data)

            return Response(
                result,
                status=status.HTTP_200_OK,
            )

        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        except (
            GeocodingServiceError,
            RoutingServiceError,
            WeatherServiceError,
        ) as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_502_BAD_GATEWAY,
            )