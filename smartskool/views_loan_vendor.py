from django.contrib.auth.models import User
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from .models import LoanVendor, Loan, LoanRepayment
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .serializers import LoanSerializer, LoanVendorSerializer, LoanRePrimayPaymentSerializer


class LoanRepaymentView(APIView):
    queryset = LoanRepayment.objects.all()
    serializer_class = LoanRePrimayPaymentSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            repayment = serializer.save()
            return Response({
                "message": "Repayment successful.",
                "data": LoanRePrimayPaymentSerializer(repayment).data
            }, status=status.HTTP_201_CREATED)
        return Response({
            "message": "Loan repayment failed.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class RegisterLoanVendorView(APIView):
    queryset = LoanVendor.objects.all()
    serializer_class = LoanVendorSerializer

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            loan_vendor = serializer.save()
            return Response({
                "message": "Loan vendor created successfully.",
                "data": LoanVendorSerializer(loan_vendor).data
            }, status=status.HTTP_201_CREATED)
        return Response({
            "message": "Failed to create loan vendor.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)


class RequestLoanView(APIView):
    queryset = Loan.objects.all()
    serializer_class = LoanSerializer

    def post(self, request, *args, **kwargs):
        data = request.data
        serializer = self.serializer_class(data=request.data)
        if serializer.is_valid():
            try:
                borrower = User.objects.get(id=data.get("borrower"))
                loan = Loan.objects.create(
                    borrower=borrower,
                    amount=data.get("amount"),
                    interest_rate=data.get("interest_rate"),
                    repayment_term_months=data.get("repayment_term_months"),
                    purpose=data.get("purpose"),
                )
                serializer = self.get_serializer(loan)
                return Response(serializer.data, status=status.HTTP_201_CREATED)
            except (User.DoesNotExist, LoanVendor.DoesNotExist) as e:
                return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "message": "Failed to create loan application.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
