from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from .models import normalize_phone_number, validate_phone_number

User = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    is_store_admin = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = (
            "id",
            "username",
            "full_name",
            "phone_number",
            "email",
            "role",
            "is_store_admin",
            "default_campus_location",
            "date_joined",
        )
        read_only_fields = ("id", "username", "role", "is_store_admin", "date_joined")

    def validate_phone_number(self, value):
        validate_phone_number(value)
        normalized = normalize_phone_number(value)
        qs = User.objects.filter(phone_number=normalized)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("A user with this phone number already exists.")
        return normalized


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = (
            "full_name",
            "phone_number",
            "email",
            "default_campus_location",
            "password",
            "password_confirm",
        )

    def validate_phone_number(self, value):
        validate_phone_number(value)
        normalized = normalize_phone_number(value)
        if User.objects.filter(phone_number=normalized).exists():
            raise serializers.ValidationError("An account with this phone number already exists.")
        return normalized

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        pw_confirm = attrs.pop("password_confirm", None)
        if pw_confirm is not None and attrs["password"] != pw_confirm:
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        phone = validated_data["phone_number"]
        base_username = f"u_{phone.lstrip('+')}"
        username = base_username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{counter}"
            counter += 1

        return User.objects.create_user(
            username=username,
            full_name=validated_data["full_name"].strip(),
            phone_number=phone,
            email=validated_data.get("email") or None,
            default_campus_location=validated_data.get("default_campus_location", "").strip(),
            password=validated_data["password"],
            role=User.ROLE_CUSTOMER,
        )


class LoginSerializer(serializers.Serializer):
    phone_number = serializers.CharField(required=False, allow_blank=True)
    username = serializers.CharField(required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        identifier = (attrs.get("phone_number") or attrs.get("username") or "").strip()
        password = attrs.get("password") or ""
        if not identifier or not password:
            raise serializers.ValidationError("Phone number (or username) and password are required.")

        user = None
        normalized = normalize_phone_number(identifier)
        matched_user = User.objects.filter(phone_number=normalized).first() or User.objects.filter(username=identifier).first()
        if matched_user:
            user = authenticate(username=matched_user.username, password=password)

        if not user:
            raise serializers.ValidationError("Invalid phone number or password.")
        if not user.is_active:
            raise serializers.ValidationError("This account is inactive.")

        attrs["user"] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    phone_number = serializers.CharField(required=False)

    def validate(self, attrs):
        if not attrs.get("email") and not attrs.get("phone_number"):
            raise serializers.ValidationError("Provide an email address or phone number.")
        return attrs


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        validate_password(value)
        return value
