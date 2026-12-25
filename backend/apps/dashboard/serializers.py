from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from rest_framework import serializers


def serialize_dashboard_value(value):

    if isinstance(value, Decimal):

        return format(value, ".6f")

    if isinstance(value, (datetime, date)):

        return value.isoformat()

    if isinstance(value, UUID):

        return str(value)

    if isinstance(value, dict):

        return {
            key: serialize_dashboard_value(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):

        return [
            serialize_dashboard_value(item)
            for item in value
        ]

    return value


class DashboardSerializer(serializers.BaseSerializer):

    def to_representation(self, instance):

        return serialize_dashboard_value(instance)
