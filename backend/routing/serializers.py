"""Serializers for routing API payloads."""
from rest_framework import serializers

from routing.services.route_analysis import parse_departure_time


class RouteAnalysisSerializer(serializers.Serializer):
    origin = serializers.CharField()
    destination = serializers.CharField()
    departure_time = serializers.CharField()
    load_weight_lb = serializers.FloatField(min_value=0)
    checkpoint_interval_miles = serializers.IntegerField(
        required=False,
        default=25,
    )

    def validate_departure_time(self, value):
        try:
            return parse_departure_time(value)
        except (ValueError, TypeError):
            raise serializers.ValidationError(
                "Provide an ISO 8601 departure time including a timezone."
            )

    def validate_checkpoint_interval_miles(self, value):
        if value not in (10, 25, 50):
            raise serializers.ValidationError(
                "Checkpoint interval must be 10, 25, or 50 miles."
            )
        return value