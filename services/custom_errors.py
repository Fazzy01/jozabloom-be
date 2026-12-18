from rest_framework import status
from rest_framework.exceptions import APIException


class ObjectNotFoundException(APIException):
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Object not found."
    default_code = "not_found"

    def __init__(self, detail=None):
        if detail is None:
            detail = self.default_detail
        self.detail = {"message": detail}


class ValidationError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = ""
    default_code = "validation_error"

    def __init__(self, detail=None):
        if detail is None:
            detail = self.default_detail
        self.detail = {"message": detail}


class DRFValidationError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = ""
    default_code = "validation_error"

    def __init__(self, detail=None):
        if detail is None:
            detail = self.default_detail
        self.detail = {"errors": detail}


class PaymentException(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Payment processing was not successful."
    default_code = "payment_error"

    def __init__(self, detail=None):
        if detail is None:
            detail = self.default_detail
        self.detail = {"message": detail}


class WebhookException(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Webhook processing was not successful."
    default_code = "webhook_error"

    def __init__(self, detail=None):
        if detail is None:
            detail = self.default_detail
        self.detail = {"message": detail}
