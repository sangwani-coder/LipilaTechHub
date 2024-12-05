from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status


from .serializers import BatchTransactionSerializer

class BatchTransactionCreateView(APIView):
    def post(self, request):
        serializer = BatchTransactionSerializer(data=request.data)
        if serializer.is_valid():
            transactions, total = serializer.save()
            response_data = [
                {
                    "id": transaction.id,
                    "amount": transaction.amount,
                    "payment_number": transaction.payment.payment_number,
                    "status": transaction.status,
                }
                for transaction in transactions
            ]
            return Response({
                "Total_paid": total,
                "message": "Transactions created successfully.",
                "data": response_data,
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
