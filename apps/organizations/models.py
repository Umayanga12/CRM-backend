from django.db import models


class Organization(models.Model):
    PLAN_CHOICES = [
        ('Basic', 'Basic'),
        ('Pro', 'Pro'),
        ('Enterprise', 'Enterprise'),
    ]

    name = models.CharField(max_length=255, unique=True)
    subscription_plan = models.CharField(
        max_length=10,
        choices=PLAN_CHOICES,
        default='Basic',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
