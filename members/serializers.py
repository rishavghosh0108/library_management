from rest_framework import serializers

from .models import Member


class MemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        fields = ["id", "member_id", "name", "email", "phone_number", "address", "membership_date"]
    
    def to_representation(self, instance):
        # Allow view-level context to restrict fields if needed later.
        return super().to_representation(instance)
