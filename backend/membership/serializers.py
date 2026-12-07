from decimal import Decimal

from rest_framework import serializers

from .models import Member, MembershipApplication, Payment


class MemberSerializer(serializers.ModelSerializer):
    class Meta:
        model = Member
        exclude = ["created_at"]


class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = MembershipApplication
        exclude = ["member"]


class PaymentSerializer(serializers.ModelSerializer):
    member_name = serializers.CharField(source="member.name", read_only=True)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"))

    class Meta:
        model = Payment
        exclude = ["created_at"]
