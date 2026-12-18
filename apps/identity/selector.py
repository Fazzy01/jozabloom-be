from apps.identity.models import AuthToken


def filter_auth_token(**kwargs):
    return AuthToken.objects.filter(**kwargs)
