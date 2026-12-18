from django.urls import path, include

urlpatterns = [
    path("identity/", include("apps.identity.urls")),
    path("user/", include("apps.user.urls")),
    path("salon/", include("apps.salon.urls")),
    path("shop/", include("apps.shop.urls")),
    path("academy/", include("apps.academy.urls")),
    path("events/", include("apps.events.urls")),
    path("journal/", include("apps.journal.urls")),
    path("careers/", include("apps.careers.urls")),
    path("contact/", include("apps.contact.urls")),
]
