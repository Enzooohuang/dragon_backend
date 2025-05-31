from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

@api_view(['POST'])
def email_login(request):
    if request.method == 'POST':
        email = request.data.get('email')
        password = request.data.get('password')
        return Response({'status': 'success', 'message': 'Login successful.'}, status=status.HTTP_200_OK)