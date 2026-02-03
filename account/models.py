from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

# Create your models here.

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile') 
    reset_password_token = models.CharField(max_length=100, blank=True, default="")
    reset_password_expire = models.DateTimeField(null=True, blank=True)

@receiver(post_save, sender=User)
def save_profile(sender, instance, created, **kwargs):
    #sender model that sent signal, instance this is object that was saved the user, created if user is new the TRUE if update the False, **kwargs only additional argument that are not use here

    print(instance)
    
    user = instance
    if created:
        profile = Profile(user=user)
        profile.save()
        # If a new user was created → make a new profile. If the user was only updated → do nothing.


