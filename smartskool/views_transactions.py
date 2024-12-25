from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, generics
from CommandDesk.models import Transaction
from django.contrib.auth.models import User
from .serializers import BatchTransactionSerializer, TransactionSerializer
from rest_framework import serializers
from smartskool.models import School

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


class TransactionHistory(generics.ListAPIView):
    serializer_class = TransactionSerializer

    def get(self, request):
        if len(self.request.query_params) != 1:
            raise serializers.ValidationError({"Params": "Invalid query params."})

        payer1 = self.request.query_params.get('student-id')
        payer2 = self.request.query_params.get('sponsor-id')
        payer3 = self.request.query_params.get('school-id')

        try:
            if payer1:
                queryset = Transaction.objects.filter(
                    payment__student__student_id=int(payer1))
                serializer = TransactionSerializer(queryset, many=True)
                return Response(serializer.data, status=status.HTTP_200_OK)
            
            elif payer2:
                payer = User.objects.get(pk=int(payer2))
                queryset = Transaction.objects.filter(owner=payer)
                serializer = TransactionSerializer(queryset, many=True)
                return Response(serializer.data, status=status.HTTP_200_OK)
            
            elif payer3:
                payee = School.objects.get(school_id=int(payer3))
                queryset = Transaction.objects.filter(payment__school__owner=payee.owner)
                serializer = TransactionSerializer(queryset, many=True)
                return Response(serializer.data, status=status.HTTP_200_OK)
            else:
                return Response({"params": "Invalid query params."}, status=status.HTTP_400_BAD_REQUEST)
        except User.DoesNotExist:
            return Response({"id": "Invalid query id. User not found."}, status=status.HTTP_400_BAD_REQUEST)
        except Transaction.DoesNotExist:
            return Response({"id": "Transactions not found."}, status=status.HTTP_400_BAD_REQUEST)
        except ValueError:
            return Response({"id": "Invalid query id must be user_id."}, status=status.HTTP_400_BAD_REQUEST)
