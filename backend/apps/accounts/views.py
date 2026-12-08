from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from activity_logs.models import ActionChoices, ModuleChoices
from activity_logs.services import log_activity
from .serializers import LoginSerializer, UserMeSerializer, PasswordChangeSerializer
from .permissions import IsAuthenticatedApplicationUser


class CSRFInitView(APIView):
    """
    Endpoint to initialize the CSRF cookie for clients.
    """
    permission_classes = [AllowAny]

    @extend_schema(responses={200: dict})
    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        token = get_token(request)
        return Response({'csrfToken': token, 'detail': 'CSRF cookie initialized.'}, status=status.HTTP_200_OK)


class LoginView(APIView):
    """
    Common login endpoint for React application users (School Admin, Principal, Teacher, Parent, Student, etc.).
    SUPER ADMIN ACCOUNTS ARE EXPLICITLY REJECTED and instructed to use Django Admin (/admin/).
    """
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    @extend_schema(request=LoginSerializer, responses={200: UserMeSerializer})
    def post(self, request):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)

        username = serializer.validated_data['username']
        password = serializer.validated_data['password']

        user = authenticate(request, username=username, password=password)

        if user is None:
            # Check if user exists and password is correct to distinguish deactivated accounts
            from django.contrib.auth import get_user_model
            UserModel = get_user_model()
            try:
                candidate = UserModel.objects.get_by_natural_key(username)
                if candidate.check_password(password) and not candidate.is_active:
                    try:
                        log_activity(
                            actor=candidate,
                            action=ActionChoices.LOGIN_FAILED,
                            module=ModuleChoices.AUTH,
                            entity_type='User',
                            entity_id=str(candidate.id),
                            entity_display=username,
                            description=f"Login attempt on deactivated account '{username}'.",
                            metadata={'username': username, 'reason': 'Account deactivated'},
                            request=request
                        )
                    except Exception:
                        pass
                    return Response(
                        {'detail': 'Account has been deactivated. Please contact your school administrator.'},
                        status=status.HTTP_403_FORBIDDEN
                    )
            except UserModel.DoesNotExist:
                pass

            try:
                log_activity(
                    actor=None,
                    action=ActionChoices.LOGIN_FAILED,
                    module=ModuleChoices.AUTH,
                    entity_type='User',
                    entity_display=username,
                    description=f"Failed login attempt for username '{username}'.",
                    metadata={'username': username, 'reason': 'Invalid credentials'},
                    request=request
                )
            except Exception:
                pass

            return Response(
                {'detail': 'Invalid username or password.'},
                status=status.HTTP_401_UNAUTHORIZED
            )

        if not user.is_active:
            try:
                log_activity(
                    actor=user,
                    action=ActionChoices.LOGIN_FAILED,
                    module=ModuleChoices.AUTH,
                    entity_type='User',
                    entity_id=str(user.id),
                    entity_display=user.username,
                    description=f"Login attempt on inactive account '{user.username}'.",
                    metadata={'username': user.username, 'reason': 'Account inactive'},
                    request=request
                )
            except Exception:
                pass
            return Response(
                {'detail': 'Account has been deactivated. Please contact your school administrator.'},
                status=status.HTTP_403_FORBIDDEN
            )

        # STRICT SECURITY ENFORCEMENT: Super Admin accounts must NOT log in through the React frontend
        if user.is_superuser:
            try:
                log_activity(
                    actor=user,
                    action=ActionChoices.LOGIN_FAILED,
                    module=ModuleChoices.AUTH,
                    entity_type='User',
                    entity_id=str(user.id),
                    entity_display=user.username,
                    description=f"Superuser login attempt for '{user.username}' rejected from React application.",
                    metadata={'username': user.username, 'reason': 'Super Admin restricted to Django Admin'},
                    request=request
                )
            except Exception:
                pass
            return Response(
                {
                    'detail': 'Super Admin accounts are restricted to the Django Admin panel (/admin/) and cannot access the React frontend application.'
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # Establish session for application user
        login(request, user)

        log_activity(
            actor=user,
            action=ActionChoices.LOGIN,
            module=ModuleChoices.AUTH,
            entity_type='User',
            entity_id=str(user.id),
            entity_display=user.username,
            description=f"User '{user.username}' successfully logged in.",
            request=request
        )

        user_serializer = UserMeSerializer(user, context={'request': request})
        data = dict(user_serializer.data)
        data['csrfToken'] = get_token(request)
        return Response(data, status=status.HTTP_200_OK)


class CurrentUserView(APIView):
    """
    Retrieve profile details, status, and assigned application roles for the authenticated user.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = UserMeSerializer

    @extend_schema(responses={200: UserMeSerializer})
    def get(self, request):
        user = request.user
        if user.is_superuser:
            return Response(
                {'detail': 'Super Admin accounts do not have a React application profile.'},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = UserMeSerializer(user, context={'request': request})
        return Response(serializer.data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """
    Terminate authenticated session.
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: dict})
    def post(self, request):
        user = request.user
        log_activity(
            actor=user,
            action=ActionChoices.LOGOUT,
            module=ModuleChoices.AUTH,
            entity_type='User',
            entity_id=str(user.id) if hasattr(user, 'id') else "",
            entity_display=getattr(user, 'username', 'user'),
            description=f"User '{getattr(user, 'username', 'user')}' logged out.",
            request=request
        )
        logout(request)
        return Response({'detail': 'Successfully logged out.'}, status=status.HTTP_200_OK)


class PasswordChangeView(APIView):
    """
    Allow authenticated application users to securely change their password.
    """
    permission_classes = [IsAuthenticatedApplicationUser]
    serializer_class = PasswordChangeSerializer

    @extend_schema(request=PasswordChangeSerializer, responses={200: dict})
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)

        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()

        # Keep the user logged in after password change
        update_session_auth_hash(request, user)

        log_activity(
            actor=user,
            action=ActionChoices.UPDATE,
            module=ModuleChoices.AUTH,
            entity_type='User',
            entity_id=str(user.id),
            entity_display=user.username,
            description=f"User '{user.username}' changed their password.",
            changes={'password': {'old': '[REDACTED]', 'new': '[REDACTED]'}},
            request=request
        )

        return Response({'detail': 'Password changed successfully.'}, status=status.HTTP_200_OK)
