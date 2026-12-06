
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError

from .models import FoodProfile

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data['email'],
            password=validated_data['password']
        )
        return user


class ProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'first_name',
            'last_name',
            'email'
        ]
        read_only_fields = ['id']


class LoginSerializer(TokenObtainPairSerializer):
    """Réponse de connexion : jetons JWT + informations de l'utilisateur.

    Sans cela, le frontend n'avait aucun moyen de connaître l'utilisateur
    connecté et affichait « undefined » dans la barre supérieure.
    """

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = ProfileSerializer(self.user).data
        return data


class ChangePasswordSerializer(serializers.Serializer):

    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_new_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context['request'].user

        if not user.check_password(attrs['current_password']):
            raise serializers.ValidationError({
                'current_password': 'Current password is incorrect.'
            })

        if attrs['new_password'] != attrs['confirm_new_password']:
            raise serializers.ValidationError({
                'confirm_new_password': 'Passwords do not match.'
            })

        if attrs['current_password'] == attrs['new_password']:
            raise serializers.ValidationError({
                'new_password': 'New password must be different.'
            })

        try:
            validate_password(attrs['new_password'], user=user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({
                'new_password': list(error.messages)
            })

        return attrs


class DeleteAccountSerializer(serializers.Serializer):

    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        user = self.context['request'].user

        if not user.check_password(value):
            raise serializers.ValidationError(
                'Incorrect password. Account deletion cancelled.'
            )

        return value


class FoodProfileSerializer(serializers.ModelSerializer):
    """
    Profil alimentaire : régime, allergies, restrictions et objectifs (US-06).
    """

    diet_label = serializers.CharField(
        source="get_diet_display",
        read_only=True
    )

    activity_label = serializers.CharField(
        source="get_activity_level_display",
        read_only=True
    )

    goal_label = serializers.CharField(
        source="get_goal_display",
        read_only=True
    )

    sex_label = serializers.SerializerMethodField()

    class Meta:
        model = FoodProfile

        fields = [
            "id",
            "diet",
            "diet_label",
            "allergies",
            "restrictions",
            "disliked_ingredients",
            "favorite_cuisines",
            "max_prep_time",
            "default_servings",
            "age",
            "sex",
            "sex_label",
            "weight_kg",
            "height_cm",
            "activity_level",
            "activity_label",
            "goal",
            "goal_label",
            "bmr",
            "tdee",
            "daily_calorie_target",
            "daily_protein_target",
            "daily_carbs_target",
            "daily_fat_target",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "diet_label",
            "sex_label",
            "activity_label",
            "goal_label",
            "bmr",
            "tdee",
            "daily_calorie_target",
            "daily_protein_target",
            "daily_carbs_target",
            "daily_fat_target",
            "updated_at",
        ]

    def get_sex_label(self, instance):
        return instance.get_sex_display() if instance.sex else ""

    def update(self, instance, validated_data):
        """
        Les objectifs nutritionnels sont recalculés automatiquement dès que
        les données morphologiques changent (Age, sexe, poids, taille,
        activité, objectif).
        """
        morpho_fields = {
            "age",
            "sex",
            "weight_kg",
            "height_cm",
            "activity_level",
            "goal",
        }

        instance = super().update(instance, validated_data)

        if morpho_fields & set(validated_data.keys()):
            instance.refresh_targets()

        return instance

    def _clean_list(self, value, field_name):
        """
        Normalise une liste de libellés libres :
        suppression des espaces, des doublons et des entrées vides.
        """
        if value is None:
            return []

        if not isinstance(value, list):
            raise serializers.ValidationError({
                field_name: "Ce champ doit être une liste de valeurs."
            })

        if len(value) > 30:
            raise serializers.ValidationError({
                field_name: "30 valeurs maximum sont autorisées."
            })

        cleaned = []
        seen = set()

        for item in value:
            if not isinstance(item, str):
                raise serializers.ValidationError({
                    field_name: "Chaque valeur doit être du texte."
                })

            label = " ".join(item.split())

            if not label:
                continue

            if len(label) > 60:
                raise serializers.ValidationError({
                    field_name: "Chaque valeur est limitée à 60 caractères."
                })

            key = label.lower()

            if key in seen:
                continue

            seen.add(key)
            cleaned.append(label)

        return cleaned

    def validate_allergies(self, value):
        return self._clean_list(value, "allergies")

    def validate_restrictions(self, value):
        return self._clean_list(value, "restrictions")

    def validate_disliked_ingredients(self, value):
        return self._clean_list(value, "disliked_ingredients")

    def validate_favorite_cuisines(self, value):
        return self._clean_list(value, "favorite_cuisines")

    def validate_max_prep_time(self, value):
        if value is not None and (value < 5 or value > 300):
            raise serializers.ValidationError(
                "Le temps de préparation doit être compris entre 5 et 300 minutes."
            )

        return value

    def validate_default_servings(self, value):
        if value is not None and (value < 1 or value > 12):
            raise serializers.ValidationError(
                "Le nombre de portions doit être compris entre 1 et 12."
            )

        return value

    def validate_age(self, value):
        if value is not None and (value < 10 or value > 100):
            raise serializers.ValidationError(
                "L'âge doit être compris entre 10 et 100 ans."
            )

        return value

    def validate_weight_kg(self, value):
        if value is not None and (value < 30 or value > 300):
            raise serializers.ValidationError(
                "Le poids doit être compris entre 30 et 300 kg."
            )

        return value

    def validate_height_cm(self, value):
        if value is not None and (value < 100 or value > 250):
            raise serializers.ValidationError(
                "La taille doit être comprise entre 100 et 250 cm."
            )

        return value
