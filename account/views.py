import email
from django.shortcuts import get_object_or_404, render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from .serializers import SignUpSerializer , UserSerializer
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password
from rest_framework.permissions import IsAuthenticated
from django.utils.crypto import get_random_string
from datetime import datetime, timedelta
from django.core.mail import send_mail
from utils.helpers import get_current_host

# Create your views here.
@api_view(['POST'])
def register(request):

    data = request.data

    user = SignUpSerializer(data = data)

    if user.is_valid():
        
        if not User.objects.filter(username = data['username']).exists():
            user = User.objects.create(
            username = data['username'],
            email = data['email'],
            first_name = data['first_name'],
            last_name = data['last_name'],
            password = make_password(data['password'])
        )
            return Response({'message': 'User Registered Successfully'})
        
        else:
            return Response({'message': 'Username already exists'})
            
    else:
        return Response(user.errors)
    
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def current_user(request):
    user = UserSerializer(request.user)
    return Response(user.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_user(request):
    user = request.user
    data = request.data

    user.first_name = data.get('first_name', user.first_name)
    user.last_name = data.get('last_name', user.last_name)
    user.email = data.get('email', user.email)

    if data.get('password'):
        user.password = make_password(data['password'])

    user.save()

    serializer = UserSerializer(user)

    return Response(serializer.data)




@api_view(['POST'])
def forgot_password(request):
    data = request.data

    user = get_object_or_404(User, email = data['email'])

    token = get_random_string(length=50)

    expire_date = datetime.now() + timedelta(minutes=30)

    user.profile.reset_password_token = token
    user.profile.reset_password_expire = expire_date
    user.profile.save()

    host  = get_current_host(request)

    link = "{host}/account/user/reset_password/{token}/".format(host = host, token = token)
    # send email logic here with the link

    body = "Click the following link to reset your password : {link}".format(link=link)

    send_mail(
        "Password Reset Request",
        body,
        "noreply@eshop.com",
        [data['email']],
    )

    return Response({'message' : 'Password reset link has been sent to your email {email}'.format(email = data['email'])})


@api_view(['POST'])
def reset_password(request, token):

    data = request.data

    user = get_object_or_404(User, profile__reset_password_token = token)
    # This looks up a User whose related Profile object has a matching reset_password_token.The profile__ part uses Django’s double underscore syntax to look through the OneToOne relationship between User and Profile.

    if user.profile.reset_password_expire.replace(tzinfo = None) < datetime.now():
        # .replace(tzinfo=None) is used to make sure both times are timezone-neutral for comparison.

        return Response({'message '  : 'Reset password link has expired'}, status=400)
    
    if data['password'] != data['confirm_password']:

        return Response({'message ' : 'Password and Confirm Password do not match'}, status=400)
    
    user.password = make_password(data['password'])
    user.profile.reset_password_token = ""
    user.profile.reset_password_expire = None
    user.profile.save() 
    user.save()

    return Response({'meassage' : 'Password has been reset successfully'})
    
