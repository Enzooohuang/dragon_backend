from django.contrib.auth import authenticate, login, logout
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from .models import CustomUser

@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    email = request.data.get('email')
    password = request.data.get('password')
    username = request.data.get('username')
    
    if not email or not password or not username:
        return Response({
            'error': 'Email, password, and username are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    if CustomUser.objects.filter(email=email).exists():
        return Response({
            'error': 'User with this email already exists'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Use create_user to properly hash the password
        user = CustomUser.objects.create_user(
            email=email,
            username=username,
            password=password
        )
        
        # Automatically log in the user after signup
        # Specify the backend since we have multiple authentication backends
        user.backend = 'django.contrib.auth.backends.ModelBackend'
        login(request, user)
        
        # Force session save
        request.session.save()
        
        # Create response with proper headers for session cookies
        response = Response({
            'status': 'success',
            'message': 'User created and logged in successfully',
            'user': {
                'id': user.id,
                'email': user.email,
                'username': user.username
            }
        }, status=status.HTTP_201_CREATED)
        
        # Ensure cookies are allowed for cross-origin requests
        response["Access-Control-Allow-Credentials"] = "true"
        return response
    except Exception:
        return Response({
            'error': 'Failed to create user'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def email_login(request):
    email = request.data.get('email')
    password = request.data.get('password')
    
    if not email or not password:
        return Response({
            'error': 'Email and password are required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    user = authenticate(request, username=email, password=password)
    
    if user is not None:
        login(request, user)
        
        # Force session save
        request.session.save()
        
        # Create response with proper headers for session cookies
        response = Response({
            'status': 'success',
            'message': 'Login successful',
            'user': {
                'id': user.id,
                'email': user.email,
                'username': user.username
            }
        }, status=status.HTTP_200_OK)
        
        # Ensure cookies are allowed for cross-origin requests
        response["Access-Control-Allow-Credentials"] = "true"
        return response
    else:
        return Response({
            'error': 'Invalid credentials'
        }, status=status.HTTP_401_UNAUTHORIZED)

@api_view(['POST', 'GET'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    logout(request)
    return Response({
        'status': 'success',
        'message': 'Logged out successfully'
    }, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_auth(request):
    return Response({
        'authenticated': True,
        'user': {
            'id': request.user.id,
            'email': request.user.email,
            'username': request.user.username
        }
    }, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([AllowAny])
def check_session(request):
    if request.user.is_authenticated:
        response = Response({
            'authenticated': True,
            'user': {
                'id': request.user.id,
                'email': request.user.email,
                'username': request.user.username
            }
        }, status=status.HTTP_200_OK)
    else:
        response = Response({
            'authenticated': False
        }, status=status.HTTP_200_OK)
    
    # Ensure CORS headers for credentials
    response["Access-Control-Allow-Credentials"] = "true"
    return response

@api_view(['GET'])
@permission_classes([AllowAny])
def google_auth(_request):
    return Response({
        'google_auth_url': '/userauth-api/auth/login/google-oauth2/'
    }, status=status.HTTP_200_OK)

@api_view(['GET'])
@permission_classes([AllowAny])
def google_callback(request):
    if request.user.is_authenticated:
        return Response({
            'status': 'success',
            'message': 'Google authentication successful',
            'user': {
                'id': request.user.id,
                'email': request.user.email,
                'username': request.user.username
            }
        }, status=status.HTTP_200_OK)
    else:
        return Response({
            'error': 'Google authentication failed'
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([AllowAny])
def csrf_token(request):
    from django.middleware.csrf import get_token
    token = get_token(request)
    return Response({'csrfToken': token})

