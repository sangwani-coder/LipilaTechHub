from rest_framework import serializers
from smartskool.models import (
    Payment, Student, Classroom, Announcement, Communication)

from django.contrib.auth.models import User
from .models import School, UserSchool, Transaction, Payment
from django.contrib.auth import authenticate

from .utils import send_payment_request_to_api


class BatchTransactionSerializer(serializers.Serializer):
    transaction_id = serializers.CharField()
    payer_details = serializers.DictField()
    payment_details = serializers.ListField(
        child=serializers.DictField()
    )

    def validate(self, data):
        payer_details = data['payer_details']
        payment_details = data['payment_details']

        # Validate payer details
        if not payer_details.get('payer_msisdn'):
            raise serializers.ValidationError(
                {"payer_details": "Payer MSISDN is required."})
        if len(payer_details.get('payer_msisdn')) != 10:
            raise serializers.ValidationError(
                {"msisdn": "Invalid mobile number."})
        if payer_details.get('wallet_type') not in ["MTN", "AIRTEL"]:
            raise serializers.ValidationError(
                {"wallet_type": "Wallet type must be MTN or AIRTEL."})
        if payer_details.get('wallet_type') == "MTN":
            data['url'] = "http://localhost:8000/api/v1/transactions/mtn/?transaction=payment"

        elif payer_details.get('wallet_type') == "AIRTEL":
            data['url'] = "http://localhost:8000/api/v1/transactions/airtel/?transaction=payment"
        else:
            raise serializers.ValidationError(
                {"Provider": "The selected provider is not supported."})
        try:
            data['payer'] = User.objects.get(id=payer_details.get('payer'))
        except KeyError as e:
            data['payer'] = payer_details.get('payer_msisdn')
        except User.DoesNotExist:
            raise serializers.ValidationError({"user_id": "Invalid user id."})

        # Validate payment details
        for payment in payment_details:
            try:
                instance = Payment.objects.get(
                    payment_number=payment['payment_number'])
            except ValueError:
                raise serializers.ValidationError(
                    {"payment_number": f"Invalid payment number: {payment['payment_number']}"})
            except Payment.DoesNotExist:
                raise serializers.ValidationError(
                    {"payment_number": f"Invalid payment number: {payment['payment_number']}"})
            if float(payment['amount']) < 20:
                raise serializers.ValidationError(
                    {"amount": "Amount must be greater than twenty."})
            # Ensure the payment isn't already fully paid
            if float(instance.total_paid) + float(payment['amount']) > float(instance.amount_due):
                raise serializers.ValidationError(
                    {"amount": f"Payment: {payment['payment_number']} exceeds the amount due."})

        return data

    def create(self, validated_data):
        payer_details = validated_data['payer_details']
        payment_details = validated_data['payment_details']
        transactions = []
        total_amount = sum(float(payment['amount'])
                           for payment in payment_details)

        # Send the payment request to the third-party API
        response = send_payment_request_to_api(
            amount=str(total_amount),
            reference=validated_data.get('reference'),
            payment_details={
                "payer_msisdn": validated_data.get('payer_details')['payer_msisdn'],
                "wallet_type": validated_data.get('payer_details')['wallet_type'],
                "payment_description": "Batch payment.",
                "payment_id": validated_data.get('transaction_id'),
                "url": validated_data.get('url')
            },
        )
        # Handle API response
        if not response.get('success'):
            raise serializers.ValidationError(
                {"api": "Payment request failed."})

        for payment in payment_details:
            transaction = Transaction.objects.create(
                reference=response.get('reference'),
                payment=Payment.objects.get(
                    payment_number=payment['payment_number']),
                amount=float(payment['amount']),
                payer_msisdn=payer_details['payer_msisdn'],
                wallet_type=payer_details['wallet_type'],
                status='SUCCESSFUL',
                payer=validated_data['payer'],
            )
            transactions.append(transaction)

        return transactions, total_amount


class TransactionSerializer(serializers.ModelSerializer):
    payment_number = serializers.IntegerField(write_only=True)
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        model = Transaction
        fields = ['id', 'payment_number', 'amount',
                  'payer_msisdn', 'wallet_type']

    def validate(self, data):
        # Validate the payment exists
        try:
            payment = Payment.objects.get(
                payment_number=data['payment_number'])
        except Payment.DoesNotExist:
            raise serializers.ValidationError(
                {"payment_id": "Invalid payment ID."})
        except KeyError as e:
            raise serializers.ValidationError({"user_id": "Invalid user id."})

        try:
            data['payer'] = User.objects.get(id=data['payer'])
        except KeyError as e:
            data['payer'] = data['payer_msisdn']
        except User.DoesNotExist:
            raise serializers.ValidationError({"user_id": "Invalid user id."})

        # Check that the amount is valid
        if data['amount'] < 20:
            raise serializers.ValidationError(
                {"amount": "Amount must be greater than twenty."})

        # Ensure the payment isn't already fully paid
        if payment.total_paid + data['amount'] > payment.amount_due:
            raise serializers.ValidationError(
                {"amount": "Payment exceeds the amount due."})

        if len(data['payer_msisdn']) != 10:
            raise serializers.ValidationError(
                {"msisdn": "Invalid mobile number."})

        if data['wallet_type'] == "MTN":
            data['url'] = "http://localhost:8000/api/v1/transactions/mtn/?transaction=payment"

        elif data['wallet_type'] == "AIRTEL":
            data['url'] = "http://localhost:8000/api/v1/transactions/airtel/?transaction=payment"
        else:
            raise serializers.ValidationError(
                {"Provider": "The selected provider is not supported."})

        data['payment'] = payment
        return data

    def create(self, validated_data):
        # Send the payment request to the third-party API
        response = send_payment_request_to_api(
            amount=str(validated_data['amount']),
            reference=validated_data.get('reference'),
            payment_details={
                "wallet_type": validated_data['wallet_type'],
                "payment_description": validated_data['payment'].description,
                "payment_id": validated_data['payment'].payment_number,
                "payer_msisdn": validated_data['payer_msisdn'],
                "url": validated_data['url']
            },
        )

        # Handle API response
        if not response.get('success'):
            raise serializers.ValidationError(
                {"api": "Payment request failed."})

        # Create the transaction
        transaction = Transaction.objects.create(
            payment=validated_data['payment'],
            amount=validated_data['amount'],
            reference=response.get('reference'),
            status='SUCCESSFUL',
            payer_msisdn=validated_data['payer_msisdn'],
            wallet_type=validated_data['wallet_type'],
            payer=validated_data['payer'],
        )
        return transaction


class AssignUserToSchoolSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    school_id = serializers.IntegerField()
    role = serializers.ChoiceField(choices=["admin", "teacher", "staff"])

    def validate(self, data):
        # Check if the user exists
        try:
            data['user'] = User.objects.get(id=data['user_id'])
        except User.DoesNotExist:
            raise serializers.ValidationError(
                {"user_id": "User does not exist."})

        # Check if the school exists
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "School does not exist."})

        # Check if the user is already assigned to the school
        if UserSchool.objects.filter(user=data['user'], school=data['school']).exists():
            raise serializers.ValidationError(
                {"userschool": "User is already assigned to this school."})

        return data

    def create(self, validated_data):
        # Create and return the UserSchool record
        return UserSchool.objects.create(
            user=validated_data['user'],
            school=validated_data['school'],
            role=validated_data['role']
        )


class CreateaSchoolSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)
    school_email = serializers.EmailField()
    school_name = serializers.CharField(max_length=255, required=False)
    school_address = serializers.CharField()
    school_phone = serializers.CharField(max_length=15)

    def validate(self, data):
        # Check if the username already exists
        if User.objects.filter(username=data['username']).exists():
            raise serializers.ValidationError(
                {"username": "This username is already taken."})

        # Check if the email already exists
        if User.objects.filter(email=data['school_email']).exists():
            raise serializers.ValidationError(
                {"email": "A user with this email already exists."})

            # Check if the school exists
        if School.objects.filter(school_name=data['school_name']).exists():
            raise serializers.ValidationError(
                {"school": "School by that name exists."})

        return data

    def create(self, validated_data):
        # Create the user
        user = User.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data.get('firstname', ''),
            last_name=validated_data.get('lastname', ''),
            password=validated_data['password'],
            email=validated_data['school_email']
        )
        # Create the school
        school = School.objects.create(
            school_name=validated_data['school_name'],
            school_address=validated_data['school_address'],
            school_phone=validated_data['school_phone'],
            school_email=validated_data['school_email'],
            owner=user
        )

        return user, school


class CreateUserSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)
    email = serializers.EmailField()
    school_id = serializers.IntegerField(required=False)
    firstname = serializers.CharField(max_length=255, required=False)
    lastname = serializers.CharField(max_length=255, required=False)
    teacher_subject = serializers.CharField(max_length=255, required=False)
    date_hired = serializers.DateField(required=False)
    address = serializers.CharField()
    phone = serializers.CharField(max_length=15)
    role = serializers.CharField(max_length=15)

    def validate(self, data):
        # Check if the username already exists
        if User.objects.filter(username=data['username']).exists():
            raise serializers.ValidationError(
                {"username": "This username is already taken."})

        # Check if the email already exists
        if User.objects.filter(email=data['email']).exists():
            raise serializers.ValidationError(
                {"email": "A user with this email already exists."})

        # Check if the school exists
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "School does not exist."})

        return data

    def create(self, validated_data):
        # Create the user
        user = User.objects.create_user(
            username=validated_data['username'],
            first_name=validated_data.get('firstname', ''),
            last_name=validated_data.get('lastname', ''),
            password=validated_data['password'],
            email=validated_data['email']
        )
        role = UserSchool.objects.create(
            user=user,
            school=validated_data['school'],
            role=validated_data['role']
        )
        return user, role


class RootUserLoginSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        # Authenticate the admin user
        user = authenticate(
            username=data['username'], password=data['password'])
        if user is None:
            raise serializers.ValidationError(
                {"non_field_errors": "Invalid email or password."})

        # Ensure the user is a superuser
        try:
            data['school'] = School.objects.get(owner=user)
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"non_field_errors": "Access restricted to admin users."})

        data['user'] = user
        return data


class LoginSerializer(serializers.Serializer):
    school_id = serializers.IntegerField()
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        # Check if the school exists
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "Invalid school ID."})

        # Authenticate the user
        user = authenticate(
            username=data['username'], password=data['password'])
        if user is None:
            raise serializers.ValidationError(
                {"non_field_errors": "Invalid username or password."})

        # Check if the user belongs to the school
        if not UserSchool.objects.filter(user=user, school=data['school']).exists():
            raise serializers.ValidationError(
                {"non_field_errors": "User is not associated with this school."})

        data['user'] = user
        return data


class ClassPaymentSerializer(serializers.Serializer):
    class_id = serializers.IntegerField()
    school_id = serializers.IntegerField()
    amount = serializers.FloatField()
    purpose = serializers.CharField(max_length=255, required=False)
    term = serializers.CharField(max_length=50, required=False)
    description = serializers.CharField(max_length=500, required=False)

    def validate(self, data):

        # Validate school
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "School does not exist."})

        # Validate amount
        if data['amount'] <= 0:
            raise serializers.ValidationError(
                {"amount": "Amount must be greater than zero."})

        return data


class PaymentSerializer(serializers.ModelSerializer):
    school_id = serializers.IntegerField()
    student_id = serializers.IntegerField()

    class Meta:
        model = Payment
        fields = [
            "id", "school_id", "student_id", "amount_due", "created_at", "status",
            "purpose", "term", "description"
        ]
        read_only_fields = ["id", "created_at", "status"]

    def validate(self, data):
        # Validate school
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "School does not exist."})

        # Validate student
        try:
            data['student'] = Student.objects.get(id=data['student_id'])
        except Student.DoesNotExist:
            raise serializers.ValidationError(
                {"student_id": "Student does not exist."})

        # Validate amount
        if data['amount_due'] <= 0:
            raise serializers.ValidationError(
                {"amount_due": "Amount must be greater than zero."})

        return data

    def create(self, validated_data):
        # Remove write-only fields (school_id, student_id) from validated_data
        validated_data.pop("school_id", None)
        validated_data.pop("student_id", None)
        return super().create(validated_data)


class StudentSerializer(serializers.ModelSerializer):
    sponsor_id = serializers.IntegerField(required=False, allow_null=True)
    school_id = serializers.IntegerField()
    classroom_id = serializers.IntegerField(required=False)
    created_at = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Student
        fields = [
            'id', 'first_name', 'last_name', 'sex', 'date_of_birth',
            'school_id', 'sponsor_id', 'classroom_id', 'created_at',
        ]
        read_only_fields = ['created_at']

    def validate(self, data):
        # Validate school
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "School does not exist."})
        except KeyError as e:
            if e.args[0] == 'school_id':
                raise serializers.ValidationError(
                    {"school_id": "School id is required."})

        # Validate classroom
        try:
            data['classroom'] = Classroom.objects.get(id=data['classroom_id'])
        except Classroom.DoesNotExist:
            raise serializers.ValidationError(
                {"classroom_id": "Classroom does not exist."})
        except KeyError as e:
            if e.args[0] == 'classroom_id':
                pass

        # Validate sponsor if provided
        sponsor_id = data.get('sponsor_id')
        if sponsor_id:
            try:
                data['sponsor'] = UserSchool.objects.get(id=sponsor_id)
            except UserSchool.DoesNotExist:
                raise serializers.ValidationError(
                    {"sponsor_id": "Sponsor does not exist."})
        else:
            # Create self-sponsorship if no sponsor is provided
            # Assuming authenticated user as the sponsor
            user = self.context['request'].user
            sponsor, _ = UserSchool.objects.get_or_create(
                user=user,
                defaults={'phone': '', 'address': 'Self-sponsored'}
            )
            data['sponsor'] = sponsor

        return data

    def create(self, validated_data):
        return Student.objects.create(
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            sex=validated_data['sex'],
            date_of_birth=validated_data['date_of_birth'],
            school=validated_data['school'],
            sponsor=validated_data['sponsor'],
            classroom=validated_data['classroom'] if 'classroom' in validated_data else None
        )


class ClassroomSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    tuition_fee = serializers.IntegerField()
    school_id = serializers.IntegerField(write_only=True)
    teacher_id = serializers.IntegerField(write_only=True, required=False)
    name = serializers.CharField(max_length=150)
    grade = serializers.CharField(max_length=150)
    teacher = serializers.CharField(
        source="UserSchool.user.username", read_only=True, required=False)  # Output only
    school = serializers.CharField(
        source="school.school_name", read_only=True)  # Output only

    def validate(self, data):
        # Validate school
        try:
            data['school'] = School.objects.get(school_id=data['school_id'])
        except School.DoesNotExist:
            raise serializers.ValidationError(
                {"school_id": "Invalid school ID."})
        except KeyError as e:
            if e.args[0] == 'school_id':
                raise serializers.ValidationError(
                    {"school_id": "School id is required."})

        # Validate teacher if provided
        try:
            data['teacher_id']
            data['teacher'] = UserSchool.objects.get(id=data['teacher_id'])
        except UserSchool.DoesNotExist:
            raise serializers.ValidationError(
                {"teacher_id": "Invalid teacher ID."})
        except KeyError as e:
            if e.args[0] == 'teacher_id':
                data['teacher'] = None

        return data

    def create(self, validated_data):
        school = validated_data.pop('school')
        teacher = validated_data.pop('teacher', None)
        classroom = Classroom.objects.create(
            name=validated_data['name'],
            school=school,
            grade=validated_data['grade'],
            teacher=teacher,
            tuition_fee=validated_data['tuition_fee']
        )
        return classroom

    def update(self, instance, validated_data):
        # school = validated_data.pop('school')
        teacher = validated_data.pop('teacher', None)
        instance.name = validated_data.get(
            'name', instance.name)  # Ensure it's not a tuple
        instance.grade = validated_data.get('grade', instance.grade)
        instance.teacher = teacher
        instance.save()
        return instance


class AnnouncementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Announcement
        fields = ['id', 'title', 'message', 'date']


class StudentProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        # Include necessary progress-related fields
        fields = ['id', 'name', 'progress']


class CommunicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Communication
        fields = ['id', 'title', 'message', 'date']
