from collections.abc import Mapping

from django.contrib.auth import get_user_model

from rest_framework import serializers


User = get_user_model()


class StrictInputSerializer(serializers.Serializer):

    def to_internal_value(self, data):

        if isinstance(data, Mapping):

            unknown = set(data) - set(self.fields)

            if unknown:

                raise serializers.ValidationError({
                    "fields": (
                        "Unsupported fields: "
                        + ", ".join(
                            sorted(map(str, unknown))
                        )
                    ),
                })

            if hasattr(data, "getlist"):

                for field in data:

                    if len(data.getlist(field)) > 1:

                        raise serializers.ValidationError({
                            field: (
                                "Repeated values are not allowed."
                            ),
                        })

        return super().to_internal_value(data)


class StrictCharField(serializers.CharField):

    def to_internal_value(self, data):

        if not isinstance(data, str):

            raise serializers.ValidationError(
                "This field must be text."
            )

        return super().to_internal_value(data)


class StrictBooleanField(serializers.BooleanField):

    def to_internal_value(self, data):

        if not isinstance(data, bool):

            raise serializers.ValidationError(
                "A boolean value is required."
            )

        return data


class ManagedUserSerializer(serializers.ModelSerializer):

    full_name = serializers.CharField(
        source="get_full_name",
        read_only=True,
    )

    is_protected = serializers.SerializerMethodField()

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
            "is_protected",
            "last_login",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


    def get_is_protected(self, user):

        return bool(
            user.is_staff or user.is_superuser
        )


class UserListQuerySerializer(StrictInputSerializer):

    search = StrictCharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    role = serializers.ChoiceField(
        choices=User.Role.choices,
        required=False,
    )

    is_active = serializers.ChoiceField(
        choices=["true", "false"],
        required=False,
    )

    page = serializers.IntegerField(
        min_value=1,
        required=False,
    )

    page_size = serializers.IntegerField(
        min_value=1,
        max_value=100,
        required=False,
    )


class CreateManagedUserSerializer(StrictInputSerializer):

    username = StrictCharField(
        max_length=150,
    )

    password = StrictCharField(
        max_length=256,
        trim_whitespace=False,
        write_only=True,
    )

    role = serializers.ChoiceField(
        choices=User.Role.choices,
        default=User.Role.VIEWER,
    )

    first_name = StrictCharField(
        max_length=150,
        required=False,
        allow_blank=True,
        default="",
    )

    last_name = StrictCharField(
        max_length=150,
        required=False,
        allow_blank=True,
        default="",
    )

    email = StrictCharField(
        max_length=254,
        required=False,
        allow_blank=True,
        default="",
    )

    phone_number = StrictCharField(
        max_length=30,
        required=False,
        allow_blank=True,
        default="",
    )


class UpdateManagedUserProfileSerializer(StrictInputSerializer):

    first_name = StrictCharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    last_name = StrictCharField(
        max_length=150,
        required=False,
        allow_blank=True,
    )

    email = StrictCharField(
        max_length=254,
        required=False,
        allow_blank=True,
    )

    phone_number = StrictCharField(
        max_length=30,
        required=False,
        allow_blank=True,
    )

    def validate(self, attrs):

        if not attrs:

            raise serializers.ValidationError(
                "Provide at least one profile field."
            )

        return attrs


class ChangeManagedUserRoleSerializer(StrictInputSerializer):

    role = serializers.ChoiceField(
        choices=User.Role.choices,
    )


class ChangeManagedUserStatusSerializer(StrictInputSerializer):

    is_active = StrictBooleanField()

class ResetManagedUserPasswordSerializer(StrictInputSerializer):

    new_password = StrictCharField(
        max_length=256,
        trim_whitespace=False,
        write_only=True,
    )


class ChangeOwnPasswordSerializer(StrictInputSerializer):

    current_password = StrictCharField(
        max_length=4096,
        trim_whitespace=False,
        write_only=True,
    )

    new_password = StrictCharField(
        max_length=256,
        trim_whitespace=False,
        write_only=True,
    )
