from rest_framework import serializers

from .models import Member


class MemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        fields = ["id", "member_id", "name", "email", "phone_number", "address", "membership_date"]
