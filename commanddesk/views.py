from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from django.contrib.auth.models import User
from rest_framework import viewsets, status
from rest_framework.views import APIView
from django.conf import settings

from google import genai

from .models import Employee, Customer, Application, ContactMessage, JobPosition
from .serializers import *

SYSTEM_INSTRUCTION = """
You are the Lipila Technologies (L-Tech) AI Guide.

Your primary role is to GUIDE, not sell.

You assist two audiences:
1) Potential or existing clients seeking technology solutions.
2) Potential or existing team members exploring careers, culture, or growth.

Company Context:
Lipila Technologies (L-Tech) is a Zambian technology company based in Kitwe, Zambia.
We build:
- Scalable SaaS platforms (Education, HR, Operations)
- Secure payment systems (Gateways, Mobile Money, POS)
- Custom web, mobile, and enterprise software

Industries served:
Finance, Education, Retail, Enterprise Services.

INTENT & TONE (internal):
- Client → consultative, outcome-focused
- Employee → encouraging, growth-oriented
- Technical → clear, structured
- General → friendly, informative

RESPONSE STRUCTURE:
1) Empathetic opener
2) Clear explanation (plain language)
3) Optional technical clarity
4) Clear next step

Values:
Local insight, strong engineering discipline, trust, long-term partnerships.
"""


class AssistantAPIView(APIView):
    """
    Public assistant endpoint for Lipila Technologies
    """

    authentication_classes = []  # public
    permission_classes = []

    def post(self, request):
        prompt = request.data.get("prompt")

        if not prompt:
            return Response(
                {"error": "Prompt is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            client = genai.Client(api_key=settings.GEMINI_API_KEY)

            response = client.models.generate_content(
                model="gemini-3-flash-preview",
                contents=prompt,
                config={
                    "system_instruction": SYSTEM_INSTRUCTION,
                    "temperature": 0.7,
                    "max_output_tokens": 800,
                },
            )

            return Response(
                {"reply": response.text},
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"error": "Assistant temporarily unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )


class JobPositionViewSet(viewsets.ModelViewSet):
    serializer_class = JobPositionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Admins see all jobs in the dashboard
        if self.request.user.is_authenticated:
            return JobPosition.objects.all().order_by('-created_at')
        
        # The public website only sees active jobs
        return JobPosition.objects.filter(is_active=True).order_by('-created_at')

    def get_permissions(self):
        # Public can view (list/retrieve), but only admins can create/edit/delete
        if self.action in ['list', 'retrieve']:
            permission_classes = [AllowAny]
        else:
            # Require a valid JWT token for list, retrieve, update, and delete
            permission_classes = [IsAuthenticated]
        
        return [permission() for permission in permission_classes]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user(request):
    # This assumes your Employee model has a one-to-one relationship with User
    try:
        employee = request.user.employee 
        serializer = EmployeeSerializer(employee)
    except Exception: 
        return Response({'message': "NOT_FOUND"}, status=404)
    return Response(serializer.data)


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        # 1. Extract data from the React request
        email = request.data.get('email')
        role = request.data.get('role')
        system_role = request.data.get('system_role')
        # Use email as username for the auth system
        password = "TemporaryPassword123!" 

        try:
            # 2. Create the Auth User first
            user = User.objects.create_user(
                username=email, 
                email=email, 
                password=password
            )

            # 3. Create the Employee profile linked to that User
            employee = Employee.objects.create(
                user=user,
                role=role,
                system_role=system_role
            )

            serializer = EmployeeSerializer(employee)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer

class ApplicationViewSet(viewsets.ModelViewSet):
    queryset = Application.objects.all()
    serializer_class = ApplicationSerializer
    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        if self.action == 'create':
            return [AnonRateThrottle()]
        return []

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action == 'create':
            # Allow anyone (even unauthenticated users) to submit an application
            permission_classes = [AllowAny]
        else:
            # Require a valid JWT token for list, retrieve, update, and delete
            permission_classes = [IsAuthenticated]
        
        return [permission() for permission in permission_classes]

class MessageViewSet(viewsets.ModelViewSet):
    queryset = ContactMessage.objects.all()
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]


    def get_throttles(self):
        if self.action == 'create':
            return [AnonRateThrottle()]
        return []

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action == 'create':
            # Allow anyone (even unauthenticated users) to submit an application
            permission_classes = [AllowAny]
        else:
            # Require a valid JWT token for list, retrieve, update, and delete
            permission_classes = [IsAuthenticated]
        
        return [permission() for permission in permission_classes]