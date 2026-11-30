
from django.contrib.auth import authenticate, get_user_model
from rest_framework import serializers


User = get_user_model()


class UserSerializer(serializers.ModelSerializer):

    full_name = serializers.CharField(
        source="get_full_name",
        read_only=True,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "full_name",
            "email",
            "phone_number",
            "role",
            "is_active",
        ]

        read_only_fields = fields


class LoginSerializer(serializers.Serializer):

    username = serializers.CharField(
        max_length=150,
        required=True,
    )

    password = serializers.CharField(
        write_only=True,
        required=True,
        trim_whitespace=False,
        style={"input_type": "password"},
    )

    def validate(self, attrs):

        username = attrs.get("username")
        password = attrs.get("password")

        user = authenticate(
            request=self.context.get("request"),
            username=username,
            password=password,
        )

        if user is None or not user.is_active:
            raise serializers.ValidationError(
                "Invalid username or password.",
                code="authentication_failed",
            )

        attrs["user"] = user

        return attrs
